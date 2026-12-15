---
stage: plan
group: Work Items
title: 'Cells: Incoming email'
description: 'How incoming email is routed to the owning cell with Cells, using a fleet-wide email gateway and the Topology Service.'
toc_hide: true
---

{{% alert %}}
The design in this document is implemented. The email gateway service is not deployed to GitLab.com yet.
Deployment is tracked in [work item 604170](https://gitlab.com/gitlab-org/gitlab/-/work_items/604170).
{{% /alert %}}

## 1. Definition

Users can create issues, add comments, and contact Service Desk by email.
GitLab gives projects, issues, and Service Desk incoming email addresses that carry a key in the sub-address, for example `incoming+<key>@example.com`.
The key tells GitLab what the email is for.
Service Desk can also receive email at a custom email address that a project configures.

GitLab.com reads these emails from two shared mailboxes, configured as `incoming_email` and `service_desk_email`.
[`mail_room`](https://gitlab.com/gitlab-org/ruby/gems/gitlab-mail_room) polls the mailboxes and posts each email to the GitLab internal API, which processes it.

With Cells, the project or namespace an email targets can be on any cell, but every email still arrives in the same shared mailboxes.
A `mail_room` that runs inside one cell can only process email for resources on that cell.

## 2. Data flow

```mermaid
flowchart LR
  accTitle: Incoming email routing with Cells
  accDescr: The email gateway reads email from the shared mailboxes, asks the Topology Service which cell owns it, and forwards it to that cell.

  sender[Sender] --> mailbox[(Shared mailboxes)]
  gateway[Email gateway] -- IMAP --> mailbox
  gateway -- Classify --> ts[Topology Service]
  gateway -- "Signed POST" --> cell[Owning cell]
  cell --> handler[Email handler worker]
```

1. The email gateway keeps an IMAP IDLE connection open to each mailbox, and fetches new email as it arrives.
1. For each email, the gateway reads the candidate keys from the recipient headers.
   It parses them offline with the [`gitlab-email_handler`](https://gitlab.com/gitlab-org/ruby/gems/gitlab-email_handler) gem, which the GitLab application uses for the same parsing.
1. The gateway sends each candidate to the Topology Service `Classify` RPC, in order, until one resolves to a cell.
1. The gateway posts the raw email to that cell's internal API, at `/api/v4/internal/mail_room/<mailbox>`, signed with an ES256 JWT.
1. The cell verifies the JWT with its public key, and processes the email the same way it does today.

## 3. Design

### A single email gateway for all cells

The [email gateway](https://gitlab.com/gitlab-org/cells/email-gateway) runs once for the whole fleet, in front of the cells.
It is a standalone Ruby service built on the `gitlab-mail_room` gem, and loads no Rails environment.

It is not part of the GitLab Helm chart, because each cell deploys its own copy of the chart.
A fleet-wide service in that chart would have to be disabled in every cell but one, and would read its configuration from that cell - this is not desired.
For the discussion, see [charts merge request 5384](https://gitlab.com/gitlab-org/charts/gitlab/-/merge_requests/5384).

### Identifying the target

The `gitlab-email_handler` gem turns a key into a target.
The gateway then classifies the target with the Topology Service:

| Email | Target |
| ----- | ------ |
| Key that encodes a project ID | Project ID |
| Partitioned reply key that encodes a namespace ID | Namespace ID, decoded offline |
| Legacy key that contains a project path | Route of the top-level namespace |
| Custom Service Desk email address | Claimed custom email |
| Opaque Service Desk project key | Claimed project key address slug |

`ServiceDeskSetting` claims `custom_email` and `project_key_address_slug` in the Topology Service, so the gateway can find the cell that owns them.

### Email that can't be identified

Some keys can't be resolved to a cell yet, for example legacy reply keys that don't encode a namespace.
The gateway forwards these emails to the default (first) cell, which it asks the Topology Service for.

The `cell.email_forwarding.route_unidentified_to_default_cell` setting turns this fallback off, and the gateway then drops these emails.
The fallback is temporary, and can be removed when every key can be resolved.

### Delivery and retries

`mail_room` removes an email from the mailbox only when delivery succeeds.
When a cell is unreachable or rejects the email, the gateway reports a failure, so the email stays in the mailbox and is retried on a later poll.
When no default cell is available, the email is also retried.
Emails that the gateway drops on purpose are removed.

### Authentication

The existing `mail_room` signs requests with a secret that it shares with GitLab.
A shared secret on every cell would let a compromised cell forge requests to all the others.
The gateway signs with an ES256 private key instead, and each cell holds only the matching public key.

The JWT `kid` header is the key's [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638) thumbprint, and a cell selects the public key that matches it.
A cell can trust several public keys at once, so a new key can be trusted before the gateway starts signing with it.
Cells accept the shared secret and the public keys at the same time.

The GitLab chart configures the public keys with `global.appConfig.incomingEmail.publicKeyFiles`.
For details, see [charts merge request 5408](https://gitlab.com/gitlab-org/charts/gitlab/-/merge_requests/5408).

### Rollout

The plan is to move each mailbox from the existing `mail_room` to the gateway in a short cutover, rather than run both against the same mailbox.

## 4. Evaluation

### 4.1. Pros

- Incoming email addresses don't change when an organization moves to another cell, because the key, not the address, decides where the email goes.
- GitLab.com keeps one pair of mailboxes, instead of one mailbox per cell.
- Cells hold only a public key, so a compromised cell can't forge email for other cells.
- The GitLab application and the gateway parse keys with the same gem.

### 4.2. Cons

- One service handles email for every cell.
  When the gateway is down, email waits in the mailbox until it recovers.
- Until every key can be resolved, unidentifiable email depends on the default-cell fallback.
- Changes to key parsing need a gem release, and a version update in both the GitLab application and the gateway.

### 4.3. Alternatives considered

- A mailbox per cell.
  Incoming email addresses would change every time an organization moves to another cell.
- A `mail_room` in every cell, reading the shared mailboxes.
  Every cell would read every email, and could only process the ones for resources it owns.
- A subchart in the GitLab chart.
  Rejected, because the chart is deployed per cell. See [A single email gateway for all cells](#a-single-email-gateway-for-all-cells).
- Ingesting email with Sidekiq jobs, as proposed in the [email ingestion design document](/handbook/engineering/architecture/design-documents/email-ingestion/).
  The jobs would run inside a cell, so the same per-cell problem applies.

## References

- Service: [`gitlab-org/cells/email-gateway`](https://gitlab.com/gitlab-org/cells/email-gateway)
- Gem: [`gitlab-email_handler`](https://gitlab.com/gitlab-org/ruby/gems/gitlab-email_handler)
- Epic: [Cells 1.0 impact for email ingestion](https://gitlab.com/groups/gitlab-org/-/epics/22510)
- Deployment: [work item 604170](https://gitlab.com/gitlab-org/gitlab/-/work_items/604170)
- Asymmetric JWT verification: [merge request 242985](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/242985)
- Service Desk project keys through the Topology Service: [merge request 246404](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/246404)

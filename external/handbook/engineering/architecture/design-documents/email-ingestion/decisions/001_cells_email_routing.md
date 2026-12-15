---
owning-stage: "~devops::plan"
title: "Email ingestion ADR 001: Route email for Cells through a fleet-wide gateway"
description: "Route incoming email for Cells through a single gateway, built on mail_room, that forwards each email to the cell that owns it."
status: implemented
creation-date: "2026-11-12"
authors: [ "@mcelicalderonG" ]
toc_hide: true
---

{{< engineering/design-document-header >}}

## Context

With Cells, the shared GitLab.com mailboxes receive email for every cell, but the project or namespace an email targets can be on any cell.

This design document proposes ingesting email with Sidekiq jobs inside the GitLab application.
On Cells, those jobs would run inside a cell, which can only process email for resources on that cell.

## Decision

Ingest email for Cells with a single email gateway that runs in front of all cells, built on `mail_room`.

The gateway identifies the target of each email offline with the [`gitlab-email_handler`](https://gitlab.com/gitlab-org/ruby/gems/gitlab-email_handler) gem.
It asks the Topology Service which cell owns the target, and forwards the email to that cell's internal API, signed with an ES256 key.

For the full design, see [Cells: Incoming email](/handbook/engineering/architecture/design-documents/cells/impacted_features/incoming-email/).
The service is [`gitlab-org/cells/email-gateway`](https://gitlab.com/gitlab-org/cells/email-gateway).
It isn't deployed to GitLab.com yet, which is tracked in [work item 604170](https://gitlab.com/gitlab-org/gitlab/-/work_items/604170).

This decision covers routing email between cells.
It doesn't decide the rest of this design document, such as the goals for custom email ingestion and self-managed instances.

## Consequences

- `mail_room` remains the way GitLab.com ingests email.
- Key parsing lives in the `gitlab-email_handler` gem, which the GitLab application and the gateway share.
- Cells hold only a public key, so a compromised cell can't forge email for other cells.
- One service handles email for every cell. When the gateway is down, email waits in the mailbox until it recovers.

## Alternatives considered

- Ingesting email with Sidekiq jobs inside the GitLab application, as this design document proposes.
  The jobs would run inside a cell, so each cell could only process email for its own resources.
- A mailbox per cell.
  Incoming email addresses would change every time an organization moves to another cell.
- A `mail_room` in every cell, reading the shared mailboxes.
  Every cell would read every email, and could only process the ones for resources it owns.

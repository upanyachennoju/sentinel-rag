---
title: 'GitLab Secrets Manager ADR 016: Run Secrets Manager as a Global Service Under Cells'
description: 'Records the decision to run one OpenBao deployment shared by all cells, for now, instead of one OpenBao per cell.'
owning-stage: "~devops::security platform"
toc_hide: true
---

## Context

Under [Cells](/handbook/engineering/architecture/design-documents/cells/),
features are expected to be cell-local: each cell runs its own copy of every
service, and a tenant's data lives on the cell that owns its organization.

The [Cells section](../#cells) of this design document planned for each cell
to have its own OpenBao cluster. Moving a tenant's secrets between OpenBao
clusters needs namespace replication between clusters, which upstream OpenBao
doesn't support yet. Waiting for it would have blocked customers moving to
Cells from adopting Secrets Manager.

## Decision

Secrets Manager runs as one global OpenBao deployment shared by all cells.
Customers whose organizations move to a cell keep using it.

This is an interim posture, agreed in
[the Cells parity discussion](https://gitlab.com/gitlab-com/gl-infra/tenant-scale/cells-infrastructure/team/-/work_items/787#note_3495294978).
It mirrors Artifact Registry, and it is an exception that
[must not be replicated for other services](https://gitlab.com/gitlab-com/gl-infra/tenant-scale/cells-infrastructure/team/-/work_items/787#note_3581803118).

The goal is still to make Secrets Manager cell-local, tracked in
[gitlab-org&24097](https://gitlab.com/groups/gitlab-org/-/epics/24097) and
[Deploy OpenBao to each cell](https://gitlab.com/gitlab-org/gitlab/-/work_items/583394).
That work is blocked on namespace migration between OpenBao clusters
([gitlab-org/gitlab#543004](https://gitlab.com/gitlab-org/gitlab/-/work_items/543004),
upstream [openbao/openbao#1569](https://github.com/openbao/openbao/issues/1569)).

### Why a global service works with Cells

- **One endpoint.** Rails, runners and API clients reach OpenBao at
  `secrets.gitlab.com`, whatever cell they belong to. Runners and API clients
  connect to OpenBao directly, without going through the HTTP Router or a cell.
- **One issuer and one signing key.** Every cell signs JWTs for OpenBao with
  issuer `https://gitlab.com` and audience `secrets.gitlab.com`. The signing key
  (`ci_jwt_signing_key`) is a
  [cluster-wide application setting](https://docs.gitlab.com/development/cells/application_settings_analysis/),
  so OpenBao validates a JWT from any cell through the same OIDC discovery URL.
- **Paths built from IDs.** OpenBao namespaces are named
  `org_<id>/group_<id>/project_<id>`, with no cell in the path. This relies on
  IDs being unique across cells, which Cells guarantees by giving each cell its
  own sequence ranges from the Topology Service.
- **Organization migrations between cells.** The secrets manager records move
  with the organization. The organization ID doesn't change and the OpenBao
  path has no cell in it, so the path stays the same.
- **Group transfers between organizations.** OpenBao can't rename a namespace,
  so the OpenBao path keeps the organization ID it was created with. The secrets
  manager `organization_id` columns will be made immutable in
  [gitlab-org/gitlab#637441](https://gitlab.com/gitlab-org/gitlab/-/work_items/637441).

## Consequences

### Benefits

- Customers moving to Cells can adopt Secrets Manager now.
- Migrating an organization to another cell doesn't move any OpenBao data.

### Trade-offs and risks

- **Shared blast radius.** An OpenBao outage stops secret reads for every
  organization on every cell at once.
- **Audit callback routing.** OpenBao posts audit entries to one Rails URL
  with one static token. The HTTP Router can't route these requests to the
  cell that owns the group or project yet, and every cell's Rails needs the same
  token. The planned fix is scoped internal routes with HTTP Router rules,
  described in [ADR-015](015_audit_relay.md#routing-to-cells-out-of-scope) and
  tracked in
  [gitlab-org/gitlab#638810](https://gitlab.com/gitlab-org/gitlab/-/work_items/638810),
  [gitlab-org/gitlab#638811](https://gitlab.com/gitlab-org/gitlab/-/work_items/638811)
  and
  [gitlab-org/gitlab#638813](https://gitlab.com/gitlab-org/gitlab/-/work_items/638813).
- **Cron workers span organizations.** Scheduled workers process batches that
  mix organizations. Scoping them to one organization is tracked in
  [gitlab-org/gitlab#617798](https://gitlab.com/gitlab-org/gitlab/-/work_items/617798)
  and
  [gitlab-org/gitlab#612732](https://gitlab.com/gitlab-org/gitlab/-/work_items/612732).
- **Growing migration cost.** The longer Secrets Manager stays global, the
  more the eventual move to cell-local OpenBao costs.

## References

- Cells support for Secrets Manager, global service: [gitlab-org&17846](https://gitlab.com/groups/gitlab-org/-/epics/17846)
- Cell-local Secrets Manager: [gitlab-org&24097](https://gitlab.com/groups/gitlab-org/-/epics/24097)
- Decision discussion: [cells-infrastructure/team#787](https://gitlab.com/gitlab-com/gl-infra/tenant-scale/cells-infrastructure/team/-/work_items/787)
- Deploy OpenBao to each cell: [gitlab-org/gitlab#583394](https://gitlab.com/gitlab-org/gitlab/-/work_items/583394)
- Request for this ADR: [gitlab-org/gitlab#617799](https://gitlab.com/gitlab-org/gitlab/-/work_items/617799)

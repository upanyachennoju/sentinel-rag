---
title: 'Organization Data Migration ADR 004: Org Mover two-tier architecture'
description: 'Org Mover moves an organization between Cells with services inside each cell, driven by a central control plane, and without Geo.'
status: proposed
creation-date: "2026-10-14"
authors: [ "@ayufan", "@mkozono" ]
coaches: [ "@ayufan" ]
dris: [ "@mkozono" ]
owning-stage: "~devops::tenant scale"
participating-stages: ["~devops::tenant scale", "~devops::data stores", "~devops::systems"]
toc_hide: true
---

{{% alert title="Supersedes ADR-003" color="warning" %}}
This ADR supersedes [ADR-003: Org Mover Control Plane](003_org_mover_architecture.md).
ADR-003's problem statement and rejected alternatives still apply.
{{% /alert %}}

## Summary

**Org Mover** moves a GitLab.com organization from one Cell to another. The
main changes from [ADR-003](003_org_mover_architecture.md) are:

1. **Two tiers.** A control plane outside the cells drives a cell-local tier:
   Org Mover services inside each cell. ADR-003 had only the central service.
2. **No Geo.** Org Mover copies repositories, object storage and the other
   non-PostgreSQL data itself. ADR-003 reused Geo for this.

| | |
|---|---|
| **Problem** | No automation exists to move an organization from the legacy cell to a target cell. |
| **Approach** | A control plane runs each move as saved steps. Services inside the source and target cells do the cell-local work. Organization data moves between the cells and never goes through the control plane. |
| **Status** | Proposed |
| **Scope** | Any cell to any cell. The first target is GitLab.com, legacy cell to target cell. See [Scope and non-goals](#scope-and-non-goals). |
| **Decision needed** | Approval from Tenant Scale, Siphon, and Infrastructure stakeholders. |
| **Implementation** | [`gitlab-org/cells/org-mover/org-mover`](https://gitlab.com/gitlab-org/cells/org-mover/org-mover), built from the [Org Mover prototype](https://gitlab.com/gitlab-org/cells/pocs/poc-orgmover) |
| **See also** | [ADR-002 rollback](002_rollback_strategy.md) · [ADR-010 Organization Maintenance Mode](../../organization/decisions/010_organization_maintenance_mode.md) · [Org data migration blueprint](../_index.md) |

## The shape

```mermaid
flowchart LR
  subgraph CP["Control plane, outside the cells"]
    CTRL["orgmover-controller<br/>operator GUI and REST API"]
    PILOT["orgmover-pilot<br/>runs each move"]
    CB[("Control bus<br/>move state")]
  end
  TS["Topology Service"]
  DB[("Data bus<br/>Organization data in transit")]
  subgraph SRC["Source cell"]
    SRAILS["GitLab Rails"]
    SDATA[("GitLab data stores")]
    PROD["orgmover-producer<br/>runs Siphon, stages assets"]
  end
  subgraph TGT["Target cell"]
    TRAILS["GitLab Rails"]
    CONS["orgmover-consumer<br/>applies rows, imports assets"]
    TDATA[("GitLab data stores")]
  end

  CTRL --> PILOT
  PILOT --> CB
  PILOT -->|commands, status| PROD
  PILOT -->|commands, status| CONS
  PILOT -->|routing claim| TS
  PROD -->|manifest,<br/>maintenance mode| SRAILS
  CONS -->|manifest,<br/>maintenance mode| TRAILS
  SDATA ==> PROD ==>|rows and assets| DB ==> CONS ==> TDATA
```

Thin arrows carry commands and status. Thick arrows carry Organization data.
The cell services ask GitLab Rails for the manifest and for maintenance mode.
They read and write the data stores directly to copy the data.

## Decisions

1. **Two tiers: a control plane and a cell-local tier.** The control plane runs
   outside the cells. `orgmover-pilot` runs each move, and
   `orgmover-controller` serves the operator GUI and REST API. The cell-local
   tier is a producer and a consumer in every cell. The producer serves the
   source side of a move, and the consumer serves the target side. If Cells
   provides a shared cell-local control plane, the cell-local tier can run on
   it.
2. **Two isolation rules.** Cells know nothing about each other: only the
   control plane drives a cell. No Organization data goes through the control
   plane: it carries commands, status, and each move's own record. The links
   between the control plane and the cells must be authenticated and
   encrypted.
3. **A shared data bus carries Organization data between cells.** Both cells
   can reach it, so neither cell needs to know about the other. For object
   storage, the source puts a presigned URL on the bus, and the target
   downloads the object with the URL. The control plane keeps its state on a
   separate control bus that the cells cannot reach. No process connects to
   both. Both buses are NATS JetStream.
4. **Each GitLab service declares what moves.** Each service publishes a
   manifest. The manifest lists which tables move, how each row belongs to an
   organization, and which columns point to assets such as uploads and
   repositories. Before a move starts, Org Mover compares the manifests and
   schemas of the source and target. Org Mover cannot move a kind of data
   that no manifest declares.
5. **Siphon copies PostgreSQL rows.** For each source database, the producer
   runs [Siphon](https://gitlab.com/gitlab-org/analytics-section/siphon) for
   the move. Siphon takes a snapshot and then streams change data capture
   (CDC), filtered to the organization's rows. The consumer applies the stream
   to the target database.
6. **Org Mover copies non-PostgreSQL data itself, without Geo.** For assets
   that GitLab's database tracks, such as repositories and uploads, the
   consumer marks each row that points to an asset as pending when it applies
   the row. The pilot pairs each pending row with a copy that the source
   stages. The consumer imports the copy and clears the mark. Because CDC also
   marks new rows, assets created during the move are copied too. Services
   that keep their own data, such as Secrets Manager and the artifact
   registry, need their own copy method. In all cases, the bytes go from cell
   to cell and never go through the control plane.
7. **A move runs as saved, resumable steps.** The pilot saves which step each
   move is on. After a restart, it continues from that step. Each step is safe
   to repeat.
8. **Bulk data moves while the organization is writable.** Only a small delta
   is left for the maintenance window. During the window, Rails maintenance
   mode blocks all requests for the organization, reads too
   ([ADR-010](../../organization/decisions/010_organization_maintenance_mode.md)).
   The window is downtime for the organization, so it must be short.
9. **Verify before cutover, and a person approves it.** The pilot compares
   per-row checksums from both cells. A difference holds the move until the
   data matches, or until an operator skips the difference and records why.
   An operator approves the cutover. We can automate this approval later.
10. **The Topology Service owns routing.** At cutover, the pilot activates the
    organization on the target. Then it moves the organization's routing claim
    to the target cell.
11. **A move can roll back until it is finalized.** A rollback freezes the
    organization on the target, activates it again on the source, and moves
    the routing claim back to the source cell. Writes made on the target are
    lost, as the [ADR-002](002_rollback_strategy.md) switchback allows. After
    finalize, we fix forward.
12. **One control plane runs many moves.** Each move has its own state. An
    organization can be in only one move at a time.

## Consequences

- Every cell runs Org Mover services. A cell without them cannot be the source
  or the target of a move.
- A new kind of data moves only after a manifest declares it. A new kind of
  storage also needs a copy method.
- Each move adds a replication slot on each source database. Each slot reads
  all of the database's WAL, and keeps WAL while capture lags or is paused. So
  each source database limits how many moves can run at once.
- The data bus holds Organization data in transit, and every cell can reach it.
  It needs the same protection as a cell's data stores.

## Alternatives considered

### Reuse Geo for non-PostgreSQL data

[ADR-003](003_org_mover_architecture.md) chose Geo. We
[evaluated the prototype](https://gitlab.com/gitlab-com/gl-infra/tenant-scale/transport/team/-/work_items/15)
and rejected Geo:

- Geo replicates a whole cell. Scoping it to one organization needed new Geo
  and Rails work.
- Geo's asynchronous replication never reaches 100% for an active
  organization. That makes the completeness check before cutover hard. Org
  Mover's pending marks give an exact count that drains to zero.
- Org Mover can copy what Geo copies without enabling Geo on GitLab.com. Most
  of the effort and risk is in PostgreSQL, which Geo does not change.

### The alternatives in ADR-003

Dual-write, Direct Transfer, file-based export and import, copying the whole
cell, and orchestrating from within the monolith are still rejected, for the
reasons in [ADR-003](003_org_mover_architecture.md#alternatives-considered).

## Scope and non-goals

The scope is any cell to any cell, but the first target is GitLab.com, legacy
cell to target cell.

These are out of scope:

- Self-managed and GitLab Dedicated migration orchestration.
- Cross-platform migration (self-managed to SaaS, or SaaS to self-managed).

## References

- [ADR-003: Org Mover Control Plane (superseded)](003_org_mover_architecture.md)
- [ADR-002: Rollback strategy](002_rollback_strategy.md)
- [ADR-010: Organization Maintenance Mode](../../organization/decisions/010_organization_maintenance_mode.md)
- [Organization data migration blueprint](../_index.md)
- [Topology Service](../../cells/topology_service.md)

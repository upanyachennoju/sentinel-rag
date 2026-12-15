---
title: "Artifact Registry ADR 027: Replicating Registry Data to Orbit"
owning-stage: "~devops::package"
description: "Decision to replicate a fixed set of Artifact Registry tables into Orbit with Siphon CDC while authorization stays in the Artifact Registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Proposed.**

## Context

Orbit is the GitLab knowledge graph.
It stores GitLab entities as nodes and edges, so people and AI agents can ask questions that cross entities.
The monolith's packages are in Orbit, and Artifact Registry data should follow the same pattern.

The Artifact Registry API answers questions about its own data.
The graph earns its place when a question crosses the Artifact Registry and the monolith:

- Which projects published into this repository?
- What did this project publish across all Artifact Registry repositories?
- What does the Artifact Registry hold for these monolith projects and groups, in one query, scoped to an organization?

These questions alone give limited value.
The case grows when dependencies and vulnerabilities join the graph: which Artifact Registry versions a vulnerability affects, and which virtual repositories serve a vulnerable version from an upstream.

Orbit gets monolith data through Siphon.
Siphon reads Postgres with logical replication and writes the changes through NATS to ClickHouse.
The Orbit indexer builds nodes and edges from those tables.
At query time, Rails redacts every result, and redaction fails closed: an unknown type or a missing row is denied.

The Artifact Registry differs from the monolith on four points:

| Orbit expects | Artifact Registry has |
| --- | --- |
| A source database inside the monolith | A separate Postgres database ([ADR-006](006_technology_stack.md), [ADR-024](024_infrastructure_delivery.md)) |
| `Int64` ids for nodes and edges | UUIDv7 ids ([ADR-007](007_database_schema.md)) |
| A `traversal_path` on every namespaced row | A namespace id on every row, and an organization anchor on each namespace ([ADR-022](022_namespace_decoupling.md)) |
| Authorization through Rails abilities | Authorization inside the Artifact Registry, on roles that Rails cannot see ([ADR-021](021_authorization.md)) |

The GitLab ClickHouse is cell-local, and a global service cannot feed a cell-local ClickHouse.
In the short and mid term, the Artifact Registry can feed the ClickHouse of the legacy SaaS instance, which Orbit already indexes.
Whether Orbit itself is global or cell-local is not decided.

## Decision

**Replicate a fixed set of Artifact Registry tables into the legacy SaaS ClickHouse with Siphon CDC.
Orbit indexes the graph from there.
Authorization stays in the Artifact Registry.**

This decision covers GitLab.com only.
Self-managed and Dedicated need a separate decision, because ClickHouse is not in every deployment ([ADR-012](012_usage_data_collection.md)).

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Postgres is the only source.** Data reaches Orbit only through replication from the Artifact Registry database. No request path writes anything for the graph, and nothing in the path depends on where the Artifact Registry runs. | Yes: a request writes only its own database rows, and the graph changes only when a replicated row changes |
| 2 | **The replicated tables are a contract.** The tables and columns that Orbit reads change only with Orbit and Siphon review. A table joins the set only after Orbit agrees to index it. | Partly: a check can flag a schema change to a replicated table. The review is a person |
| 3 | **Deleted data leaves the graph.** A soft delete replicates as an update, not a delete ([ADR-010](010_data_retention.md)). The graph drops soft-deleted rows, rows under a deleted namespace, and purged rows. | Yes: no graph answer returns such a row |
| 4 | **Artifact Registry data has its own node types and edges.** It never shares a node type or an edge table with the monolith's packages. | Yes: no Artifact Registry row lands in a monolith-owned node type or edge table |
| 5 | **Ids stay UUIDs end to end.** Orbit keeps Artifact Registry ids as opaque UUID strings at every boundary, never hashed to `Int64`. The Artifact Registry adds no second, numeric id. | Yes: every Artifact Registry node and edge id in the graph equals the UUID of its source row |
| 6 | **Graph rows sit at the org-root path.** Every Artifact Registry graph row carries the root `traversal_path` of its organization, not a global or a per-namespace path. | Yes: every Artifact Registry graph row has a path of exactly one organization segment |
| 7 | **The org-root grant reads nothing on its own.** Rails grants the org-root path only to a member of an organization that has the Artifact Registry enabled. It grants it at an access level below the floor of every table, never as a role. Every Orbit read that takes a granted path, status and indexing reads included, honors access levels. | Yes: a user who holds only the org-root grant reads no row and no count from a table outside the Artifact Registry |
| 8 | **Redaction asks the Artifact Registry, as the end user.** Redaction sends Artifact Registry resource ids to the Artifact Registry with the end user's own token ([ADR-020](020_authentication_flow.md)). It never uses a service token to assert a user ([ADR-021](021_authorization.md)). Rails never mirrors Artifact Registry roles. | Yes: every redaction call carries the end user's token, and Rails holds no Artifact Registry role |
| 9 | **Redaction fails closed.** An unknown type, an unreachable Artifact Registry, a timeout, or a missing verdict denies the row. A node type that redaction does not know returns no rows. | Yes: each of these cases returns no row |
| 10 | **One check hides what the Artifact Registry hides.** One call checks a list of ids, of any type, for one user. It denies ids in blocked and disabled registries. Suspended and usage-limit-blocked registries still serve reads ([ADR-022](022_namespace_decoupling.md)), so their ids follow the user's roles. | Yes: ids in a blocked or disabled registry are denied, and ids in a suspended registry get the same verdict as a direct read |
| 11 | **No count skips redaction.** Orbit serves no aggregate over Artifact Registry nodes to a non-admin until counts are redacted. A count over hidden rows shows that hidden resources exist ([ADR-021](021_authorization.md)). | Yes: a non-admin aggregate over Artifact Registry nodes is refused or redacted |
| 12 | **A user can belong to more than one organization.** Each organization adds one org-root path for that user. | Yes: a member of two organizations sees rows from both, and from no other |
| 13 | **Orbit access comes first.** A user reaches Artifact Registry data in Orbit only with Orbit access of their own. The Artifact Registry alone opens nothing. | Yes: a user with no Orbit access gets no Artifact Registry row |
| 14 | **Replication cannot fill the database disk.** A stalled replication slot keeps write-ahead log on the instance. The retained log has a cap below the disk size, Siphon buffers outside Postgres when NATS is down, and slot lag raises an alert before the cap. | Partly: the cap is configuration a check can read. The buffer and the alert are operations |

### Why replication

Replication reads the write-ahead log, so the request path does not change.
Freshness equals Siphon lag, and deletes arrive as changes, not as gaps that a poll must find.
The same Siphon, ClickHouse, and indexer path already serves the monolith's packages.
Postgres stays the source in every topology, so the path carries over to Cells (see [Cells](#cells)).

### Why UUID ids

A hash of a UUID to `Int64` can collide.
A collision makes one node silently replace another, possibly from another organization, and safety then depends on every query path redacting perfectly.
A numeric column on the Artifact Registry tables means migrations on partitioned tables and a second id.
UUID keys are an Artifact Registry requirement ([ADR-007](007_database_schema.md)), and every service that leaves the monolith brings them.

### Why the org-root path

The org-root path gives Orbit a cheap filter before redaction, so it makes fewer calls to the Artifact Registry.
The grant sits below every table's floor because a role on the org-root path would open most of the organization to a non-admin.
Artifact Registry node types opt in to that level, and redaction stays the gate.
A shared edge table has a floor that cannot see org-root rows, so Artifact Registry edges need their own (constraint 4).

### Why authorization stays in the Artifact Registry

The Artifact Registry stays the only place that decides access, so no role mirror can drift.
The no-callbacks rule ([ADR-020](020_authentication_flow.md), [ADR-021](021_authorization.md)) forbids the Artifact Registry from calling the GitLab instance while it processes a request.
Redaction is a call from the GitLab instance to the Artifact Registry, so the rule holds.

### Go/no-go: authorization latency

If every Orbit answer that touches Artifact Registry data needs a permission call, the graph can end up as slow as an agent that calls the Artifact Registry API directly, with staler data and more moving parts.

**Gate**: an Orbit query that touches Artifact Registry data, permission check included, beats the same answer built from direct Artifact Registry API calls at p95.
We measure it before production work, against a number we agree with the Orbit team first.

If we miss the gate, we fall back in this order:

1. Filter by the org-root path first, then cache permission verdicts within a request.
1. Replicate role tuples ([Alternative 4](#alternative-4-replicate-role-tuples-into-clickhouse)).
1. Keep Artifact Registry data out of the graph. Agents use the Artifact Registry API.

### Cells

If the Artifact Registry becomes cell-local, this design holds without a rewrite.
An organization move replicates as inserts in the target cell and deletes in the source cell, and ClickHouse and Orbit follow both.

| Holds | Changes |
| --- | --- |
| The replicated tables and the graph model | Siphon runs one producer per cell, not one for the legacy instance |
| Postgres as the only source | The ClickHouse target moves from the legacy SaaS instance to the cell-local ClickHouse |
| Authorization in the Artifact Registry | Redaction must reach the Artifact Registry in the right cell |
| Organization moves as inserts, then deletes | Orbit's own placement decides how the graph is queried across cells |

### Adoption path

1. Orbit supports UUID ids end to end, org-root grants, and indexing organization-scoped sources. Until all three exist, no Artifact Registry data lands in Orbit.
1. We measure the go/no-go gate.
1. The Artifact Registry database gets logical decoding, a publication, Siphon users, a network path to Siphon, and the safeguards of constraint 14.
1. The first graph covers repositories, packages, versions, upstream links between virtual and upstream repositories, and links to the monolith projects, pipelines, and users behind each version.
1. Container images, remote cache data, files and blobs, dependencies, and links from a version to the projects that pulled it each need their own decision before they join.

## Consequences

### Positive

1. **Reuses a proven pipeline**: the monolith's packages reach Orbit the same way.
1. **No runtime change for data**: replication reads the write-ahead log. Authorization needs one new endpoint.
1. **Near-real-time**: freshness equals Siphon lag.
1. **One source of truth for permissions**: no role mirror can drift.
1. **Survives Cells**: data flows only from Postgres.

### Negative

1. **First external producer**: Siphon has never read a database outside the monolith.
1. **Schema coupling**: a change to a replicated table needs a matching ClickHouse migration, which slows Artifact Registry migrations on those tables.
1. **Repair depends on the ClickHouse id type**: Siphon's consistency check and correction repair a UUID primary key only when ClickHouse stores it as a string. A ClickHouse `UUID` column sorts differently from Postgres, so the check skips it and lost rows stay missing.
1. **Latency**: redaction adds a call to the Artifact Registry on every Orbit query that touches its nodes. The go/no-go gate limits this risk.
1. **New load**: Orbit queries become a caller of the new authorization endpoint.
1. **Dependency on the Orbit team**: no data lands until Orbit supports UUID ids, org-root grants, and indexing organization-scoped sources.
1. **Infrastructure work**: logical decoding, a publication, a replication user, and network access.
1. **Thin first answers**: all three first questions depend on the link from a version to its project. If few versions record their project, the graph has the right shape but mostly empty answers.
1. **GitLab.com only**: self-managed and Dedicated get no Artifact Registry data in Orbit.
1. **Disk risk**: a stalled replication slot can fill the database disk and take the Artifact Registry down. Constraint 14 limits it.

## Alternatives Considered

### Do nothing: keep Artifact Registry data out of the graph

Agents call the Artifact Registry API.
Rejected as the default, because no question that crosses the Artifact Registry and the monolith gets a single answer.
It stays the last fallback of the go/no-go gate.

### Alternative 1: API-based periodic sync

A scheduled job calls Artifact Registry list endpoints and writes the results into the graph.
Rejected: freshness is the poll interval, a poll must diff full listings to find deletes, it needs new list endpoints and a sync job, and scans across namespaces compete with request traffic.

### Alternative 2: Domain-event outbox in the Artifact Registry

The Artifact Registry writes an event row in the same transaction as each change, and a relay publishes it.
Rejected: every mutation path must write an event, so a missed path is a silent gap in the graph, and the relay is a second change feed for data that Siphon already reads.
It stays open if Orbit needs semantic events instead of row changes.

### Alternative 3: Reuse Snowplow to Snowflake

Send registry state through the usage-event pipeline ([ADR-012](012_usage_data_collection.md)).
Rejected: the events describe actions, not current state, the pipeline feeds Snowflake and not ClickHouse, it pseudonymizes the identifiers the graph needs, and administrators can turn it off.

### Alternative 4: Replicate role tuples into ClickHouse

Orbit filters rows by replicated role assignments and never calls the Artifact Registry.
Rejected for now: Orbit needs a second evaluator that matches the Artifact Registry's exactly, and a mismatch is a data leak, not a bug.
It is the second fallback of the go/no-go gate.

### Alternative 5: Rails mirrors Artifact Registry resources as ActiveRecord models

Redaction loads Rails models of Artifact Registry resources and checks them with Rails abilities.
Rejected: Rails holds a second copy of the data and needs the Artifact Registry roles too, which is Alternative 4.
It also goes against [ADR-022](022_namespace_decoupling.md), which keeps Rails to one row per namespace.

## Open Questions

1. **Orbit dependencies.** Orbit must support UUID ids end to end (constraint 5), org-root grants with access levels on every read (constraint 7), and indexing organization-scoped sources, which it can't do today. Who builds them? This needs the Orbit team.
1. **Organization id for the org-root path.** `traversal_path` encodes the numeric organization id ([structure](https://docs.gitlab.com/development/database/clickhouse/clickhouse_table_design_with_siphon/#traversal_path-structure)), so constraint 6 needs a map in ClickHouse from the organization UUID to that id. Rails holds the namespace UUID row, which could be replicated. Who provides the map?
1. **Edges between UUID and `Int64` nodes.** A link from a version to a monolith project, pipeline, or user joins a UUID node to an `Int64` node. What does that comparison cost on a traversal? This needs the Orbit team.
1. **Remote cached versions.** A bad package usually comes from an upstream, so links from a version to its consumers need remote cached versions in the graph. Do they become version nodes, or a node type of their own? This needs the Artifact Registry and Orbit teams.
1. **Where the Siphon configuration lives.** The ClickHouse migrations and Siphon table definitions live in the monolith in the short term, because the tooling exists only there, and that tooling expects the source table in a monolith database. In the long term, the Artifact Registry defines its own. How do schema changes stay consistent across the two repositories?
1. **Alert and on-call ownership.** The Artifact Registry team keeps Siphon working when its tables change. NATS alerts go to the Siphon team. The producer is shared until the Artifact Registry team has Siphon experience, and ClickHouse ingestion alerts can route by table prefix. Who covers the database as a Siphon source?
1. **End-user token at redaction time.** Redaction runs inside an internal Orbit call, not in the user's own request. How does Rails get an Artifact Registry token for that user at that point? This needs the Auth Platform team.
1. **Freshness target.** Orbit states no SLA. We agree on a target with the Orbit team.
1. **Orbit global or cell-local.** The answer changes how the graph is queried after a Cells move.

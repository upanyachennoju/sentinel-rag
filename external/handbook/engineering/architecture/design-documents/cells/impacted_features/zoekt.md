---
stage: enablement
group: Tenant Scale
title: 'Cells: Zoekt'
toc_hide: true
---

{{% alert %}}
This document is a work-in-progress and represents a very early state of the
Cells design. Significant aspects are not documented, though we expect to add
them in the future. This is one possible architecture for Cells, and we intend to
contrast this with alternatives before deciding which approach to implement.
This documentation will be kept even if we decide not to implement this so that
we can document the reasons for not choosing this approach.
{{% /alert %}}

## 1. Definition

## 2. Data flow

## 3. Proposal

When an organization is migrated from one cell to another, Zoekt data is handled
differently depending on whether it is org-owned or cell-local.

### Org-owned enablement state

The `zoekt_enabled_namespaces` table records which namespaces have Zoekt enabled
and is owned by the organization. This table must be migrated along with the
organization's other data to the destination cell so that exact search
enablement state is preserved after the move.

### Cell-local Zoekt state

Tables that track the operational state of Zoekt on a given cell — including
`zoekt_indices`, `zoekt_repositories`, and `zoekt_replicas` — are cell-local
and must **not** be migrated to the destination cell. Instead:

1. The destination cell uses its own Zoekt nodes to index the organization's
   repositories from scratch, creating new rows in these tables as indexing
   progresses.
1. The source cell's cell-local rows are retained after the move and used to
   drive cleanup: removing the organization's data from the source cell's Zoekt
   nodes before the rows themselves are deleted.

The organization migration strategy for Zoekt is similar to the approach used
for [Advanced Search](advanced-search.md#organization-migration): org-owned
configuration is migrated to the destination cell while cell-local operational
state is rebuilt from scratch, avoiding direct data transfer between cells.

### Organization migration workflow

```mermaid
flowchart TD
    A[Organization scheduled for migration] --> B
    B(Migrate zoekt_enabled_namespaces to destination cell) --> C
    C(Destination cell enqueues indexing for all organization repositories) --> D
    D(Source cell retains zoekt_indices/zoekt_repositories/zoekt_replicas for cleanup) --> E
    E(Source cell Zoekt nodes delete organization data using retained rows) --> F
    F(Source cell-local rows deleted)
```

## 4. Evaluation

### 4.1. Pros

1. No need to implement Zoekt migration between cells.
1. Existing framework is well tested and understood by team members.

### 4.2. Cons

1. Indexing may take too long for organizations. We need to benchmark different
   organization sizes.
1. There are no UI indicators when indexing is complete.
   Exact code search is unavailable for the organization until the replica is ready,
   rather than returning empty or partial results.
1. Additional load on GitLab instance including Sidekiq, Gitaly, and PostgreSQL.
   Other Sidekiq jobs in the cell will impact indexing completion.

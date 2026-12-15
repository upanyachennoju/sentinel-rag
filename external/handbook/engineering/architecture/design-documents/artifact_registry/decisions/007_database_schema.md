---
title: "Artifact Registry ADR 007: Database Schema"
owning-stage: "~devops::package"
description: "Data tables organization for the registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The Artifact Registry stores metadata for many artifact formats, each with its own client protocol and access patterns. Row counts reach the millions quickly, reads dominate, and one format's load must not degrade another's. The Package Registry and Container Registry schemas show where shared tables break down at this scale.

The registry is scoped to namespaces ([ADR-001](001_organizations_as_anchor_point.md), [ADR-022](022_namespace_decoupling.md)), and a namespace must be able to move between deployments.

## Decisions

### Data organization

Every row belongs to exactly one namespace, and every table carries `namespace_id`. The only exceptions are the namespaces table itself and tables that hold no namespace data.

Artifact data is grouped per format family, with dedicated tables for each format and repository kind. A new format adds its own tables. It never adds columns or indexes to another format's tables or to the shared tables.

One parent table registers every repository, whatever its format and kind, and holds only the fields all repositories share. Each format and kind keeps its own fields in a child table that references the parent.

References between namespace-scoped tables include `namespace_id`, so the database refuses a reference that crosses namespaces.

Every namespace has a default repository collection, created with the namespace, and every repository belongs to at least one collection in its namespace.

### Namespaces

The namespace is the root entity that every other table references. Its slug is immutable, and the database enforces this, not only the application. The namespace lifecycle and the service conditions that restrict it are defined in [ADR-022](022_namespace_decoupling.md).

### Repositories

Repositories are soft-deleted on the parent row, so every format and kind shares the same deletion semantics.

A hard delete cascades only down a parent-to-child edge, and only to structure or derived bookkeeping. The database refuses it when the child is user data, such as artifacts, or when the reference is a sibling one, such as a virtual repository's upstream. These refusals back up the management API's checks ([ADR-009](009_api_design.md#repository-deletion)) and do not replace them.

### Blob storage

Blob storage is format-agnostic and stores each blob once per namespace ([ADR-022](022_namespace_decoupling.md)). Format-specific data, such as protocol checksums or content type, lives on the format's own tables.

Each use of a blob owns one attachment row. The client creates and deletes it in the same transaction as the artifact row that references it. That is its whole cleanup duty: it never touches object storage. Garbage collection reclaims a blob once no attachment references it ([ADR-025](025_garbage_collection.md)). No foreign key cascades into the blob or attachment tables.

Blob rows carry no foreign key to the namespace. Garbage collection deletes the stored object before the row, so a cascade would lose the only handle to a live object.

### Encryption keys

Stored secrets, such as remote repository credentials, are encrypted under a per-row key. A namespace key wraps the row key, and a deployment root key wraps the namespace key.

A secret and its key references are stored all or none. A namespace key cannot be deleted while a secret references it. Rotating either key tier never re-encrypts a secret. Only writing a new secret does.

### Namespace ID type

Every table that holds namespace data uses an application-generated UUIDv7 `id`, including the namespaces table. The blob, attachment and upload session tables are the exception: they are never exposed, hold the most rows, and use local `bigint` sequences.

The namespace is the unit of portability between deployments, so its ID must be globally unique without coordination. The type is effectively irreversible once data exists. Coordinated `bigint` ranges and packed 64-bit IDs are narrower, but both need a central allocator, and a sequence-based ID collides when a namespace moves to another deployment.

### Partitioning invariant

Every table that carries `namespace_id` is partitioned, whatever its size. The default key is `HASH(namespace_id)`. Adding partitioning later means a table rewrite and new primary and foreign keys once production data exists, while partitioning a small table costs almost nothing.

Only two structural conditions leave a table unpartitioned: it has no `namespace_id`, or its whole primary key is `namespace_id` and no foreign key references it. Row count and access patterns are never a reason.

### Time-partitioned tables

A table whose rows are deleted only by age and whose time column never changes after insert, such as usage records kept for a fixed retention, is range-partitioned by month of its time column, not by `HASH(namespace_id)`.
Retention then drops whole partitions, which costs nothing, where hash partitions would need batched deletes of millions of rows a day.
Retention rounds up to whole months as a result.
Every unique key, the primary key included, contains the time column.

An insert with no partition fails, so partitions must exist before their month starts.

### Blob storage partitioning strategy

The blob and attachment tables are hash-partitioned on the blob digest, an exception to the default key. The deduplication key, namespace plus digest, must contain the partition key. The hot paths (pull, deduplicating upsert, orphan check) all carry the digest. Hashing by namespace would put a single-tenant deployment in one partition. Range partitioning on ID or time breaks per-namespace deduplication.

As a result, the digest is copied onto every row that references a blob. Reads by namespace alone fan out across all partitions, so they go through precomputed counters ([Storage usage calculation](#storage-usage-calculation)).

### Partition count rationale

Every hash-partitioned table uses 64 partitions, sized for the largest expected table. Namespace sizes are skewed, and changing the count later requires a full rebuild, while extra partitions on a small table cost little. One count across tables also keeps each namespace on the same partition number everywhere.

### Partition schema organization

Partition children live in a dedicated schema. Parent tables stay in the default schema, so the surface that applications use is separate from partitioning internals.

### Buffered and asynchronous writes

Columns that change on every download or upload, such as counters and last-download times, are written off the request path, so a popular artifact never serializes requests on its row.

Losing an occasional write is accepted: a counter that can be recounted from source rows is recounted, and the next request restamps a timestamp. No reader may rely on seeing its own write, and a limit checked against such a counter may overshoot briefly.

### Storage usage calculation

Storage usage at each scope (namespace, repository, artifact) is a precomputed counter, because namespace-only blob reads fan out across all partitions. Reconciliation recomputes the counters from source data. Namespace usage counts each deduplicated blob once ([ADR-002](002_storage_deduplication_scope.md)).

## Consequences

### Positive

1. **Per-format isolation**: each format's tables carry only the columns, indexes and load of that format, so a bottleneck in one format does not reach the others.
1. **Transparent object storage cleanup**: formats never handle object storage. Cleanup works the same for a single delete, a bulk delete or a lifecycle policy.
1. **Unified cross-format listing**: the parent repositories table lists every repository in a namespace with no union across format tables.

### Negative

1. **Joins for format detail**: cross-format views that need format-specific detail still join the format tables.
1. **Large shared blob tables**: the blob storage tables serve every format and grow very large, and a table-wide lock there affects all formats. Partitioning on the digest limits both.
1. **Fan-out on namespace-only blob reads**: a blob read without a digest scans every partition, so namespace-level usage depends on counters.
1. **Two-row repository creation**: creating a repository writes the parent row and the format row.

## Alternatives

### Centralize common data

Storing data that every format shares in common tables would answer mixed-format queries without joins. The [Package Registry](https://docs.gitlab.com/user/packages/package_registry/) took this route. Its common tables collected one specialized index per format access pattern, until adding a new index met pushback, and format-specific fields spilled into auxiliary tables that every format query then joins.

The parent repositories table adopts a limited version of this approach. It centralizes only what listing and filtering need, and format data stays in dedicated tables.

### Hash partitioning for time-retained tables

Hash-partitioning a table whose rows are deleted only by age by namespace would follow the default key, but retention would then delete rows in batches across every partition, with the vacuum load that brings.
Monthly range partitions make retention a metadata operation.

## References

- [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md)
- [ADR-002: Storage Deduplication Scope](002_storage_deduplication_scope.md)
- [ADR-008: Content-Addressable Storage](008_content_addressable_storage.md)
- [ADR-010: Data Retention](010_data_retention.md)
- [ADR-022: Namespace Decoupling](022_namespace_decoupling.md)
- [ADR-025: Garbage Collection](025_garbage_collection.md)
- [Package Registry common tables decomposition](https://gitlab.com/groups/gitlab-org/-/work_items/16000)

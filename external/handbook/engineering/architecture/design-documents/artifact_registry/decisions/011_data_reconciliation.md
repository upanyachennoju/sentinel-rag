---
title: "Artifact Registry ADR 011: Data Reconciliation Feature Timing"
owning-stage: "~devops::package"
description: "Decision on data reconciliation feature timing and requirements"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

Content-addressable storage ([ADR-008](008_content_addressable_storage.md)) keeps two sources of truth: records in the database and objects in storage.
They can diverge:

- A crash between the storage write and the database commit leaves an object with no record.
- A delete that fails after the move leaves the staging object behind.
- An operator or another process changes or deletes an object outside the registry, so a record points at missing or wrong content.
- A reference-tracking bug keeps a reference after its artifact is gone, so the blob is never reclaimed, or removes one too early, so the next garbage collection loses data.

Remote caches diverge the same way.
Content-addressable storage stores every blob the same way, whatever its origin, so the same features cover them.

Three features address divergence:

| Feature | What it does |
| --- | --- |
| Garbage collection (GC) | Reclaims blobs whose last reference is gone |
| Upload purging | Deletes the staging objects and the records of abandoned uploads |
| Data validation | Finds and reports objects with no record, references kept after their artifact is gone, and other divergence between records and objects. Other documents call it the reconciliation service |

[ADR-010](010_data_retention.md) decides what GC reclaims, and [ADR-025](025_garbage_collection.md) decides how.
This ADR decides when each feature ships, and what the schema and the storage layout must keep so the deferred one can ship later.
Expiring soft-deleted artifacts is retention, not reconciliation: both sources agree on the data's state, and only the policy says it should go.

## Decision

**GC and upload purging ship before data validation. Data validation is deferred, and the schema and the storage layout keep what it needs, so it can ship later without tracking of its own.**

Upload purging runs as one of the [GC jobs](025_garbage_collection.md#jobs).

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **GC and upload purging find their work in the database.** They select candidates from database records, never by listing storage, and each sweep is scheduled once for the fleet, not once per instance. | Yes: neither lists storage, and running more instances does not run any sweep more often |
| 2 | **An abandoned upload is found from its record.** Every upload session has an expiry in the database, so upload purging needs nothing else to find what to delete. | Yes: every upload session record has an expiry, and the purge finds every expired session from the records alone |
| 3 | **A storage key maps back to its records.** A blob key holds the namespace hash and the content hash, and a staging key holds the namespace hash and the upload ID, so both read back without a database lookup ([ADR-008](008_content_addressable_storage.md)). Hashing a blob again verifies its content. Data validation matches objects and records both ways without a mapping of its own. | Yes: every key the layout produces parses back to the namespace hash, and the content hash or upload ID, it was built from |
| 4 | **A namespace's blobs can be read page by page.** GC and data validation both work one namespace at a time ([ADR-022](022_namespace_decoupling.md)), so the schema serves one namespace's blobs in bounded pages. | Yes: a page of one namespace's blobs reads a bounded number of rows |
| 5 | **One mechanism for every origin.** Each feature treats a blob the same way, whether a client uploaded it or a remote cache fetched it, with no per-format variant. | Yes: no feature reads where a blob came from |

### Why GC ships first

- **Retrofitting GC is the costly path.** The Container Registry added [online GC](https://gitlab.com/gitlab-org/container-registry/-/blob/master/docs/spec/gitlab/online-garbage-collection.md) after years in production, to a system with billions of objects and nothing tracking their references. A new service can build it in from the start.
- **The window is now.** With little data, a GC bug puts fewer objects at risk, GC competes less with API traffic for storage and database connections, and the data is small enough to inspect by hand. The races between GC and the API exist at any scale, but they cost least while the service is new, and that window does not come back.
- **Orphans only grow.** Without GC, nothing frees a blob that nothing references.
- **GC proves the reference tracking.** It is the only consumer of the whole reference lifecycle: add a reference, remove it, confirm none is left, delete. Running it early shows the schema tracks references correctly ([ADR-007](007_database_schema.md)) before data volume makes a bug costly.

### Why data validation can wait

Data validation finds divergence after it happens and prevents none.
GC reclaims blobs that nothing references, and upload purging reclaims abandoned uploads.
Validation catches objects left with no record by a crash or by a failed delete after the move, references kept after their artifact is gone, storage corruption, changes made outside the registry, and bugs in GC or upload purging.
Telling those apart from correct state needs a production baseline, and running GC first gives one.
Constraints 3 and 4 keep anything that diverges in the meantime detectable from the database and storage alone.
If either were missing, validation would need tracking of its own and would have to ship earlier.

### Adoption path

1. GC and upload purging ship first. GC turns on its deletes in the [phases of ADR-025](025_garbage_collection.md#adoption).
1. Data validation starts by reporting: logs and metrics for each divergence it finds, and no automated repair.
1. Repair follows in a later iteration.

## Alternatives Considered

### Do nothing: defer all three

Rejected: it trades the one-time chance to build GC into an empty service for a permanent retrofit, ships the reference-tracking schema unproven under real traffic, and lets orphaned blobs grow with nothing to correct them.

### Ship data validation with GC

It would close the window in which divergence goes unnoticed.
Rejected: validation needs the production baseline that only running GC gives, and unlike GC it has no one-time window, so it adds scope without matching risk reduction.

### Defer upload purging

Abandoned uploads would leave staging objects and session records to pile up: a hygiene cost, not a correctness one.
Rejected: nothing can reference a staging object, so the purge needs no review delay and no recheck under a lock.
It runs as one more GC job.

### Find candidates by listing storage

Walk storage and compare each object with the database.
Rejected: in the Container Registry, listing storage used memory that grew with storage, and a sweep on every instance repeated the same work, until it rebuilt its schema to track references in the database.
The cost grows with total storage, not with what changed.

## Consequences

### Positive

1. GC shows that reference tracking is correct under real traffic before data volume grows.
1. Concurrency bugs in GC are cheapest to find and fix while data volume is low.
1. Data validation can ship later without tracking of its own.

### Negative

1. GC's schema support and background jobs are built before data volume needs them.
1. Until data validation ships, divergence other than unreferenced blobs and abandoned uploads goes unnoticed.
1. Until data validation ships, a GC bug that deletes a referenced blob too early is found only when a client asks for the artifact. Low data volume bounds how many artifacts it hits, not how long it goes unnoticed.

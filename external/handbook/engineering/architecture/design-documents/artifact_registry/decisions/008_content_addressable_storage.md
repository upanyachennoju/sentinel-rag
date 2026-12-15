---
title: "Artifact Registry ADR 008: Content-Addressable Storage"
owning-stage: "~devops::package"
description: "Decision to use content-addressable storage"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

Artifact storage holds the same content many times: package versions with identical dependencies, base container
layers shared across images, and binaries that did not change between versions. The Artifact Registry must balance
deduplication efficiency, operational complexity, per-namespace cost attribution, upload and download performance, and
integrity verification.

Storage is organized around the namespace ([ADR-022](022_namespace_decoupling.md)), which is the isolation and
deduplication boundary.

## Decision

**We use content-addressable storage with SHA256-based identification and namespace-scoped deduplication.**

Every blob is identified by its SHA256 content hash. Identical content within a namespace is stored once; identical
content in different namespaces is stored separately in each ([ADR-022](022_namespace_decoupling.md)). Content paths
are immutable, and a client verifies integrity by comparing hashes.

Content hashes use the `algorithm:hex` format (for example, `sha256:a3b5c7d9...`), following the
[OCI Content Descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md) convention. SHA256 is
the only supported algorithm at launch. Algorithm migration would mean rehashing existing content, dual lookups during
the transition, and deduplication across algorithms; it is out of scope.

We treat SHA256 as collision-free and perform no secondary content comparison (size or bytes) during deduplication. At
1,000 unique blob uploads per second sustained, well above [ADR-003](003_system_requirements.md)'s scale targets,
reaching one trillion stored objects takes about three decades, and the probability of a single collision is then about
10^-53. A 50% collision probability needs about 2^128 objects.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **One blob per namespace and digest.** Identical content in a namespace is stored and recorded once. | Yes |
| 2 | **Paths follow the layout.** The hashed namespace partition comes first, objects are sharded by content hash, and uploads sit flat under the partition. | Yes |
| 3 | **Zero bytes go only to the empty-content hash.** No other content-hash path ever receives a zero-length object. | Yes |
| 4 | **The recorded upload offset never runs ahead of storage.** A mismatch on resume ends the session. | Yes |
| 5 | **The move handles any blob size.** Blobs over the provider's single-copy limit use a multipart copy. | Yes |
| 6 | **A failed source delete after a successful copy is not an error.** | Yes |
| 7 | **The object store is strongly consistent for read-after-write.** | No: it is a property of the provider |

### Storage Path Strategy

Object storage providers shard by key prefix, so many objects under one prefix concentrate writes on a few shards.
GCS [recommends hashing](https://cloud.google.com/storage/docs/request-rate) for high-write sequential workloads, and
S3 limits each prefix to 3,500 writes and 5,500 reads per second. A flat identifier as the top-level prefix would
put all of a namespace's operations under one prefix. The layout is sized for 10x growth, since package formats
generate more operations per byte and traffic is skewed across namespaces.

The storage hierarchy uses multi-level sharding. The root prefix is configurable (default `artifact_registry`), so
deployments can share a bucket with path prefixes ([ADR-006](006_technology_stack.md)):

```plaintext
{root_directory}/
├── {namespace_hash[0..1]}/
│   └── {namespace_hash[2..3]}/
│       └── {namespace_hash}/
│           ├── objects/
│           │   └── {content_hash[0..1]}/
│           │       └── {content_hash[2..3]}/
│           │           └── {content_hash}
│           └── uploads/
│               └── {upload_id}/
```

- `namespace_hash`: SHA256 of the namespace's internal UUIDv7 ID
  ([Top-Level Storage Identity](#top-level-storage-identity)). The first two levels (65,536 prefix buckets) distribute
  writes; the third isolates the namespace.
- `content_hash`: SHA256 of the blob content, used directly as the storage key, with the same sharding.
- `upload_id`: UUID of a temporary upload session.

Both `objects/` and `uploads/` live under the namespace partition, so the move from `uploads/{upload_id}` to
`objects/{content_hash}` never crosses partitions.

Storage paths are reversibly parseable: the namespace hash and content hash can be read from an object key without a
database lookup, so a storage walk can compare each object against the database.

Both [GCS](https://cloud.google.com/storage/docs/objects) and
[S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-keys.html) cap object keys at 1,024 bytes, well above
this layout's length.

**Example paths** (where `73475cb...` is `SHA256(namespace_id)` and `a3ed95c...` is `SHA256(blob content)`):

```plaintext
# Stored object
artifact_registry/73/47/73475cb40a568e8da8a045ced110137e159f890ac4da883b6b17dc651b3a8049/objects/a3/ed/a3ed95caeb02ffe68cdd9fd84406680ae93d633cb16422d00e8a7c22955b46d4

# In-progress upload
artifact_registry/73/47/73475cb40a568e8da8a045ced110137e159f890ac4da883b6b17dc651b3a8049/uploads/550e8400-e29b-41d4-a716-446655440000
```

#### Upload Path Structure

Upload paths are flat under the namespace partition, with no sharding on `upload_id`:

- Upload sessions are tracked in the database, so nothing lists the `uploads/` prefix, and sharding only helps listing.
- S3 and GCS distribute keys by hash internally, so thousands of concurrent UUIDs under one prefix do not create a hot
  partition.
- Upload objects live only for the session (minutes to hours).

A global uploads area outside the namespace partition is rejected: it would turn every completion into a cross-partition
move.

#### Top-Level Storage Identity

**The top-level storage path hashes the namespace's internal UUIDv7 ID**, not a human-readable identifier such as the
slug. A hashed path has no value to rename, so no rename event ever needs to propagate. Each namespace gets its own
top-level partition.

This aligns the storage boundary with the deduplication boundary: identical blobs within a namespace are co-located,
and cost attribution is a sum of blobs under one prefix. Organization merges move no storage: each namespace keeps its
partition, and the surviving organization holds several.

Identical blobs in two namespaces of one organization are stored twice. Cross-namespace overlap is expected to be low:
about 95% of container blobs exist in a single top-level group ([ADR-002](002_storage_deduplication_scope.md)), and
package artifacts are usually unique per version.

#### Content Hash as Object Key

**We use the SHA256 content hash directly as the object key.** Deduplication is then a structural property of storage:
if the destination path exists, the blob is a duplicate and nothing new is written. The path is derivable from the
hash, which also simplifies debugging.

A random identifier per object, with the hash in database metadata, would hide hashes from enumeration and allow
storage reorganization. It is rejected because every deduplication check would need the database, and
the two-phase upload, concurrent upload resolution and deduplication on move all rely on content-hash paths.

### Two-Phase Upload Strategy

**We use a move-based two-phase upload**: content is uploaded to `uploads/{upload_id}`, then moved to
`objects/{content_hash}` after the hash is computed. This per-blob model applies to every format. A multi-file deploy
(for example, Maven JAR and POM) is one upload session per file; atomicity across files is an API concern
([ADR-009](009_api_design.md)).

- **Streaming hash computation**: the hash is computed during the write, never in a second pass over the stored blob.
- **Resumable hash state**: a resumed upload continues from saved hash state instead of re-hashing from the start
  ([Resumable Uploads and Hash State](#resumable-uploads-and-hash-state)).
- **Deduplication on move**: the move destination is the content-hash path. If it exists, the move is skipped.
- **Zero-length blob invariant**: a zero-length object may only be written to the path of the empty-content hash
  (`sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`). The move step checks this before
  writing. Without it, a failed upload that produced zero bytes could overwrite an unrelated blob with an empty object.

The move is cheap: on S3 a `CopyObject` is charged as one PUT with a free delete. It is not a one-way door: if move
costs become a bottleneck, formats that know the hash before upload can write directly to the final path without
changing the layout.

#### Move Semantics on Object Storage

Where a move is a server-side copy and then a delete, it is not atomic:

1. **Copy succeeds, delete fails**: the final object is correct, and the temporary object is left behind.
1. **Copy fails**: the upload fails and the client retries. The blob either exists at its final path or it does not.
1. **Destination exists**: another upload of the same content finished first. The copy is skipped, the source is
   deleted, and a reference is added to the existing blob.

A failed delete after a successful copy is non-fatal on every backend, so callers never branch on provider-specific
failure modes.

The move needs strong read-after-write consistency: a successful copy must be visible to the next read. All
[officially supported object storage providers](https://docs.gitlab.com/administration/object_storage/#object-storage-provider-support)
provide it. An S3-compatible backend with weaker consistency can deduplicate incorrectly under concurrent uploads.

S3's `CopyObject` supports objects up to 5 GB. The move must handle blobs of any size, so larger blobs need a multipart
server-side copy, resolved inside the storage driver.

#### Concurrent Uploads of Identical Content

Concurrent uploads of the same content are tracked independently. Each has its own session and temporary path, and both
compute the same hash. The first to finish moves its object to `objects/{content_hash}`; the second finds the
destination present, skips the copy, deletes its temporary object, and adds its own reference. Deduplication happens at
the move step, not through coordination between uploads.

The storage check and the database reference are not atomic with each other: the second upload can see the object
before the first has committed its blob row. The blob row is unique per namespace and digest
([ADR-007](007_database_schema.md#blob-storage)), so concurrent uploads upsert on that key and settle on one row.

#### Resumable Uploads and Hash State

Multi-GB uploads (container layers, ML models) must resume without re-uploading or re-hashing bytes already received,
which needs intermediate hash state between requests.

**We persist hash state in the database, on the upload session row.** The session's acknowledged size must already be
updated on every chunk so the server can answer `Range` and resume correctly. Adding the serialized hash state (about
100 bytes) to that same partition-local update avoids the two object-storage round-trips per chunk that a sidecar
object under `uploads/{upload_id}/` would need.

Crashes and concurrent writers follow **terminate-on-divergence**: the recorded size is authoritative, the database never
records an offset the backend has not durably received, and on resume a mismatch between the recorded offset and the
staging object terminates the session, so the client restarts. Re-hash salvage is rejected: it cannot certify the
orphaned bytes, so silent corruption could reach a content-addressed path.

Hash state lives and dies with the session row. The staging path holds only blob data.

### Read Path

The object key can be derived from the namespace and content hash, but reads use the key stored on the blob row, not
a recomputed one. Clients verify integrity by hashing what they receive.

The content at a given hash is immutable, so content hashes are natural cache keys: HTTP caches can keep blob responses
keyed by hash with long TTLs.

Content cached from upstream remotes follows the same model, so identical content from different upstreams is
deduplicated. A mutable upstream version (for example, a Maven SNAPSHOT) that changes content produces a new hash and a
new object. Cache invalidation, upstream freshness and read endpoints are API concerns ([ADR-009](009_api_design.md)).

### Blob Lifecycle

Blobs follow a reference-counted lifecycle within each namespace:

1. **Upload**: content goes to `uploads/{upload_id}`, hashed while streaming.
1. **Deduplication check**: if an object exists at the content-hash path, the upload is discarded; otherwise it is
   moved there. No database coordination is needed for the check, except while a reclaim is pending, when ADR-025
   rechecks storage under the blob-row lock.
1. **Reference tracking**: repositories in one namespace can reference the same blob. Each reference is an attachment
   row ([ADR-007](007_database_schema.md#blob-storage)).
1. **Dereference**: deleting an artifact or version removes its reference. The blob stays in storage.
1. **Orphaned upload purging**: uploads never completed leave objects under `uploads/`. A single coordinated job, not one
   per instance, finds expired sessions in the database and deletes their objects. It never enumerates storage and
   works on a bounded set of records.
1. **Garbage collection**: a background process deletes blobs with no references, within one namespace. The delete
   order, and the race rules between collection and concurrent uploads, are in
   [ADR-025](025_garbage_collection.md#what-must-always-hold).

## Consequences

### Positive

1. **Immutable content**: any change to content produces a different hash and a different location.
1. **Integrity verification**: clients detect corruption or tampering by comparing hashes.
1. **Upload optimization**: clients can check by hash and skip uploading content that already exists.
1. **Cross-repository blob sharing**: within a namespace, referencing a blob from another repository is a database-only
   operation. This enables OCI cross-repository mount, and stores a library published to several repositories once.
1. **Simple concurrent uploads**: concurrent uploads of identical content converge on one location without conflict.
1. **Content-based caching**: CDN and proxy caches can key on content hashes.

### Negative

1. **Hash cost**: every upload hashes its whole content. Streaming hides the latency, but CPU cost grows with size.
1. **Two-phase upload complexity**: every upload is staged, hashed and moved.
1. **Non-atomic move**: where a move is a copy and then a delete, a failure between them leaves an orphaned temporary
   object.
1. **Reference tracking is correctness-critical**: a bug can collect a blob too early (data loss) or never (storage
   leak).
1. **Cross-namespace duplication**: identical blobs in different namespaces of one organization are stored separately,
   a trade-off for isolation and simplicity.
1. **Database-storage divergence**: blob records and stored objects can diverge, for example after a crash between the
   storage write and the database commit. Reconciliation is a separate process.
1. **Database lookups on upload**: every upload needs database queries for references and sessions, though the
   deduplication check itself is storage-level.

## Alternatives

### Instance-wide content-addressable storage

Deduplicate across all organizations, storing identical content once per instance. Deleting a blob then needs a
reference check across every organization, shared references reveal what content other organizations hold, costs must
be split across organizations, garbage collection depends on other organizations, and restoring one organization can
need another's blobs.

**Why rejected:** the savings over namespace-scoped deduplication are low single digits
([ADR-002](002_storage_deduplication_scope.md)), and do not justify the complexity and security risk.

### No deduplication

Store every upload as a separate object, with no hashing or reference counting. This is the simplest option: no
two-phase upload and no garbage collection. For container images it costs more than the 36% that repository-level
deduplication adds over instance-wide ([ADR-002](002_storage_deduplication_scope.md)), gives no
integrity verification or upload optimization, bills customers for duplicate content, and falls behind registries that
deduplicate by checksum.

**Why rejected:** the storage overhead and the missing integrity verification are unacceptable for an enterprise
artifact registry.

### Confirm-in-place upload

Upload under a temporary identifier, confirm in place with Redis tracking, and check for duplicates. The hash is not
known until the upload completes, so the object must still move to its content-addressed path: the same storage
operations as a move, plus Redis as a hard upload dependency and Redis coordination for concurrent uploads of the same
content.

**Why rejected:** it adds a dependency without saving storage operations.

### Direct-to-final-path upload

Write straight to the content-hash path when the client supplies the hash up front (for example, an OCI push with a
`digest` parameter), skipping the move. Maven, npm and generic uploads supply no hash, so the staged path is still
needed, and two code paths would remain. Concurrent uploads of the same content would write the same path, and an
abandoned upload in `objects/` could only be told apart from a valid blob through the database, while an object under
`uploads/` is safe to delete once its session expires.

**Why rejected:** it does not remove the staged path. It stays open as an optimization for formats that know the hash.

## References

- [ADR-002: Storage Deduplication Scope](002_storage_deduplication_scope.md)
- [ADR-003: System Requirements](003_system_requirements.md)
- [ADR-006: Technology Stack](006_technology_stack.md)
- [ADR-007: Database Schema](007_database_schema.md)
- [ADR-009: API Design](009_api_design.md)
- [ADR-022: Namespace Decoupling](022_namespace_decoupling.md)
- [ADR-025: Garbage Collection](025_garbage_collection.md)
- [GitLab Object Storage Provider Support](https://docs.gitlab.com/administration/object_storage/#object-storage-provider-support)

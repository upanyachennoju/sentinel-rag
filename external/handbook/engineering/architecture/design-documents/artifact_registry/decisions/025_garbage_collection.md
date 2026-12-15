---
title: "Artifact Registry ADR 025: Garbage Collection"
status: accepted
owning-stage: "~devops::package"
description: "Per-namespace online deferred garbage collection, serialized on the blob row"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Summary

When a client deletes a tag, a version or a cached file, the Artifact Registry removes the metadata, but the content-addressed blob and its storage object stay.
Without garbage collection (GC), storage grows without bound.

The Artifact Registry reclaims storage with per-namespace, online, deferred GC.
A blob becomes a candidate when its last reference in its namespace goes.
The candidate waits out a review delay, is checked again under a lock on the blob's row, and only then is its object deleted, before the row.
A re-push during the delay rescues it.
GC never decides which artifact to keep, and it never reads a manifest or a package.

## Motivation

Blobs are content-addressed ([ADR-008](008_content_addressable_storage.md)) and deduplicated within a namespace ([ADR-002](002_storage_deduplication_scope.md), [ADR-022](022_namespace_decoupling.md)).
[ADR-010](010_data_retention.md) gives GC its contract: reclaim the blobs nothing references, and leave every decision about which artifacts to keep to the formats, lifecycle and retention.
Every delete and every expiry already removes references; nothing turns those removals into freed storage.

Two properties make GC hard, and neither depends on scale:

1. **A reclaim must never break a live artifact.** Deleting a blob an artifact references, or one a push is about to reference, loses data for good.
1. **A delete cannot be undone.** A GC bug does not corrupt a record someone can repair. It destroys bytes.

The GitLab Container Registry is the production precedent.
It moved from offline mark-and-sweep to an [online model](https://gitlab.com/gitlab-org/container-registry/-/blob/master/docs/spec/gitlab/online-garbage-collection.md): a review queue with a delay, so a re-push can rescue a blob before it goes.
The Artifact Registry keeps that shape.
Its narrower deduplication boundary lets it close what the Container Registry left open: deduplicating instance-wide made the delete-time lock that closes the worst push-versus-GC race too costly there, so that race stayed.

### Goals

1. Reclaim every blob that nothing in its namespace references, without blocking writes.
1. Never delete an object a committed reference points at, or one a push in progress relies on.
1. One mechanism for every format: Maven, npm and Container/OCI, hosted and remote.
1. Operators can halt blob reclamation at once, see the queue, and see which blobs keep failing.

We know GC works when deduplicated storage per namespace drops a review delay after deletes, the queue drains, and no pull ever finds a missing object.

### Non-Goals

1. Deciding which tags, manifests, versions or cached files to keep. Formats, lifecycle, retention and cleanup policies own that, including untagged manifests, which stay retained artifacts.
1. Expiring soft-deleted artifacts, or evicting remote caches by size or age. Those remove references, and GC reclaims what they leave.
1. Finding leaks GC cannot see from the database: an orphaned reference row, or an object with no blob row. The reconciliation service in [ADR-011](011_data_reconciliation.md) owns those.
1. Purging a whole namespace.

## Proposal

GC is online, because it learns a blob is unreferenced from the delete that removed the reference, not by walking storage.
It is deferred, because a reclaim never runs with the delete: a delay, a recheck and a lock close the race with a re-push.
It is per namespace, because deduplication is, so every reference count, lock and reclaim stays inside one namespace and needs no global coordination.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **The reference count is the attachment count.** A blob is reclaimable only when no attachment in its namespace references it. GC keeps no reference tables, computes no reachability and parses no artifact, so a crafted manifest cannot steer it. | Yes: whether a blob is reclaimable depends only on its attachments |
| 2 | **One lock serializes every race.** Every write that adds or removes an attachment, and every reclaim, first locks the blob's row. Writes take blob rows in one fixed order. | Yes: no attachment write or reclaim runs without the blob-row lock |
| 3 | **Only the zero transition captures.** Removing the last attachment records a candidate in the same transaction. A new attachment clears it in the same transaction. A missed capture leaks storage; it never deletes early. | Yes: removing the last attachment records a candidate, and a new attachment clears it |
| 4 | **Review, then recheck.** A candidate waits a review delay of at least one hour. Then cleanup, under the lock, confirms the candidate is still due and rechecks attachments before any delete. | Yes: a review delay under one hour is refused, and no blob is deleted before its candidate's delay ends, or while it has an attachment |
| 5 | **A fresh blob is never reclaimed.** A blob younger than a fixed grace window, measured from its row's creation, is never captured by the backstop scan or deleted by cleanup. The window is not configurable. | Yes: neither the backstop scan nor cleanup takes a blob younger than the grace window, and no setting changes the window |
| 6 | **Storage first, then the row.** Cleanup deletes the object before the blob row, in one transaction. A crash leaves the row and its candidate, and a live candidate tells the next upload to check storage before it trusts the row. | Yes: a crash in cleanup never leaves an object without its blob row, and the next upload then checks storage before it trusts the row |
| 7 | **A deduplicated upload trusts nothing a reclaim may have touched.** When an upload finds an existing blob row with a live candidate, it checks storage again under the lock and clears the candidate at commit. For a fixed window after a timed-out delete, it answers a retryable `503` instead of trusting the object. If the object is gone, it deletes the row under the lock and commits, then uploads as a new blob, so no lock is held across the upload. | Yes: an upload never commits against a blob row whose object is gone, or inside the window after a timed-out delete |
| 8 | **No caller waits without a bound.** A request waits a bounded time for the lock and answers a retryable `503` on timeout or deadlock. Cleanup never waits: it requeues. Every storage call made under the lock is time-bounded. | Yes: a lock wait past its bound, or a deadlock, answers a retryable `503`; cleanup requeues instead of waiting; and a storage call under the lock stops at its bound |
| 9 | **Persistent failure backs off, and nothing is set aside.** Every failed delete, a definite error or a timeout, counts a failure and moves the candidate's next attempt out by a per-candidate backoff that doubles to a daily cap, and cleanup keeps retrying. GC cannot tell an outage from one object nobody can delete, so it treats both the same way. A candidate at ten failures counts as stuck for the status route and an alarm, and a delete-error rate is the fleet-wide signal. | Yes: no failed delete ends a candidate's retries, each failure waits longer than the last up to the cap, and a candidate at ten failures is counted as stuck |
| 10 | **Blob reclamation can be stopped, and starts off.** Configuration turns reclamation on, and it is off by default. Where a flag service exists, a kill-switch flag also halts it without a deploy, and fails closed. The staging sweep is not gated: an expired upload never became a blob, so nothing can rescue it. | Yes: reclamation is off by default, and where a flag service exists, the flag halts it, also when the service does not answer |

### Pros

1. No stop-the-world: GC reclaims continuously and never blocks writes.
1. One lock closes the capture race, the push race and the crash case.
1. One mechanism for every format, with no per-format reference tracking.
1. A wrong delete upstream stays recoverable for the whole review delay.
1. The per-namespace boundary bounds any contention or mistake to one tenant.

### Cons

1. **Space comes back late.** Storage frees a review delay after the delete, so users and operators must be shown pending reclamation.
1. **A lock on the write path.** Two writes that share a blob in one namespace serialize briefly. Its cost under real traffic is unmeasured until production.
1. **Two data-loss paths stay open.** The first is a publish that leaves its blob unattached past the one-hour floor on the review delay, so every publish path must attach before that floor. A path that could not attach in time would need the storage layer to let a format protect a blob until a deadline. The second path: once the window after a timed-out delete closes, a deduplicated upload can trust an object that the delete still removes later.
1. **A blob in constant use is never reclaimed.** If its last reference keeps coming back inside the review delay, it stays. That is intended: it costs one blob's storage and protects the next push.
1. **The backstop scan is the only safety net at launch**, because [ADR-011](011_data_reconciliation.md) defers reconciliation.

## Design and implementation details

### Candidate lifecycle

```mermaid
stateDiagram-v2
    [*] --> Tracked: last attachment removed
    Tracked --> [*]: attachment added again
    Tracked --> Due: review delay elapses
    Due --> [*]: recheck finds an attachment
    Due --> Reclaimed: no attachment, past the grace window
    Due --> Tracked: lock busy, delete failed, or inside the grace window
    Reclaimed --> [*]: object deleted, then the blob row
```

The review queue is its own table, not the job backend's.
The delay has to be re-evaluated against live attachments at dequeue, and the candidate has to outlive any single job attempt to serve as the crash marker.

### Jobs

GC runs as background jobs on the job backend chosen in [ADR-006](006_technology_stack.md):

1. A sweep feeds due candidates to cleanup, oldest first, in bounded batches.
1. Cleanup locks, rechecks and deletes. It is the only job that destroys blob bytes.
1. A low-frequency backstop scan finds zero-attachment blobs older than the grace window that capture missed.
1. A staging sweep deletes the staging objects of expired uploads, which never became blobs.

### Lock order and contention

A delete locks its artifact row, then its blob rows.
A push locks its blob rows first, in ascending digest order, because its artifact row does not exist yet.
The two orders can deadlock; the database aborts one side, and that side answers `503`.
A caller that cannot wait, such as a cache fill that runs after the response, skips its write instead.

### Operations

Operators see GC through queue metrics, lock-wait timing, and an event for every object delete.
Alarms cover a queue that stops draining, a delete-error rate, a rising count of stuck candidates, a reclaim spike, and a halt.
Per-namespace status, with a stuck count, is on the platform-only API, and the runbook query lists stuck candidates by namespace and digest.

### Adoption

1. **Capture only.** Candidates are recorded, the backstop scan runs, and nothing is deleted. Metrics show the re-reference timing.
1. **Recheck and discard.** Cleanup runs end to end except the storage delete.
1. **Delete.** The irreversible delete turns on only once the team has shown that every write path takes the lock and loses no race with cleanup, that cleanup never reclaims a blob inside the grace window, and that the review delay fits observed re-push timing.

## Alternative Solutions

### Do nothing

Storage grows without bound, and users pay for bytes no artifact references.
Rejected: [ADR-010](010_data_retention.md) commits the registry to reclaiming them.

### Offline mark-and-sweep

Walk all storage, mark what live metadata reaches, and delete the rest.
Rejected: it must stop writes or risk deleting a blob a push is about to reference, its cost grows with total storage rather than with churn, and an interrupted sweep cannot resume cleanly.

### Synchronous deletion

Delete the object when its last reference goes.
Rejected: it races a re-push that relies on the object, at any scale.

### Database triggers for capture

Record candidates with triggers on the attachment table.
Rejected for three reasons:

1. Every attachment write takes the blob-row lock before it writes, in one fixed order.
   A row trigger cannot keep that order: a delete locks the attachment row before its trigger runs, and a multi-row delete reaches blob rows in scan order instead of ascending digest order.
   The attachment store, which every attachment write goes through, keeps the lock, so a trigger would replace only capture and clear.
1. Capture needs inputs that live in the application.
   They are the review delay, what removed the attachment, and the re-reference time the delete rollout reads.
1. A trigger adds coverage only for writes outside the store.
   Those writes can only miss a capture or miss a clear.
   A missed capture leaks until the backstop scan.
   A missed clear is discarded by cleanup's recheck.

Revisit if a write path ever bypasses the store.

### Lock the queue row, not the blob row

Keep the write path lock-free, as the Container Registry does.
Rejected: the blob row is the durable invariant, so one lock covers every race; a queue-row lock needs separate answers for the push race and the crash case.

### An advisory or Redis lock on the digest

Rejected: it is an extra acquisition that nothing enforces, an advisory key can collide across digests, and Redis adds a failure domain to an irreversible path.
Revisit if blob-row waits prove to be a bottleneck.

### Delete the row first, the object later

Commit the metadata change, then delete the object out of band, so no transaction holds the lock across a storage call.
Rejected: a crash between the steps leaks an object with no row, which nothing in GC can find.
It is the first option to revisit if the bounded hold hurts write latency.

### Materialized manifest-to-layer edges

Rejected: reachability is not GC's to compute, and reading manifests would let a crafted one influence what GC reclaims.

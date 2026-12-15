---
title: "Artifact Registry ADR 002: Storage Deduplication Scope"
owning-stage: "~devops::package"
description: "Decision to scope storage deduplication to the namespace rather than the instance"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

Content-addressable storage ([ADR-008](008_content_addressable_storage.md)) stores identical content once within some boundary.
The boundary could be the instance, a tenant, or a single repository.
It decides how storage is attributed to customers, what garbage collection must coordinate, whether shared content leaks across tenants, and what a restore touches.

The Container Registry deduplicates instance-wide on GitLab.com.
Its cost calculations span partitions, its garbage collection is held back by references across namespaces, and its storage is hard to attribute to a customer.

Measurements on GitLab.com show a tenant-sized boundary keeps nearly all of the benefit:

- **Container images:** deduplicating per top-level group stores about 4% more than instance-wide, and per repository about 36% more. At least 95% of blobs appear in only one top-level group.
- **Maven packages:** deduplication saves 3.68% instance-wide, 3.62% per top-level group and 2.11% per repository.

## Decision

**Deduplication is scoped to the namespace.**

Identical content is stored once within a namespace, and separately in each namespace that holds it.
The namespace is the tenant's storage boundary ([ADR-022](022_namespace_decoupling.md)).
The scope applies to every format and to all content, whether a client uploaded it or a remote cache fetched it.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Identical content is stored once per namespace.** The same content uploaded twice in one namespace, from any repository or format, or fetched by a remote cache, is one stored blob. | Yes: storing the same content twice in one namespace leaves one blob |
| 2 | **No blob is shared across namespaces.** Identical content in two namespaces is two blobs, and no reference in one namespace points at another namespace's blob. | Yes: every reference points at a blob of its own namespace |
| 3 | **A namespace's storage counts each of its blobs once.** Its usage is the sum of its own blobs' sizes, however many artifacts reference each. | Yes: reconciliation recomputes a namespace's usage as the sum of its blobs' sizes, each counted once |
| 4 | **Nothing about a namespace's blobs depends on another namespace.** Usage, garbage collection and a restore of one namespace read no other namespace's data. | Yes: reclaiming or counting a blob reads only its own namespace's references |

## Consequences

### Positive

1. **Clear cost attribution**: a namespace's storage is the sum of its own blobs, with no split across tenants.
1. **Bounded operations**: queries, garbage collection and backups stay within one namespace.
1. **Isolation**: a namespace cannot reference, or learn about, another namespace's content.
1. **Self-contained recovery**: one namespace restores without touching another.
1. **Instance-wide where it costs nothing**: an instance with a single namespace deduplicates instance-wide.

### Negative

1. **Cross-namespace duplication**: popular content, such as base images and public packages, is stored once in each namespace that holds it. The extra storage is in each customer's own footprint.
1. **Deduplication spans repositories**: usage tracks blobs shared by repositories in one namespace, and garbage collection handles concurrent operations on them ([ADR-025](025_garbage_collection.md)).

## Alternatives

### Instance-wide deduplication

Store identical content once per instance, whichever tenant uploads it.
It uses the least storage.

Rejected: attributing cost needs reference counts across every tenant, deleting a blob needs a check across every tenant, shared references reveal what content other tenants hold, a restore can need another tenant's blobs, and the first uploader of popular content pays for everyone.
The measured savings over a tenant-sized scope are low single digits, and the Container Registry shows the operational cost.

### Top-level group deduplication

Store identical content once per top-level group, an entity GitLab already has.

Rejected: the registry's tenant is the namespace, not the group, so usage would need roll-ups to the tenant, which are hard to keep correct at scale, and it would deduplicate less than the namespace does.

### Repository-scoped deduplication

Store identical content once per repository.
It isolates repositories fully and makes garbage collection and attribution simplest.

Rejected: it stores about 36% more for container images, and it charges a customer again for content they already hold in another repository.

### Do nothing: no deduplication

Store every upload as its own object.
[ADR-008](008_content_addressable_storage.md) rejects it: it costs more than repository-scoped deduplication and loses content-addressed integrity.

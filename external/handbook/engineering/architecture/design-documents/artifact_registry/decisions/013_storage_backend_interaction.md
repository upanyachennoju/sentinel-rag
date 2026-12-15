---
title: "Artifact Registry ADR 013: Storage Backend Interaction"
owning-stage: "~devops::package"
description: "Storage backend + CDN pairings, signed URL generation, redirect target routing, and download metadata propagation"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

When the service redirects a download ([ADR-005](005_artifact_delivery_mode.md)), it answers with a signed URL, and the client fetches the bytes from a CDN or straight from blob storage.
So the service has to settle which CDN may front which storage, which clients skip the CDN, and how a download it never sees is attributed to a namespace.
When the service streams a download instead, it signs no URL, uses no CDN and sees the whole transfer, so this ADR does not apply.

The Container Registry has served downloads this way on GitLab.com for years, at tens of petabytes of egress a month and a CDN cache hit rate above 85%.
The Artifact Registry adopts the same design.
[ADR-006](006_technology_stack.md) keeps blobs in object storage and makes a CDN optional, and this ADR sets the rules every pairing of the two must meet.

## Decision

**The CDN fronts the same provider's blob storage, and the service signs every download URL for one whole object. A redirected download is attributed to its namespace from the object path in the provider's access logs, never from anything a client can change.**

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **The CDN fronts its own provider's blob storage.** A deployment pairs a CDN only with the same provider's blob storage, for example Google Cloud CDN with GCS, or CloudFront with S3. | Yes: a configuration that puts a CDN in front of another provider's blob storage is refused at startup |
| 2 | **The CDN checks the signature before it serves, cache hits included.** A private blob never leaves the cache without a valid signature. | Yes: a request with a missing, altered or expired signature is refused, also when the object is cached |
| 3 | **Signing never splits the cache.** Every signed URL for one object reads the same cache entry, whatever its signature or expiry. | Yes: a second URL signed for a cached object is served from the cache |
| 4 | **The CDN caches large objects.** Container layers and other large artifacts reach tens of gigabytes, so a pairing caches objects of at least 50 GB. | No: the limit is set by the CDN provider |
| 5 | **A signed URL covers one whole object.** The service signs the full object URL, never a shorter prefix, so the signature covers the whole path, the namespace hash included. | Yes: every signed URL the service issues authorizes exactly one object |
| 6 | **Attribution comes from the path alone.** A signed URL carries no attribution data in its query string, because a client can edit anything the signature does not cover. | Yes: no signed URL carries attribution data, such as a namespace or a user, outside its path |
| 7 | **Every client request is logged with its full object path.** The access logs record the full object path of every client request, whether the CDN or blob storage served it. | Yes: a download by either route leaves an access-log entry that holds the full object path |
| 8 | **Switching pairings is a configuration change.** Moving between supported pairings needs no change to the application. | Yes: each supported pairing runs on the same build, selected by configuration alone |

### Supported pairings

The CDN and the blob storage come from one provider, for same-network cache fills, native signed URL validation and operational alignment.
The service signs every URL itself, server-side: with the CDN's native scheme for a CDN URL, and with the storage provider's native scheme for a direct one.

### Interaction patterns

With a CDN in front, a redirect sends the client one of two ways:

- **A client outside the provider's network goes to the CDN.** The CDN checks the signature and serves a cache hit, or on a miss fills its cache from blob storage over the provider's network.
- **A client inside the provider's network can go straight to blob storage.** Serving it from blob storage over the provider's network costs less than CDN delivery. The bypass is optional for each pairing: where the price gap is small, the routing adds complexity without benefit.

### Download metadata propagation

After a redirect, the service cannot see the download: whether the client finished it, how many bytes it got, or whether it failed.
The provider's access logs record the outcome: the CDN's logs for a request the CDN served, and blob storage's logs for a direct one.
The object path holds the namespace hash ([ADR-008](008_content_addressable_storage.md#storage-path-strategy)), so every log entry names the namespace that owns the blob.
Constraints 5 to 7 keep that true for every pairing, present or future.

## Consequences

### Positive

1. **Proven at scale**: the design mirrors the Container Registry on GitLab.com.
1. **Attribution across the redirect**: the namespace in the signed path closes the visibility gap that redirect mode leaves on GitLab.com.

### Negative

1. **Coupled pairing**: the CDN is tied to the blob storage provider. Deployments are usually all-GCP or all-AWS, so this rarely limits anyone, and a [cross-provider CDN](#cross-provider-cdn-for-example-cloudflare) stays possible.
1. **CDN delivery cost at scale**: provider-native CDNs charge for each GiB delivered, in tiers, so at high traffic volumes the CDN can become a significant cost.

## Alternatives

### Do nothing: no CDN

Redirect every download straight to blob storage.
Rejected: at any non-trivial traffic volume, a CDN cuts blob storage egress, lowers download latency through edge caching, and raises availability.

### Cross-provider CDN (for example, Cloudflare)

One CDN in front of every storage provider, so deployments diverge less in configuration.
A cost analysis at Container Registry scale showed significant potential savings, from Cloudflare's unmetered delivery.

Deferred: Cloudflare needs custom infrastructure to validate signed URLs (a WAF rule or a Worker), manual cache key stripping, and a way to extract download metadata that nobody has validated.
Filling its cache across networks costs materially more than a same-network fill.
The Artifact Registry starts from zero traffic, so the savings do not matter yet.

The option is not foreclosed: a cross-provider CDN can be added later as a new pairing, by revisiting constraint 1.

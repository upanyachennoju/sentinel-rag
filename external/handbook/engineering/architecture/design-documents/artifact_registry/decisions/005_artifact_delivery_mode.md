---
title: "Artifact Registry ADR 005: Artifact Delivery Mode"
owning-stage: "~devops::package"
description: "Decision to support redirect and proxy artifact delivery as a two-axis model: an instance-level default with an always-available per-namespace override"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

When a client downloads an artifact, such as a container layer, a Maven JAR or an npm tarball, the service serves it from object storage in one of two ways:

1. **Redirect:** the service answers with a redirect to a pre-signed storage URL, and the client fetches the bytes from storage, or from the CDN in front of it ([ADR-013](013_storage_backend_interaction.md)).
   Artifact bytes never pass through the service.
1. **Proxy:** the service reads the object from storage and streams it to the client.
   Every byte passes through the service.

The Container Registry and the GitLab monolith both support both patterns.

### Why proxy is needed

Redirects fail in real deployments, as the GitLab [object storage documentation](https://docs.gitlab.com/administration/object_storage/) lists:

- A firewall blocks the clients from the storage endpoint, which is common in regulated and offline networks.
- The storage certificate comes from a CA the clients do not trust, which is common with third-party S3-compatible backends.
- The storage endpoint is private, for example inside a VPC.
- Storage serves plain HTTP, so a client that reached the registry over HTTPS is downgraded.
- A browser client cannot follow a cross-origin redirect unless storage sends CORS headers.
- A pre-signed URL is time-limited but not tied to a user, and some organizations require that artifact bytes never leave the service's network boundary.

### Why one instance-wide switch is not enough

The service serves GitLab.com, GitLab Dedicated and GitLab Self-Managed.
A GitLab Self-Managed or GitLab Dedicated instance can also use the GitLab.com registry as its remote backend.
Its clients may sit behind a corporate firewall that cannot allowlist the storage provider's IP ranges, while most GitLab.com namespaces reach storage directly.
Namespaces on one instance, or in one organization, can have different network constraints, so the choice has to be available per namespace ([ADR-022](022_namespace_decoupling.md)), whatever the instance default is.

## Decision

**The service supports both redirect and proxy delivery, chosen on two axes: an instance default, and a per-namespace override that every instance offers.**

- **Instance default.** Redirect is the recommended default: every response is small, so timeouts stay tight, the service's footprint stays small and the CDN does the heavy lifting.
  Proxy is the default for a deployment whose clients cannot reach storage.
  The default is service configuration.
- **Per-namespace override.** Every namespace has one, unset at first.
  Unset, the namespace inherits the instance default as its effective pattern.
  Set to redirect or proxy, it forces that pattern for the namespace.
  GitLab organization owners manage it.

The granularity is the namespace: not the organization, the repository or the artifact.

### Metadata documents

The two axes decide how artifact content is delivered: opaque payload bytes, such as container layers, Maven artifacts and npm tarballs.
A generic binary media type is correct for those, and a pre-signed URL serves them faithfully.

A format metadata document whose clients check its declared media type always streams, whatever the axes resolve to.
Each format's spec lists which of its documents qualify.

The reason is deduplication.
A pre-signed URL serves the object's stored media type, and storage keeps every object under one generic binary type.
Blobs are deduplicated by digest with no format dimension ([ADR-008](008_content_addressable_storage.md)), so one digest reachable under two formats cannot carry two correct types: the type belongs to the format's metadata, not to the object.
A streamed response lets the service set the header itself.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **A download of stored artifact content follows the effective pattern.** | Yes: under each combination of instance default and override, stored artifact content is redirected or streamed as the effective pattern says |
| 2 | **Every instance offers the override.** No instance setting disables the per-namespace override or changes what it means. | Yes: under either instance default, setting a namespace's override changes how that namespace's artifacts are delivered |
| 3 | **A listed metadata document always streams.** A document its format's spec lists streams with its declared media type, whatever the axes say. An unlisted document follows the axes. | Yes: with redirect as the effective pattern, a listed document is served with its declared media type and an unlisted one is redirected |
| 4 | **Every storage backend supports both patterns.** A supported backend can both sign a URL for a stored object and stream it. | Yes: each supported backend serves the same stored object both ways |
| 5 | **Operators can tell the patterns apart.** Metrics and logs say whether each download was redirected or streamed, so operators can track bandwidth, latency and capacity per pattern. | Yes: each served download is counted under the pattern it took |

## Consequences

### Positive

1. **Network restrictions do not block customers.** A deployment behind a firewall, with an untrusted CA or with private storage uses the registry through proxy, with no workaround.
1. **Parity with GitLab.** The Container Registry and the monolith both proxy downloads, so customers moving from them lose nothing.
1. **One surface everywhere.** Operators see one instance setting and one per-namespace override on every deployment, so GitLab.com can serve namespaces with different network constraints without sending all traffic through the service.

### Negative

1. **Two response shapes on the download path.** A small redirect and a large streamed body differ in timeouts, memory and error handling.
1. **Proxy traffic costs more.** A streamed download uses much more bandwidth and memory than a redirect, and a few busy proxy namespaces can take a large share of capacity, so capacity planning accounts for the share served by proxy.
1. **Proxy loses the CDN.** A streamed download gets no edge caching, which raises storage load and download latency.
1. **Neither axis shows on a metadata read.** A listed document is served the same way whatever the axes say, so the exemption has to be documented where operators look, because it cannot be inferred from behavior.

## Alternatives

### Do nothing: redirect only

The service always redirects.
Customers whose clients cannot reach storage solve that outside the service, with a VPN, a proxy sidecar or firewall rules.
It is the simplest design: every response is small, timeouts stay tight, memory stays low and the CDN always helps.

Rejected:

- Firewalls, untrusted certificate authorities and private backends affect GitLab customers.
- It is a regression from the Container Registry and the monolith, which both proxy.
- It blocks a GitLab Self-Managed or GitLab Dedicated instance whose clients cannot reach GitLab.com's storage.

### Three instance modes: redirect, proxy and hybrid

The instance picks one mode.
Redirect and proxy never read the per-namespace override, and hybrid reads it on each request, over a redirect default.
The two fixed modes would skip the override read.

Rejected:

- The override means something in one mode and nothing in the other two.
  Operators have to know the mode to read a namespace's setting, and namespace owners cannot tell whether theirs takes effect.
- It expresses nothing more: each mode is an instance default with no overrides, or with some set to the opposite pattern.
- It saves nothing, because the request already loads the namespace.
- A fixed mode cannot take one exceptional namespace without changing the mode for the whole instance.

### Per-repository override

Finer control: a namespace could redirect most repositories and proxy a few.

Rejected: a network constraint belongs to the clients' environment, so a client that cannot reach storage cannot reach it for any repository in the namespace.
Per-repository settings add management work, and repositories in one namespace behaving differently confuses users.

### Metadata documents redirected, with the media type set on the pre-signed URL

Keep metadata documents on the redirect path, and set the media type per request through the storage backend's content-type URL parameter.
Metadata reads would keep CDN offload, and both axes would govern every download.

Rejected, because it is not portable.
Whether the parameter takes effect depends on the storage backend and CDN pairing: behind Cloud CDN it cannot work, and a pairing that gets it wrong serves the wrong type with nothing in the response to say so.
Redirecting metadata reads to a directly signed storage URL would work, but it gives up CDN caching on the hottest, smallest objects and adds a third serving mode.

Revisit if a format's listed documents are large enough that streaming them costs real bandwidth.

### Metadata documents redirected, with the media type stored at write time

Store each document with its correct media type.
It leaves signing and the CDN untouched.

Rejected: one deduplicated object cannot carry two correct types, and it repairs nothing already stored, because an immutable document is never rewritten.

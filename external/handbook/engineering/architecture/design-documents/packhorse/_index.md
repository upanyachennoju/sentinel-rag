---
title: "Packhorse"
description: "Architecture and deployment design for Packhorse, a Git fetch proxy that reduces Gitaly load through request coalescing and packfile caching."
status: ongoing
creation-date: "2026-09-04"
authors: [ "@divya_gitlab"]
coaches: [ ]
dris: ["@sdhanak", "@divya_gitlab", "@eric.p.ju"]
owning-stage: "~devops::tenant scale"
participating-stages: []
toc_hide: true
---

<!-- vale gitlab_base.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

Packhorse is a read-through cache for `git-upload-pack`. It sits between
Git clients and the upstream GitLab instance, and serves shallow-clone
responses from a local disk cache, or from object storage, when the same
`(repo, wants, haves, depth, done)` has been fetched recently.

Packhorse is one workstream of
[Next Gen Git](https://gitlab.com/groups/gitlab-org/-/epics/22711). Delivery is
tracked in three epics:
[dotCom](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2019),
[self-managed](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2119), and
[dedicated](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2082).

This document is the single reference for Packhorse's architecture and how it
deploys onto the three GitLab targets.

## Motivation

CI pipelines fan out into hundreds of jobs that clone the same repository
within seconds. Every one of those jobs reaches Gitaly, and
Gitaly recomputes a pack from input that has not changed since the job before it.

Packhorse addresses that in three ways:

1. Concurrent identical fetches collapse into a single upstream fetch. The first
   request fetches; the rest wait on its response.
2. A completed upstream fetch is stored under a content-addressed key. Later
   requests with the same key are served from local disk without contacting the
   upstream.
3. Git protocol v2 lets a server answer a fetch with a URL instead of the pack
   itself. Packhorse uploads a cached pack to object storage once, then answers
   later fetches with a signed link and an empty pack. The client downloads
   from the bucket directly. A client that does not advertise packfile URI
   support receives the packfile directly in the `git-upload-pack` response.

### Goals

- Reduce upstream load from repeated, cacheable shallow CI fetches.
- Serve a cache hit only to a credential the upstream has accepted for that repository, in every topology.

### Non-goals and limitations

Packhorse does not cache every Git workload. The current deployment targets
shallow CI fetches. The default cacheable depth range is 1 through 30 commits.
Operators can raise the upper limit with `packhorse.maxDepth`, up to a supported
maximum of 100. The chart's values schema refuses a value outside 1 through 100,
and Packhorse refuses it again at startup, so a misconfiguration never caches
deeper than that. The measurements behind these numbers, and when to raise the
limit, are in the
[fetch depth section of the configuration guide](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/configuration.md#fetch-depth).

Packhorse does not cache:

- Full clones or fetches without a positive `deepen` value.
- Fetches deeper than the configured `packhorse.maxDepth`.
- Partial clones that use `filter`, including `blob:none` requests used by
  agent workloads.
- Requests that use `want-ref`.
- Git protocol v0 or v1 requests.

These requests continue to the configured upstream. The reduction in overall
Gitaly load therefore depends on how much traffic consists of repeated,
cacheable shallow CI fetches. Cache hit rate describes cacheable traffic only.
The dry-run deflection metric measures the share of all observed fetches that
would avoid the upstream.

## Design

### What is cacheable

At the request level, a fetch is cacheable only when all of the following
conditions are met:

- It uses Git protocol v2 and the `fetch` command.
- It has a positive `deepen` value no greater than `packhorse.maxDepth`.
  The default is 30 and the supported maximum is 100.
- It includes at least one explicit `want`.
- It does not include `filter`.
- It does not include `want-ref`.

Requests that do not meet these conditions are sent to the configured upstream
without using the cache.

### The cache key

The key is a SHA-256 over the repository path, the sorted `want` list, the
depth, and the `done` flag. When the request carries `have` lines, a hash of
the sorted haves goes in too; when it carries none, that component is absent
rather than empty.

`done` is in the key because a protocol v2 negotiation's first round and second
round share wants and haves but return different bodies. Round one answers with
`acknowledgments`, round two with the `packfile`. Without `done` in the key the
two would cross-serve.

### credmac

Before serving a cached response, Packhorse must know that the upstream
accepted the requester's credential for the repository. credmac provides this
check without storing the credential itself.

When the upstream accepts an `info/refs` request, Packhorse records an HMAC of
the repository path and the credential it carried, keyed with a signing key
the deployment holds. On the following `git-upload-pack`, Packhorse looks the
same HMAC up before it touches the cache. A match serves the cache; a miss or
an unavailable store forwards the request to the upstream, which applies its
own checks. The cost of an unknown credential is a cache miss, and losing the store degrades Packhorse to a plain proxy.

A record is trusted for 10 minutes. During that time Packhorse does not check
with the upstream again, so a credential the upstream revokes, or whose user
loses access to the repository, keeps unlocking the cache until its record
expires. A signed packfile URL is not bound to a credential or a client:
credmac decides whether Packhorse returns one, but anyone who holds the URL
can download the pack until the URL expires.

The signing key comes from a configured backend: a file, GCP Secret Manager
or AWS Secrets Manager. Rotation keeps the previous key valid for a grace
period, so records made under it still match.

- [credmac documentation](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/design/auth-cache.md)

## Request path

A request that is not protocol v2, or not a `fetch` command, or
yields no cache key under the rules in [What is cacheable](#what-is-cacheable) is proxied directly to the upstream without consulting the cache or credmac.
In protocol v2 both `ls-refs` and `fetch` arrive as a POST to
`git-upload-pack`. `ls-refs` returns the current refs, which change with
every push, so it is always proxied. `fetch` is the only command Packhorse
caches.

The sequence below shows reference discovery, the credmac check, and the local
cache path for a cacheable request. Object storage behavior is described
separately in [Packfile URIs](#packfile-uris).

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Packhorse
    participant K as credmac store
    participant D as Local cache
    participant O as Upstream

    Note over C,O: Reference discovery
    C->>P: GET info/refs (Authorization)
    P->>O: forward
    O-->>P: 200
    P->>K: record HMAC(repo, credential)
    P-->>C: capabilities
    C->>P: POST git-upload-pack, command=ls-refs
    P->>O: forward, always
    O-->>P: refs
    P-->>C: refs

    Note over C,O: Fetch
    C->>P: POST git-upload-pack, command=fetch
    P->>K: HMAC(repo, credential) recorded?
    alt not recorded, or store unavailable
        P->>O: forward, cache not consulted
        O-->>P: pack
        P-->>C: pack
    else recorded
        alt local entry present
            P->>D: read pack
            D-->>P: pack
            P-->>C: pack, inline
        else miss
            P->>O: fetch (one per key, concurrent requests wait)
            O-->>P: fetch response
            P->>D: store
            D-->>P: stored entry
            P-->>C: pack, inline, to every waiting client
        end
    end
```

### Coalescing and the local cache

Concurrent requests for the same cache key on one Packhorse instance
result in a single upstream fetch. The first request starts the fetch and
stores the response. Other requests for that key wait until the cache entry is
ready. Packhorse then serves the stored response to every waiting client.

The cache is per-instance and has a TinyLFU admission policy. It keeps the index
in memory and evicts under size pressure. The `packhorse.maxIdleAge` chart value
adds a sliding idle TTL. Every read renews the timer. The default is empty,
which disables the TTL and leaves eviction to size pressure. If a single pack
is larger than the whole cache, the request falls through to a direct,
uncached stream from the upstream rather than failing.

### Packfile URIs

When object storage is configured, Packhorse offloads each cached pack in the
background. The offload runs on a detached context with a 30 minute budget and
is deduplicated per key, so a burst starts one upload.

A client that advertised `packfile-uris` gets a signed URL only after that
offload has recorded metadata and the pack object is present. Until then, and
for any client without the capability, Packhorse serves the pack inline from
the local cache. If the local entry has expired, it rebuilds that entry from
the offloaded pack. The signed URL expiry defaults to five minutes and is
configurable per deployment.

Before serving from object storage, Packhorse compares the stored pack's
trailing checksum with its metadata and treats a mismatch as a miss. Two instances
offloading the same key never overwrite each other: writes are create-only,
and the second writer records the stored pack's checksum.

Object storage is shared across pods, so a pod can serve a packfile URI even
when the key is not in its local cache.

A cached pack is in one of four states: not cached, on Packhorse disk only, on
disk and in object storage, or in object storage only. The notes in the
diagram say what a client receives in each state.

```mermaid
stateDiagram-v2
    direction TB

    state "Not cached" as NotCached
    state "Stored on Packhorse disk" as OnDisk
    state "Stored on disk and in object storage" as InBoth
    state "Stored in object storage" as InObjectStorage

    [*] --> NotCached
    NotCached --> OnDisk: upstream fetch stored
    OnDisk --> InBoth: background offload succeeds
    OnDisk --> NotCached: idle TTL or size eviction
    InBoth --> InObjectStorage: idle TTL or size eviction
    InBoth --> OnDisk: bucket object removed
    InObjectStorage --> NotCached: bucket object removed

    InObjectStorage --> InBoth: inline client rebuilds disk entry

    note right of OnDisk
        All clients receive the pack inline
    end note
    note right of InBoth
        URI clients get a signed URL
        Inline clients get local bytes
    end note
    note right of InObjectStorage
        URI clients get a signed URL
        Inline clients rebuild the disk entry
    end note
```

### Dry run

A repository on the dry-run list is forwarded as if Packhorse were absent.
Packhorse still parses each request, computes the key it would have used and
records it in a shadow store that holds keys and sizes, never packs. Each
fetch lands in one of four counters: `non_cacheable`, `would_miss`,
`would_coalesce`, `would_hit`.

Two ratios come out of them, and they answer different questions.

Deflection is the share of all observed fetches that would not have reached
the upstream. It is the number that decides whether to cache a repository:

```plaintext
(would_hit + would_coalesce) / (would_hit + would_miss + would_coalesce + non_cacheable)
```

Would-hit rate is cache effectiveness over the cacheable fetches alone:

```plaintext
would_hit / (would_hit + would_miss + would_coalesce)
```

A repository can score well on the second and poorly on the first when most
of its traffic is full clones, deep fetches or protocol v1, none of which can
be cached. `packhorse_dryrun_would_cache_bytes` sizes the disk it would need.

Use dry run to measure upstream request reduction, cache and coalescing behavior,
errors, latency, and resource use before promoting a repository to cached.

### Per-repository rollout

A repository moves through three states:

- Passthrough: the repository is in the gateway allowlist, but not in the
  Packhorse allowlist. The gateway routes it to Packhorse and it
  forwards the request to the upstream without consulting the cache.

- Dry run: the repository is in the Packhorse allowlist under `dryRun.repositories`. Packhorse parses every fetch, computes the cache key, and increments the shadow counters, but never reads or writes the cache. Use the deflection and would-hit metrics to decide whether to promote.

- Cached: the repository is in the Packhorse allowlist under `allowlist.repositories`. Packhorse fetches from the cache and offloads to object storage.

```mermaid
stateDiagram-v2
    direction TB

    state "Dry run" as DryRun

    [*] --> Passthrough: add to the gateway allowlist
    Passthrough --> DryRun: add to dryRun.repositories
    DryRun --> Cached: move to allowlist.repositories
    Cached --> DryRun: move back to dryRun.repositories
    DryRun --> Passthrough: remove from the Packhorse allowlist
    Passthrough --> [*]: remove from the gateway allowlist
```

## Deployment

The same Helm chart ships to every platform. What differs is a
values overlay and the concrete bindings behind the chart's abstract
dependencies: which gateway routes to it, which cluster runs it, which bucket
it writes to, which upstream it fetches from. Who operates the runners, and where
they sit relative to GitLab, decides what Packhorse can do on each platform.

| Placement | Platforms | Runners | Status | Delivery |
| --- | --- | --- | --- | --- |
| GitLab.com platform routing | GitLab.com | GitLab-operated or customer-operated | Live | [dotCom](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2019) |
| Dedicated in-tenant | Dedicated | GitLab-operated or customer-operated | Planned | [Dedicated](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2082) |
| Customer-operated near the runners | GitLab.com, Dedicated, or Self-Managed | Customer-operated | In progress | [Self-Managed](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2119) |

Every Packhorse instance checks credmac before serving cached data. The check
also applies to anonymous requests.

### GitLab.com

On GitLab.com, GitLab-operated and customer-operated runners reach Packhorse
through separate paths. GitLab-operated runners use the internal CI gateway.
Customer-operated runners connect through the public GitLab.com path and the
main HAProxy.

Each path has its own repository allowlist. Fetches for allowlisted repositories
are routed to Packhorse. Packhorse's allowlist then determines whether a request
can use the cache. Other Git traffic continues to Workhorse and Gitaly.

```mermaid
flowchart LR
    GR[GitLab-operated runners] --> H[Internal CI gateway]
    CR[Customer-operated runners] -->|Public GitLab.com path| M[Main HAProxy]
    H -->|Routed repositories| P[Packhorse replicas]
    M -->|Routed repositories| P
    H -->|Other requests| W[Workhorse and Gitaly]
    M -->|Other requests| W
    P -->|Miss or bypass| W
    P --> D[(Per-pod local cache)]
    P -. If configured .-> B[(Object storage)]
```

### Dedicated

A Dedicated tenant is a single-tenant environment: one K8s cluster, with
every GitLab component a node pool in it, behind one Envoy Gateway. Two kinds
of runner fetch from it. GitLab-operated hosted runners run in a GitLab-managed
account in the same region and reach the tenant over PrivateLink. The
customer's own runners reach it over the internet, over PrivateLink, or through
a Cloudflare WAF if the tenant has one. All of those paths terminate on the
same Gateway listeners, so nothing behind the Gateway can tell them apart.

The sections below describe the planned in-tenant placement and the
customer-operated placement.

#### In-tenant placement

The in-tenant placement is planned as a GitLab-managed option for Dedicated.
GitLab will control whether it is enabled for a tenant, with no customer
action required.

This placement is not available today.

In this placement, Packhorse is a workload in the tenant cluster. The gateway
routes the Git fetch endpoints to it. Packhorse sends misses directly to GitLab.

```mermaid
flowchart LR
    HR[GitLab hosted runners] -->|PrivateLink| GW
    CR[Customer runners] -->|Internet, PrivateLink<br/>or Cloudflare| GW
    subgraph tenant[Tenant cluster]
        GW[Envoy Gateway] -->|Fetch routes| P[Packhorse]
        GW -->|Everything else| W[Workhorse and Gitaly]
        P -->|Miss or bypass| W
        P --- D[(Node-local cache)]
        P -. If configured .-> B[(Tenant bucket)]
    end
```

Dedicated's provisioning automation will deploy Packhorse from two settings in
the tenant configuration. One will install the Helm release. The other will
attach the Git fetch route to the tenant Gateway. GitLab will be able to
install the release without attaching a route. In that state, no requests will
reach Packhorse. Detaching the route will be the kill switch. These settings
are not enabled yet. The delivery plan is in
[`docs/design/dedicated-deployment.md`](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/design/dedicated-deployment.md)
and tracked in
[gl-infra&2082](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2082).

#### Customer-operated placement with Dedicated

In this placement, the customer runs Packhorse in the same network as their
runners and uses the tenant hostname as the upstream. A miss reaches Dedicated
through the same PrivateLink or internet path as a direct fetch.

```mermaid
flowchart LR
    subgraph ra[Runner network]
        R[Runners] --> P[Packhorse]
        P --- D[(Local cache)]
        P -. If configured .-> B[(Runner-side bucket)]
    end
    P -->|Miss or bypass| GW
    subgraph tenant[Tenant cluster]
        GW[Envoy Gateway] --> W[Workhorse and Gitaly]
    end
```

Because a hit never leaves the runner network, this placement reduces
PrivateLink traffic and upstream work. Only the runners behind that instance
benefit, so each customer-operated runner fleet needs its own Packhorse
deployment, cache, and bucket.

| | In-tenant | Customer-operated |
| --- | --- | --- |
| Who decides | GitLab | The customer |
| Who benefits | Every runner reaching the Gateway | The runners behind that instance |
| Tenant changes | Workload, route, provisioning intent | None |
| Miss path | In-cluster to Workhorse | Through the Gateway, as a client |
| Cache and bucket | Tenant's | Runner side |
| Status | Planned and not available today | In progress |

### Customer-operated placement

In the customer-operated placement, the customer runs Packhorse near
their runners and configures GitLab.com, Dedicated, or Self-Managed as the
upstream. Delivery is tracked in
[gl-infra&2119](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/2119).

```mermaid
flowchart LR
    subgraph cust[Customer network]
        RN[Runners] --> PH[Packhorse<br/>customer-operated deployment]
        PH --- OS[(Customer bucket,<br/>optional)]
        KEY[Customer-held<br/>credmac key] --- PH
    end
    PH -- miss, client's own credential --> GL[GitLab upstream<br/>Self-Managed, Dedicated or .com]
    OS -. signed URL .-> RN
```

The install guide lives with the chart, in the Packhorse repository.
[Installing the customer-operated placement](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/edge-install.md)
covers the prerequisites,
[cache size](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/edge-install.md#cache-size),
the values file, the install itself, and a clone that verifies it. Installs
that pull from a registry mirror follow
[`docs/restricted-network-install.md`](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/restricted-network-install.md).

## Further reading

- [`docs/design/architecture.md`](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/design/architecture.md):
  request flow, the packfile-URI mechanism and the cached-pack lifecycle, with
  diagrams drawn from the code.
- [`docs/design/auth-cache.md`](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/design/auth-cache.md):
  the credmac specification, key provisioning, rotation and threat model.
- [`docs/design/dedicated-deployment.md`](https://gitlab.com/gitlab-org/packhorse/-/blob/main/docs/design/dedicated-deployment.md):
  the Dedicated design in full.
- [Packhorse README](https://gitlab.com/gitlab-org/packhorse/-/blob/main/README.md):
  install options and the public metrics reference.

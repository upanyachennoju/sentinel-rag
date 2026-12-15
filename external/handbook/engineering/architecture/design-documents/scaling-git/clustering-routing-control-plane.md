---
title: "Alternative proposal: Control-Plane Clustering and Routing"
description: "Alternative proposal for clustering and routing in Gitaly using a control plane"
status: proposed
creation-date: "2026-11-13"
authors: [ "@oli.campeau" ]
owning-stage: "~group::gitaly"
participating-stages: [ "~group::git" ]
toc_hide: false
---

This document is an alternative to the gossip-based
[Clustering and Routing](./clustering_routing.md) proposal. It describes how
requests reach Gitaly nodes running in "mvcc-elastic" mode, where repositories
live in object storage and each node keeps a local cache of them.

## Summary

A control plane tracks which nodes are in the cluster and routes each request to
a node. For each repository, it picks the top `k` nodes with
[weighted rendezvous hashing](#choice-weighted-rendezvous-hashing). Placement is
computed from the repository ID and the list of nodes, so no placement table is
stored. Reads go to any of the `k` nodes. Optionally, writes go to the first `w`
nodes, where `w <= k`, to minimize generation conflicts.

**The proposal lets us start with the simplest approach that works, provides
value, and takes us to GA**: stateless placement and a small API between nodes
and the control plane to allow a node to join the cluster.

It is also designed to be extended as needs evolve. The following features can
all be built on the same core architecture without redesigning it:

- Forks, object pools, and deduplication networks.
- Cache pre-warming.
- Policy-based routing.
- Failure-domain hierarchies.

The [road to GA](#road-to-ga-scoping-the-work) is scoped so that V0 is simple to
get to, and each extension after it delivers value on its own instead of waiting
for the full feature set.

### Why not a gossip network?

A gossip protocol would let nodes discover each other without a control plane.
However, a control plane fits our needs better:

- **Clients still need routing logic.** A request can land on any node, but we
  don't want nodes to proxy requests to each other. Proxying adds a network hop
  and sends every Git transfer through two nodes. Instead, the client should be
  redirected to the right node. gRPC doesn't support redirects natively, so
  clients would need custom logic to interpret and follow a redirect or to
  compute placement themselves.
- **Some features belong on a control plane.** Features we might add later, such
  as policy-based routing, need a central place to store and evaluate policies.
  Building them at the node level means every node has to replicate and agree on
  that state.
- **Easier to debug and monitor.** The control plane makes every routing
  decision, so its logs, metrics, and cluster snapshot explain why a request went
  to a given node. With gossip, that state is spread across all nodes, and
  debugging means reconstructing what each node believed at the time.
- **Smaller trust surface.** Nodes authenticate only with the control plane, and
  joins are validated in one place.

Since some routing logic has to live outside the nodes either way, starting with
a control plane is the simpler approach. It keeps clients decoupled from the
server and gives future features a single and natural place to live.

### How is this different from Praefect?

Like Praefect, the control plane sits between clients and Gitaly nodes and routes
requests. Unlike Praefect, it doesn't replicate data or keep replicas in sync.
Gitaly nodes are caches, not sources of truth: object storage holds the data, and
any node can rebuild its cache from it.

With Praefect, each Gitaly node's local disk is a source of truth, so Praefect
has to keep the copies consistent:

- It replicates writes to secondary nodes, using reference transactions and
  replication jobs.
- It tracks the generation of every replica in PostgreSQL, to know which replicas
  are outdated.
- It elects a primary per repository, and fails over when the primary becomes
  unavailable.

With the proposed control plane, object storage is the only source of truth, and
nodes hold caches of it:

- A write is committed to object storage, and concurrent writes are resolved by
  the conditional write of the next generation: one writer wins, and the others
  merge their changes and retry. No other node needs to receive the write.
- A replica that is behind is only cold, not inconsistent. It catches up by
  fetching the latest generation from object storage.
- Losing a node loses a cache, not data. Its repositories move to other nodes,
  which fetch them from object storage.
- There is no concept of primary or secondary. The nodes in `R(repo)` are
  interchangeable copies of the same cache. Writers are only the first `w` nodes
  in the ranking: if one leaves, the next node in the ranking takes its place,
  without a failover.

As a result, the control plane has no replication queue, no per-replica state to
store, and no primary election. This is what keeps it simple and lets
[V0](#road-to-ga-scoping-the-work) run without a database.

## Design Goals

- **Minimal time to delivery:** the design minimizes the time to general
  availability without constraining the set of use cases it can support later.
- **Simple:** the first version has the fewest moving parts needed to reach GA.
- **Extensible:** new features can be added without changing the core
  architecture.
- **Observable:** it is easy to debug and monitor.

## Components

### Control plane

The control plane is a component outside Gitaly. Its first responsibility is
routing requests to nodes, and it is the place where cluster-wide features are
added over time.

- **Routing:** the initial version is stateless. Placement is computed
  deterministically from a hash function and node labels, as described in
  [Routing algorithm](#routing-algorithm). Later features may introduce state.
  For example, [policy-driven routing](#policy-driven-routing) requires storing a
  policy per repository.
- **Extensibility:** features that need a cluster-wide view, such as
  [cache pre-warming](#cache-pre-warming) and policy-driven routing, can be added
  to the control plane without changing how nodes join the cluster or how
  placement is computed.
- **Scalability:** the control plane scales to `n` instances so it isn't a single
  point of failure. Every instance is reachable through one DNS record.
- **Deployment:** the control plane is easy to embed in a Go application, so it
  can run standalone or as part of an existing component such as
  [Gitway](https://gitlab.com/gitlab-org/gitway).

### Gitaly node (data plane)

A Gitaly node is a Gitaly server running in "mvcc-elastic" mode.

Each node has an `identity` that describes it:

- `name`: a name that is unique across the cluster.
- `weight`: derived from instance size, such as CPUs and memory.
- `labels`: optional labels used by [policy-driven routing](#policy-driven-routing),
  such as the node's region (continent, country, state, or city) or disk class.

### How they fit together

```mermaid
flowchart TB
    Client[Client]

    subgraph CP[Control plane]
        CP1[Instance 1]
        CP2[Instance 2]
    end

    subgraph Nodes[Gitaly nodes]
        N1[Node A<br/>local cache]
        N2[Node B<br/>local cache]
    end

    OS[(Object storage)]

    Client -->|gRPC request| CP
    CP -->|requests| Nodes
    CP -.->|Register| Nodes
    Nodes <-->|repository data| OS
```

- Clients send requests to any control plane instance through the DNS record.
- The control plane routes each request to a node selected by the
  [routing algorithm](#routing-algorithm).
- The control plane registers nodes by calling them to get their identity. See
  [Control plane state](#control-plane-state).
- Nodes read and write repository data in object storage, and keep a local cache.

### Authentication

Traffic between the control plane and Gitaly nodes can use mutual TLS (mTLS).
Each side presents a certificate, so the control plane and the nodes
authenticate each other and all traffic between them is encrypted in transit.
Gitaly is adding mTLS support now, for example
[verifying client certificates on Gitaly and Praefect listeners](https://gitlab.com/gitlab-org/gitaly/-/merge_requests/9554).

## Control plane state

The control plane runs as several instances for resiliency. Every control plane
instance must route requests with the same list of nodes, so instances need a
common view of cluster membership. This section describes how state is shared
and managed across control plane instances.

### State in V0

See [Road to GA](#road-to-ga-scoping-the-work) for how the work could be scoped.
In V0, the only shared state is **cluster membership: the list of nodes and their
`identity`**. Routing is stateless, because placement is computed from the
membership with [weighted rendezvous hashing](#choice-weighted-rendezvous-hashing).
No per-repository state needs to be stored.

### Options for joining the cluster and membership state

The following options provide the list of nodes to control plane instances. They
are ordered from the simplest and fastest to GA to the most involved but most
robust.

#### Option 1: Static configuration

The list of nodes and their `identity` is set in the configuration of the control
plane.

- No state is shared between instances.
- Each node's `identity` can either be:
  - Fetched from the node with the `Register()` RPC.
  - Included in the static configuration along with each Gitaly node's hostname.
- Adding or removing a node requires changing the configuration and restarting
  every control plane instance. During the rollout, instances can briefly use
  different lists of nodes.

Gitaly nodes can expose an API that the control plane calls to get their
`identity`:

```protobuf
// NodeService is implemented by Gitaly nodes and called by the control plane.
service NodeService {
  // Register returns the node's identity, so the control plane can add it to the cluster.
  rpc Register(RegisterRequest) returns (RegisterResponse);
}

// NodeIdentity describes a node for placement and policy-based routing.
message NodeIdentity {
  string name = 1;
  string address = 2;
  uint32 weight = 3;
  map<string, string> labels = 4;
}

message RegisterRequest {}

message RegisterResponse {
  NodeIdentity identity = 1;
}
```

#### Option 2: Kubernetes EndpointSlices

When running in Kubernetes, the control plane watches the `EndpointSlices` of the
Gitaly service to get the list of nodes.

- Supports auto-scaling: Kubernetes adds and removes nodes. No restart is needed
  when the list of nodes changes.
- EndpointSlices don't carry custom attributes, so a node's `identity` (weight
  and labels) must come from elsewhere, such as:
  - Pod annotations.
  - Fetching it from the node with the `Register()` RPC.
- Only works on Kubernetes deployments.

#### Option 3: KV store

With a KV store, we could reverse the flow: nodes call `Join` on the control plane
API, and the control plane durably stores membership, for example in etcd.

- Supports auto-scaling: a new node calls `Join` and the state is updated.
- The store is the single source of truth. Every instance watches it and
  converges on the same list of nodes.
- A node can change its `identity` (such as its weight) dynamically, and call
  `Join` again to update it on the control plane.
- Adds a stateful system to deploy and operate.

### Failure detection

For V0, failure detection can be implemented with a **circuit breaker**. That is
a fast and simple way to reach GA. With a circuit breaker, the control plane
stops sending requests to a node when requests to it fail. Alerts can trigger
when a node is detected to be down.

The biggest advantage of this failure detection mode is that each control plane
instance detects failed nodes on its own, from the requests it sends, so no state
has to be shared between instances. This is especially important with a
[static configuration](#option-1-static-configuration) for V0. The trade-off is
that instances can briefly disagree on a node's health. See
[Consistency](#consistency).

A circuit opens only after failures persist for a configurable interval, so
short network glitches don't change routing. While a circuit is open, the
instance skips the node in `R(repo)`: reads go to the other replicas, and
writes go to the next-ranked node, which is usually already a replica when
`k > 1`. The circuit doesn't change placement. See [Consistency](#consistency).

Circuit breakers don't remove nodes from the membership. With a
[static configuration](#option-1-static-configuration), a node that stays down
remains in the membership until an operator removes it. Until then, each of its
repositories is served by `k - 1` replicas.

Nodes don't need to send heartbeats after being registered, which reduces
network traffic between nodes and the control plane.

### Consistency

Instances can briefly disagree on which nodes serve a repository, for two
reasons:

- **Membership changes:** during the rollout of a configuration change, or
  before every instance has observed a change in EndpointSlices or in the KV
  store. Nodes are added or removed during scaling, maintenance, or after a
  failure, so these windows are short and infrequent.
- **Failure detection:** each instance opens and closes its circuit breakers on
  its own, from the requests it sends. While a node fails or flaps, some
  instances skip it and others still route to it, even with identical
  membership. Failures and flapping are more frequent than membership changes.

Circuit breakers don't change placement. An open circuit only makes an instance
skip the node and use the next-ranked node in `R(repo)`. The node stays in the
membership, and only the membership source removes it. Because excluding a node
doesn't change the ranking of the other nodes, every instance that skips a node
picks the same replacement. For a single failing node, instances therefore hold
at most two views of each repository, and with `w = 1` at most two nodes accept
writes at the same time: the original writer and the next-ranked node.

The impact of either kind of disagreement is limited to performance:

- More cold reads, on the replacement node.
- More concurrent writers on a repository, which cause more generation
  conflicts and three-way merges. Writes stay correct.

To limit and detect divergence, circuits open only after failures persist for
the interval described in [Failure detection](#failure-detection). Each
instance also exports its circuit state per node as a metric. If divergence
turns out to be costly, node health can later be shared
through the same store as membership, such as the [KV store](#option-3-kv-store).

## Routing algorithm

For each repository, the control plane must decide which `k` nodes hold it. The
algorithm must be:

- **Deterministic:** any control plane instance or node with the same cluster
  snapshot computes the same nodes, so no per-repository placement table has to
  be stored.
- **Stable:** when a node joins, leaves, or changes weight, only the repositories
  needed to restore balance move. Every move costs a cold cache on the new node.
- **Weighted:** each node holds a share of repositories that follows its weight.

### Choice: weighted rendezvous hashing

We use weighted [rendezvous hashing](https://en.wikipedia.org/wiki/Rendezvous_hashing),
also called highest random weight (HRW) hashing, with logarithmic weighting.

For each repository, every node computes a score from the repository key `K`, its
own `name`, and its own `weight`. The `k` nodes with the highest scores hold the
repository:

```plaintext
score(K, node) = ln(hash(K, node.name) / HASH_MAX) / node.weight
```

How weighted rendezvous hashing meets each requirement:

| Requirement | Why weighted rendezvous hashing satisfies it |
|-------------|----------------------------------------------|
| Deterministic | The score depends only on the repository and the node. No state is needed. |
| Stable | A node's score does not depend on other nodes. A new node takes only the repositories where it now ranks in the top `k`. A departing node gives up only its own repositories, each to the next-ranked node. The amount moved equals the change in the node's share of total weight, which is the minimum possible. |
| Weighted | Logarithmic weighting makes first-ranked placements exactly proportional to weight. With `k > 1`, heavier nodes get slightly less than their share, and no node holds more than `1/k` of all replicas. |

Raising `k` also moves nothing: the top `k+1` always contains the top `k`, so new
replicas are added and existing ones stay in place.

Common alternatives fall short of these requirements:

- **Consistent hashing ring with virtual nodes:** weights are approximate and the
  distribution is uneven unless many virtual nodes are used.
- **Rendezvous hashing with multiplicative weights**
  (`score = hash(K, node.name) * node.weight`): simple, but a node's share is not
  proportional to its weight, so the distribution drifts from the configured
  weights as they diverge.

Nodes are hashed by their stable `name`, never by their network address.
Otherwise, a node that restarts with a new IP address would lose all its
repositories.

### Replicas and writers

Two parameters control placement, with `w <= k`:

- `k`, the replication factor: the top `k` nodes can hold the repository and
  serve reads.
- `w`, the number of writers (optional): write requests go to the top `w` nodes
  only. Restricting writes to fewer nodes minimizes generation conflicts.

The top `w` is a prefix of the top `k`, so every writer is also a replica, and
changing `w` moves no data. If a writer leaves, the next-ranked node becomes a
writer. Concurrent writes on different writers are resolved by the conditional
generation write.
`w = 1` makes such conflicts rare, but doesn't remove them: concurrent write
RPCs on the same node, and instances that briefly disagree on the writer, still
race on the next generation.

## Road to GA: scoping the work

V0 is the minimal scope needed to reach GA. After V0, the control plane can be
extended with features built on the same core architecture.

### V0: Minimal control plane

- A control plane that routes requests with
  [weighted rendezvous hashing](#choice-weighted-rendezvous-hashing). Explore the
  possibility of building it into [Gitway](https://gitlab.com/gitlab-org/gitway).
- Cluster membership from one of the
  [options for joining the cluster](#options-for-joining-the-cluster-and-membership-state).
  No database.
- The [node API](#option-1-static-configuration), depending on the cluster
  membership implementation.
- No support for forks. A fork is treated as a regular repository: it is placed
  independently of the repository it was forked from, and objects aren't
  deduplicated between them.

```mermaid
sequenceDiagram
    participant C as Client
    participant CP as Control plane
    participant A as Node A
    participant OS as Object storage

    C->>CP: Request for repo
    CP->>CP: R(repo) = rendezvous(repo, nodes)
    CP->>A: Forward to top node in R(repo)
    opt Node A is cold
        A->>OS: Fetch latest manifest generation
        OS-->>A: Repository data
    end
    A-->>CP: Response
    CP-->>C: Response
```

Scenarios:

- **Read or write a repository:** the control plane computes `R(repo)` and
  forwards the request to a node in it. Writes go to the top `w` nodes. If the
  node is cold, it fetches the data from object storage before it serves the
  request.
- **A node joins:** the node is added to the list of nodes of every control plane
  instance. Only the repositories where the new node now ranks in the top `k`
  move to it. Their first request on the new node is cold.
- **A node fails:** the control plane's circuit breaker stops routing to it, and
  alerts can trigger when the node is detected to be down. Requests for its
  repositories go to the other nodes in `R(repo)`. Its repositories are
  re-placed only once the node is removed from the membership, for example by
  an operator with a static configuration.
- **A user forks a repository:** the fork is placed like any other repository,
  usually on different nodes than its parent. Objects shared with the parent are
  stored twice.

## Possible extensions

The following extensions show what could come after V0. They are examples, not a
roadmap: they are mostly independent of each other, and can be built in any
order, based on need.

### Cache pre-warming

- The control plane pre-warms caches after writes and when membership changes.
- Nodes report their generation in response trailers, and implement `WarmCache`.

```mermaid
sequenceDiagram
    participant C as Client
    participant CP as Control plane
    participant A as Node A (writer)
    participant B as Node B (replica)
    participant OS as Object storage

    C->>CP: Write to repo
    CP->>A: Forward write
    A->>OS: Commit new manifest generation
    A-->>CP: Response (trailer: generation)
    CP-->>C: Response
    CP-)B: WarmCache(repo)
    B->>OS: Fetch new generation
    B-->>CP: WarmCacheResponse{generation}
    C->>CP: Read repo
    CP->>B: Forward to a warm node
```

Scenarios:

- **Read after write:** after a push, the control plane warms the other replicas.
  A read that follows is served by a warm node instead of a cold one.
- **Read targets a cold node:** the control plane sends the read to a warm node in
  `R(repo)` and warms the cold node in the background.
- **A node joins:** the control plane warms the new owners of recently used
  repositories at a limited rate, before requests reach them.
- **A node is drained:** the node keeps serving its repositories until their new
  owners are warm, then it is removed.

A node is *warm* for a repository when its local cache holds the repository's
latest manifest generation. A cold node must fetch the missing data from object
storage before serving, which can take minutes for a large repository.
Pre-warming makes the nodes in `R(repo)` warm before requests reach them.

The control plane drives pre-warming. It already sees every request and computes
`R(repo)` with the routing algorithm. When a write request succeeds on a writer,
the control plane calls `WarmCache` on all other nodes in `R(repo)`, so that
readers are warm before the next read arrives. The call is sent after the write
succeeds, not when it arrives, so that nodes warm to the generation the write
created.

#### Warm set

Each control plane instance keeps a bounded, in-memory LRU cache of
`repo -> warm nodes`:

- When a write succeeds on node `H`, the set is reset to `{H}`.
- When `WarmCache` returns on node `N`, `N` is added to the set. Responses to
  calls sent before the latest write are ignored.

Reads go to the first node of `R(repo)` that is in the warm set. When the cache
has no entry, the control plane falls back to the order of `R(repo)`. The warm set
is a hint, and control plane instances do not share it.

#### Generation reporting

After each successful request, the node returns the latest generation ID in its
trailers. The control plane uses it to detect nodes that are falling behind on
cache warming.

#### Triggers

| Event | Control plane action |
|-------|---------------|
| A write succeeds on node `H` | Call `WarmCache(repo)` on all other nodes in `R(repo)`, asynchronously. |
| A read targets a cold node | Route the read to the first warm node in `R(repo)`, and call `WarmCache` on the cold node in the background. |
| A node joins or its weight changes | Recompute `R(repo)` for the repositories in the warm set cache, and warm their new owners at a limited rate. Other repositories warm on their first read. |
| A node is drained | Exclude the node from `R(repo)` but keep routing to it while the new owners are cold. Warm the new owners of its cached repositories, then remove the node once they are warm or a timeout expires. |

#### APIs

```protobuf
// NodeService is implemented by Gitaly nodes and called by the control plane.
service NodeService {
  rpc WarmCache(WarmCacheRequest) returns (WarmCacheResponse);
}

message WarmCacheRequest {
  Repository repository = 1;
}

message WarmCacheResponse {
  uint64 generation = 1;
}
```

`WarmCache(repo)` warms the node to the latest generation in object storage:

- **Idempotent:** if the node already holds the latest generation, the call
  returns immediately.
- **Coalesced:** concurrent calls for the same repository share one in-flight
  fetch.
- **Bounded:** each node has a warm budget (concurrent fetches and bandwidth).
  Over budget, the node rejects the `WarmCache(repo)` call with
  `RESOURCE_EXHAUSTED` and the control plane does not retry, so the repository
  warms on its next read instead.
- **Source:** data comes from object storage only, never from another node.
- **Result:** the response contains the generation reached.

For repositories with frequent writes, the control plane debounces the fan-out:
at most one `WarmCache` per repository per interval (for example, 5 seconds).
Because `WarmCache` always warms to the latest generation, one call covers every
write in the interval. A node that is a few generations behind fetches only the
delta.

### Forks and object deduplication

- All repositories in a fork network are routed to the same nodes, so they can
  share objects.
- With rendezvous hashing, this means using the fork network as the placement key
  `K` instead of the repository, or another key that depends on the object pool
  implementation we choose.

```mermaid
flowchart LR
    subgraph FN[Fork network]
        P[Parent repo]
        F1[Fork 1]
        F2[Fork 2]
    end

    K["K = fork network"]
    S[Weighted rendezvous hashing]

    subgraph R["R(K)"]
        A[Node A<br/>shared objects]
        B[Node B<br/>shared objects]
    end

    P --> K
    F1 --> K
    F2 --> K
    K --> S --> R
```

Scenarios:

- **A user forks a repository:** the fork is placed on the same nodes as its
  parent, and shares the parent's objects instead of copying them.
- **A merge request from a fork:** the source and target repositories are on the
  same node, so operations across them don't need data from another node.
- **Existing forks:** changing the placement key moves forks that V0 placed
  independently. Each moved fork starts cold on its new node. Optimizations could
  be worked out to minimize the impact.

### Policy-driven routing

- Placement can be restricted by node labels.
- Per-repository policies are stored in a database.

```mermaid
flowchart LR
    Repo[Repository] --> Policy["Policy<br/>(for example, disk=ssd)"]
    DB[(Policy database)] --> Policy
    Nodes[All nodes] --> Filter[Filter nodes by labels]
    Policy --> Filter
    Filter --> S[Rendezvous hashing on eligible nodes]
    S --> R["R(repo)"]
```

Scenarios:

- **Data residency:** a repository whose policy requires a given region label is
  placed only on nodes with that label.
- **Hardware classes:** large repositories are placed on nodes with a fast disk
  class, such as `disk=ssd`.
- **Failure domains:** replicas are spread across zones, so losing a zone doesn't
  lose every replica of a repository.
- **Not enough eligible nodes:** when fewer than `k` nodes match the policy, the
  remaining replicas are placed on the best-ranked ineligible nodes.

Node labels can describe, for example, zone or disk class. Label-based filtering
can be evaluated in two ways. Both use the score function from
[Choice: weighted rendezvous hashing](#choice-weighted-rendezvous-hashing).

#### Option A: Flat HRW

Restrict the snapshot to eligible nodes (for example, `disk=ssd`), rank them by
score, and take the top `k`. Replicas are spread across failure domains with a
zone cap of `ceil(k / zones)`: when walking the ranking, a node is skipped if its
zone already holds the cap.

- Filtering and capping never change a node's score, so data movement stays
  minimal.
- When fewer than `k` nodes are eligible, the remaining slots are filled from the
  ranking of ineligible nodes, which keeps the fallback stable.
- Only one level of failure domain is supported. When zone capacities differ, the
  cap prevents placement from following weight.

#### Option B: CRUSH bucket hierarchy

Nodes are organized in a tree of buckets (for example, root, zone, node), where
each bucket is weighted by the sum of its children. A rule walks the tree and
applies weighted rendezvous hashing at each level, which
[CRUSH](https://people.scs.carleton.ca/~soma/distos/2021f/papers/weil2006-crush.pdf)
calls `straw2`. For example, a rule chooses `k` zones and then one node per zone.
Labels are expressed as shadow trees that contain only the matching nodes, as
with Ceph device classes in [CRUSH maps](https://docs.ceph.com/en/latest/rados/operations/crush-map/).

- Supports nested failure domains (region, zone, rack), and selects zones in
  proportion to capacity.
- Adding a node changes the weight of its bucket, so some keys move between zones
  in addition to the minimum.
- More complex to implement and reason about. Selection should rank once per
  level instead of drawing per replica with retries, as CRUSH does, because
  retries skew the weight distribution.

With either option, a repository attribute that selects a rule (for example, a
size class) should change with hysteresis, because a change of rule relocates the
repository.

### Bin packing

- The control plane adds read replicas to busy repositories on nodes with spare
  budget.
- Nodes compute a cost per repository and report their load in response trailers.
- Requires [cache pre-warming](#cache-pre-warming), because extra replicas are
  warmed with `WarmCache` before they serve reads.

```mermaid
flowchart LR
    Repo["Busy repo X"] --> Rank["Rendezvous ranking of repo X"]
    Rank --> Base["Top k<br/>base replicas"]
    Rank --> Walk["After top k:<br/>first node with spare budget"]
    Load["Node load<br/>from previous response"] --> Walk
    Walk --> Extra["Extra read replica<br/>(warmed with WarmCache)"]
    Base --> Reads["Reads spread across<br/>warm replicas"]
    Extra --> Reads
```

Scenarios:

- **A repository gets busy:** a popular project's release causes a spike of
  clones. Its node becomes hot, and the control plane adds an extra replica on
  the next node in the ranking with spare budget. Clones are spread across both
  nodes.
- **The load goes away:** once the repository's cost stays below the low
  watermark, the control plane removes the extra replica, and the node's budget is
  freed for other repositories.
- **The control plane restarts:** the extra replica counts are lost, and routing
  falls back to the top `k`. Hot nodes report again, and the control plane picks
  the same nodes from the ranking, which still hold a warm copy.
- **The cluster is saturated:** no node in the ranking has enough spare budget.
  The control plane emits a metric that triggers an alert or a scale-out.

Weighted rendezvous hashing balances the number of repositories per node, in
proportion to weight. It doesn't balance load: a few busy repositories can
overload their nodes while other nodes are idle. Bin packing adds read replicas
to busy repositories on nodes with spare capacity, without changing base
placement.

## Open questions

- Where does the control plane run: as a new standalone component, or as part of
  [Gitway](https://gitlab.com/gitlab-org/gitway)? Gitway is planned to have a
  database, which could store per-repository policies when
  [policy-driven routing](#policy-driven-routing) is added.

## References and further reading

1. [Rendezvous hashing](https://en.wikipedia.org/wiki/Rendezvous_hashing)
1. [CRUSH: Controlled, scalable, decentralized placement of replicated data](https://people.scs.carleton.ca/~soma/distos/2021f/papers/weil2006-crush.pdf)
1. [CRUSH maps](https://docs.ceph.com/en/latest/rados/operations/crush-map/)

---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 003: Release topology'
description: "Which HAProxy releases exist on Kubernetes, how they are sized, and which cluster and node pools they run on."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management: the split and the HPA settings
- Fleet Management: the node pools on the consolidation clusters and the cluster features the releases need
- Delivery, release managers in particular: the canary backends, weights, and `/chatops gitlab run canary` behave the same on pods
- Environments (kas): the separate kas release and the 30 minute grace period

## Context

Each `haproxy-main` VM runs one HAProxy process that serves every
frontend: 80 and 443 for the web, api, and git-https backends, 22 for
ssh, 8150 for kas, and 11443 for clients inside the network. The
frontends differ in three ways:

- Clients: Cloudflare, runner managers, Gitaly, and the job router.
- Load: TLS termination is CPU-bound, ssh passthrough and kas tunnels
  are connection-bound.
- Tolerance for reloads: kas tunnels run up to two hours, and a reload
  older than `hard-stop-after 30m` cuts them.

Two frontends already have a path of their own:

- The internal gateway on 11443 has its own internal load balancer and
  serves Gitaly's API callbacks to Rails. It shares the process with
  public 443.
- ci-gateway on 8989 has its own VMs in the ci-gateway network. In the
  cookbook, `haproxy-ci` is the `main` flavor with `ci-gateway.enabled`
  and origin-pull verification off.

## Decision

One release per protocol group and address. Each release has its own
`LoadBalancer` Service, one Deployment per zone
([ADR 004](004_zone_locality.md)), and a 30 minute termination grace
period. Eight releases per environment.

| Release | Ports | PROXY protocol | Load |
|---|---|---|---|
| `main-http` | 80, 443 | no | TLS, CPU-bound |
| `main-ssh` | 22 (altssh is forwarded to 22) | Spectrum | TCP passthrough, connection-bound |
| `main-kas` | 8150 | Spectrum | long-lived tunnels, connection-bound |
| `main-internal-http` | 80, 443, 11443, internal LB | no | TLS, CPU-bound |
| `main-internal-kas` | 8150, internal LB | no | long-lived tunnels, connection-bound |
| `registry` | 80, 443 | no | TLS, CPU-bound |
| `pages` | 80, 443 | no | TCP passthrough on 443, connection-bound |
| `ci` | 8989, internal LB in the ci-gateway network | no | TLS, CPU-bound |

### Scaling

Each zone Deployment has an HPA on CPU. Memory is not a signal: the
config has `no-memory-trimming` so that `malloc_trim` does not stall
the process at tens of thousands of connections, and RSS therefore
plateaus at the peak instead of following the connection count. If
CPU turns out not to follow load for the connection-bound releases,
the next step is the sessions metric through KEDA (see Alternatives).
Scale-down is slow: a 15 minute stabilization window, then at most 10
percent of the pods every 5 minutes.

The pods are `nbthread 4` with a 3.3 CPU request, which fits two
pods per 8 CPU node next to the daemonsets.

The minimum of a release is sized for its load, and the HPA only adds
above it. A passthrough load balancer gives a new pod only new
connections, and Cloudflare's connections are long-lived, so scaling
out does not relieve pods that are already hot. The CPU target is 40
percent.

The external load balancers weight each node by its number of pods.
Without it every node receives the same share of new connections,
whether it runs one pod or two. Internal load balancers have no such
option.

| Release | Pods per zone in `gprd` | What sizes it |
|---|---|---|
| `main-http` | 25 to 40 | CPU |
| `main-ssh` | at least 4 | source ports towards gitlab-shell |
| `main-kas` | 3 to 10 | the loss of a pod, CPU is not the limit |
| `main-internal-http` | 2 to 6 | CPU |
| `main-internal-kas` | 1 | not sized by load |
| `registry` | 12 to 20, one per node | CPU |
| `pages` | 4 to 8, one per node | connection bursts |
| `ci` | 12 to 20 | bursts of transfers: a pod added during a burst does not take over transfers in progress |

### Cluster

The pods run on the new regional clusters from the cluster
consolidation
([production-engineering#29065](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29065)):
`gitlab-36dv2` in `gstg`, `gitlab-3okls` in `gprd`. The existing
regional clusters are on the legacy dataplane, and GKE cannot switch
a cluster to Dataplane V2 in place, which is why the consolidation
created new ones.

GKE cluster requirements:

- **Standard mode**: dedicated node pools, pod sysctls, the node-local
  Consul client
- **Dataplane V2**, **GKE 1.36 or later**, and **L4 ILB subsetting**:
  multi-network `LoadBalancer` Services
  ([ADR 007](007_ci_network_placement.md))
- **`externalIPs` allowed on Services** during the pages and registry
  address handover ([ADR 001](001_traffic_cutover.md)). It is off
  again on both clusters

### Node pools

- One dedicated node pool per zone, tainted and labelled like the
  other dedicated pools, with a minimum of one node so a node exists in
  every zone before the pods need one. The cluster autoscaler can
  only add a node in the zone of a pinned Deployment's pending pod
  when the pool is zonal. The `ci` release has its own pools
  ([ADR 007](007_ci_network_placement.md)).
- The machine type is `c4-standard-8` in `gprd` and `gstg`, with no
  fallback type.
- A pool's maximum has to cover the HPA max of every release in the
  zone, and the pods of a rollout on top: a list update restarts every
  Deployment at once, and a draining pod holds its CPU request for up
  to 30 minutes. The `gprd` maximum is 75 nodes per zone.
- The pods select their pools by the node label `pool-generation`. A
  change to the machine type, the sysctl allowlist, or the kernel
  settings is a new set of pools with the next number.
- The pools have `nf_conntrack_max` at 1048576. A node tracks every
  connection of its pods.
- The pools use the cluster's pod range. A dedicated secondary range
  for the HAProxy pools would let backend allowlists name a range that
  contains only HAProxy pods instead of the cluster's pod /16, and it
  is immutable on a pool. Not done. Backend allowlists name the
  cluster's range, and a cluster move repeats that work
  ([ADR 001](001_traffic_cutover.md)). The `ci` pods have a second
  address in the pod range of the `ci-gateway` subnet
  ([ADR 007](007_ci_network_placement.md)).
- The pods have a CPU request and no CPU limit. The HAProxy threads
  can use idle cores on the node.
- The PodDisruptionBudget is `maxUnavailable: 1`, which on a zone with
  one pod lets a node drain evict it. `minAvailable: 1` is open.

## Consequences

- Each release is isolated from the others, where the VMs served
  every frontend from one process. A config change, a rollout, a
  traffic spike, or a scale-down in one release does not touch the
  others. kas pods roll only for their own changes, and the 30 minute
  cutoff for tunnels on a draining process is unchanged. ssh has its
  own replica minimum.
- `main-internal-http` is the `main` config without origin-pull
  verification behind an internal load balancer. Only 11443 has
  traffic. `main-http` serves Cloudflare traffic only, without the
  11443 bind.
- `main-internal-kas` is kas on an internal address without PROXY
  protocol, for the job router's Relay path over Private Service
  Connect. The PSC service attachment targets the release's
  forwarding rule in both environments
  ([ADR 001](001_traffic_cutover.md)). It is a Terraform reference to
  a GKE object that lasts, and the Service is not recreated lightly.
- `ci` is the `https_git_ci_gateway` frontend alone, with the api,
  git-https, canary, and packhorse backends and the ci-gateway
  certificate. The VM fleet's load balancers only ever forwarded 8989
  to those hosts. The rest of the `main` config they render receives
  no traffic and is left out. `ci` is its own release because
  it is in the ci-gateway network
  ([ADR 007](007_ci_network_placement.md)).
- The per-port cutover ([ADR 001](001_traffic_cutover.md)) maps onto
  the releases: each protocol group has its own address, and the
  Spectrum origin switch is per port.
- The cookbook already renders each frontend from its own template, so
  the split follows boundaries the config already has.
- Five Services and addresses for `main` instead of one, and 24
  Deployments per environment instead of one process per VM. kas's
  only backend is one regional ILB and its three Deployments render
  the same server list. It follows the per-zone pattern anyway, and
  every release drains and scales the same way.

## Alternatives considered

### One process per pod, as on the VMs

A direct port: one release per fleet, one Deployment per zone, every
frontend in one process. Fewer objects, and the closest match to what
runs today. Rejected because the frontends' reload tolerance and
scaling signals differ enough that one HPA and one rollout schedule
serve none of them well, and because Gitaly's write path would be in
the same process as public 443.

### kas as one regional Deployment

kas's backend is a single regional ILB. There is no zone ordering to
preserve, and one Deployment with `topologySpreadConstraints` would
do. Rejected because every other release is per zone, and one release
that drains and scales differently is one more thing to know during an
incident.

### An Ingress or Gateway in front of the releases

One Gateway with a route per hostname and port, the releases as its
backends. Rejected because it is a proxy hop in front of HAProxy for
routing HAProxy already does, and the TCP frontends would need
`TCPRoute` with proxy protocol passed through both hops. A
`LoadBalancer` Service per release is the same L4 load balancer
without the hop.

### A dedicated load balancer cluster

A cluster of its own for the load balancers removes the circular
dependency between the pods and the ILBs of the cluster they run in,
which the consolidation creates once canary and kas move onto the same
cluster. Rejected because the dedicated node pools already isolate the
pods from node failures, pool upgrades, and other workloads. A
separate cluster adds isolation from the control plane and the
cluster network only. It protects only the path to the zonal clusters'
backends, since canary and kas are down in that incident either way,
and it is one more cluster to run and upgrade while the fleet is being
consolidated.

### Custom metrics from the start

A KEDA scaler on `haproxy_frontend_current_sessions` for the
connection-bound releases. The clusters run KEDA already.
Rejected because it adds a metrics dependency to the scaling path
before `gprd` has shown that CPU is not enough. If it is not, KEDA is
the next step.

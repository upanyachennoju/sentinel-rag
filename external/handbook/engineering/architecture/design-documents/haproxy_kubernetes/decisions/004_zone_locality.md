---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 004: Zone locality'
description: "How the pods route traffic inside their own zone, as the VMs do."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management
- Fleet Management: the consolidation clusters decide which of the alternatives becomes possible later

## Context

Each VM sends traffic to the GKE cluster in its own zone and treats
the other two zones as `backup`. The cookbook reads the node's zone
from the GCE metadata and picks the matching server list from the role
JSON. Cross-zone traffic is billed and adds latency. This limits it to
the failover case, and the pods have to do the same.

The application backends are ILBs of three zonal GKE clusters, one per
zone. To the HAProxy pods every backend is an address outside their
cluster, and Kubernetes' own zone-aware routing does not apply. GKE's
L4 controller creates one backend service per Service in one cluster,
and no single backend service spans all three zones either. The
cluster consolidation
([production-engineering#29065](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29065))
changes both once the application runs on the regional cluster.

## Decision

One Deployment per zone per release. Each is pinned to its zone with
a `nodeSelector` and renders that zone's servers as primary and the
other two as `backup`. Backup edges are shown for zone c only. b and d
have the same.

```mermaid
graph TB
    nlb["passthrough NLB"]
    subgraph zb ["us-east1-b"]
        pb["haproxy Deployment b"]
        gb["GKE cluster b"]
    end
    subgraph zc ["us-east1-c"]
        pc["haproxy Deployment c"]
        gc["GKE cluster c"]
    end
    subgraph zd ["us-east1-d"]
        pd["haproxy Deployment d"]
        gd["GKE cluster d"]
    end
    nlb --> pb
    nlb --> pc
    nlb --> pd
    pb -->|"primary"| gb
    pc -->|"primary"| gc
    pd -->|"primary"| gd
    pc -.->|"backup"| gb
    pc -.->|"backup"| gd
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class pb,pc,pd new
```

The chart accepts the zone list as a value. A release can be one
Deployment or three without a chart change if the cluster
consolidation makes one of the alternatives below available.

The node pools have a minimum of one node per zone
([ADR 003](003_release_topology.md)) because a soft spread
constraint never scales a pool up from zero: a pod is only Pending
when no existing node has room for it. A hard spread would block a rollout in a
zone with a stockout. Where a spread constraint is used at all, it is
soft.

## Consequences

- This ports the current mechanism and depends only on this
  migration's own chart and values.
- The rendered config is reviewable per zone. A zone is drained by
  scaling one Deployment down, which matches today's zonal drain
  workflow.
- Three Deployments and three HPAs per release instead of one.
- A zone loss is a scale-up on the remaining two zones, with no
  provisioning and no bootstrap, and the dead zone's backends are
  served by the `backup` servers. That is the failure the HAProxy game
  day exists for, and it is no longer a rebuild.
- A zone's share of new connections follows its nodes, weighted by
  pods per node on the external load balancers, and open connections
  do not move. After a restart of a zone's Deployment the zone serves
  about a third of its share for 5 to 15 minutes. The HPA of one zone
  reacts to its own pods only, so the three zones can differ in size
  ([ADR 003](003_release_topology.md#scaling)).
- The `ci` Service sets `trafficDistribution: PreferSameZone`
  ([ADR 007](007_ci_network_placement.md)).

## Alternatives considered

### One Deployment that discovers its zone at startup

An init container reads the zone from the metadata server and renders
the config. One HPA per release, `topologySpreadConstraints` for zone
balance. Rejected because the rendered config is no longer reviewable
per zone, and a zone cannot be drained by scaling one Deployment.

### Regional ILBs with zonal affinity between HAProxy and the backends

GCP's internal passthrough load balancers can prefer backends in the
client's zone and spill over to other zones when the local one is
unhealthy or too small. We already use this in front of `haproxy-ci`
through the `regional-internal-lb-zonal-affinity` module. With one such
ILB per application backend, HAProxy needs one server line per backend
and no primary and backup ordering. The config is then the same
in every zone, and one Deployment per release is enough.

Rejected because it needs one backend service spanning all zones,
which GKE's L4 controller only creates for a Service in one cluster,
and with the application on three zonal clusters there is no such
Service. Once the application runs on the regional cluster, this or
Kubernetes topology-aware routing (below) can replace the per-zone
Deployments with one per release, as a separate decision.

### Kubernetes topology-aware routing

`trafficDistribution: PreferClose` on a Service (or the older
topology-aware hints) sends traffic from a client pod to endpoints in
the same zone and falls back to other zones when there are none.
Rejected because it only works between a pod and a Service in the same
cluster, and HAProxy's backends are ILBs of other clusters.

Once HAProxy and the application share the regional cluster, HAProxy
can target the Services inside the cluster directly and Kubernetes
provides the zone locality, with no ILB hop and no zone ordering in
the HAProxy config. That is the simplest of the four options and the
one to evaluate first, ahead of the zonal-affinity ILBs.

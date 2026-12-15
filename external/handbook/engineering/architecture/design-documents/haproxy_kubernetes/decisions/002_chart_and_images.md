---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 002: Chart and images'
description: "The Helm chart, the container images, and what in the HAProxy configuration changes for a container."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management: the chart, the images, the
  service, and the config port. The `CODEOWNERS` entries in all three
  repositories name the team.
- Fleet Management: the conventions the chart and the service follow

## Context

The HAProxy configuration is rendered by the
[gitlab-haproxy cookbook](https://gitlab.com/gitlab-cookbooks/gitlab-haproxy)
from Chef role JSON: per-zone backend ordering, server lists with
`agent-check` lines, canary weights, and ACL and map files, across three
flavors (main, registry, pages) and three environments. The
[runner managers migration](/handbook/engineering/architecture/design-documents/runner_managers_kubernetes/)
defined a pattern for workloads like this:

- an [argocd/apps](https://gitlab.com/gitlab-com/gl-infra/argocd/apps)
  service with values layered global, environment, shard, cluster
- an upstream chart, or one in
  [gl-infra/charts](https://gitlab.com/gitlab-com/gl-infra/charts) when
  no upstream chart does the job
- images built in
  [gl-infra/ci-images](https://gitlab.com/gitlab-com/gl-infra/ci-images)
  and published to Artifact Registry
- Renovate for versions

## Decision

The chart is `gitlab/haproxy` in gl-infra/charts. It is published to
the ops registry like the other charts there. `haproxy` is the name of
the chart, the argocd/apps path, the namespace, and the node pool
label. The `ci` release's pools are labelled `haproxy-ci`
([ADR 007](007_ci_network_placement.md)). The metrics catalog service
is `haproxy` as well ([ADR 006](006_observability.md)).

```mermaid
graph TB
    renovate["Renovate"]
    subgraph upstream ["Upstream images"]
        hub_haproxy["haproxy:3.0<br/>Docker Hub"]
        hub_busybox["busybox<br/>Docker Hub"]
        agent_src["gitlab-haproxy-agent"]
    end
    ci_images["ci-images"]
    ar["Artifact Registry"]

    charts["gl-infra/charts"]
    ops_reg["ops registry"]
    apps["argocd/apps<br/>config template, pools"]
    argocd["ArgoCD"]

    release["release<br/>Deployments per zone, Service"]

    hub_haproxy --> ci_images
    hub_busybox --> ci_images
    agent_src --> ci_images
    ci_images --> ar
    charts --> ops_reg
    ops_reg --> argocd
    apps --> argocd
    argocd --> release
    ar -.-> release
    renovate -.-> ci_images
    renovate -.-> charts
    renovate -.-> apps

    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class release new
```

### What the chart renders

- Per zone: a Deployment, an HPA on CPU, and a PodDisruptionBudget.
- Per release: one `LoadBalancer` Service, a PodMonitor, cert-manager
  Certificates for hostnames the fleet certificates do not cover
  (none of the eight releases has one),
  the Reloader annotation that rolls the pods when a mounted Secret
  changes, and the HTTP error pages.
- The agent as a sidecar. Its image tag is a value so Renovate can bump
  it.
- A preStop hook that disables the check frontends, waits for the load
  balancer health check to notice, then sends `SIGUSR1` for a soft
  stop. The termination grace period covers `hard-stop-after 30m`
  ([ADR 008](008_rollouts.md)).

### Where the config lives

The chart accepts the config as one string through `tpl`. The template
and its parameters are argocd/apps values. They were ported from the
cookbook templates a section at a time and diffed against the VM
config. The rendered config is written to a ConfigMap. A checksum
annotation on the pod template makes a config change a rolling deploy
([ADR 008](008_rollouts.md)). The review check is the rendered diff in
the MR. A config HAProxy rejects fails the startup probe, and the
rollout stops with the old pods still serving.

Cloudflare's origin-pull CA is a public CA and a cookbook file today.
It ships in the chart and is written to the config ConfigMap.

### What changes in the config for a container

- The pods set the TCP sysctls the VMs have from Chef, as pod sysctls:
  BBR congestion control, `tcp_rmem`, `tcp_wmem`, `tcp_notsent_lowat`,
  `tcp_slow_start_after_idle`, and the listen backlog (`somaxconn`,
  `tcp_max_syn_backlog`). Pages and registry serve clients that are
  not behind Cloudflare, and with cubic and the default buffers slow
  clients are slower and resets more frequent. The HAProxy node pools
  allow `net.*` sysctls.
- `main-ssh` and `pages` set `ip_local_port_range` to 10000 to 65535.
  Source ports towards the backend servers are the limit of those two
  releases.
- The HAProxy node pools have `nf_conntrack_max` at 1048576. A node
  tracks every connection of its pods
  ([ADR 003](003_release_topology.md)).
- HAProxy runs as non-root without `daemon` or `chroot`, and binds IPv4
  only. The VMs render an IPv6 bind on every port, but they have no
  global IPv6 address and every backend is IPv4, so those binds see no
  traffic today. Pages IPv6 is still served by its TCP proxy LB, which
  connects to the pods over IPv4.
- `stats auth` and `stats admin` are removed. The stats port is only
  reachable inside the cluster, and the agent-check control plane
  overwrites any admin action at the next check anyway. The registry
  `peers` section is dropped. The VMs render it with the local node
  only, so it replicates nothing.
- The session rate limits (`rate-limit sessions`) are removed. The
  value is per process and was sized for the VM count. The registry
  per-client limit is unchanged.
- The `check_http`, `check_https`, and `check_ssh` monitor frontends
  become the readiness probe and the preStop drain target. The kas
  releases have a new `check_kas` on `nbsrv(kas)`, where the VM's load
  balancer check looks at `/-/available-http`.
- Config from the cookbook that does nothing is dropped. The
  evidence is in the MR: `tfo` on the binds, which the VMs never
  negotiated, the unused `stick-table` in the `kas` and `ssh`
  frontends, and the second stats bind.

### Images

ci-images builds three images. They are published to Artifact Registry
like the rest of the fleet's images and pulled from there:

- `haproxy` wraps the official `haproxy:3.0` image with nothing added.
  The official image has the prometheus exporter, Lua, and OpenSSL
  compiled in and ships `socat` for the preStop hook. The pods run the
  3.0 LTS branch because the VMs run it, so the platform and the version
  do not change in one step. 3.0 has the JSON log encoding the request
  log uses ([ADR 006](006_observability.md)). `init-state` arrived in
  3.1, so the startup probe still needs its initial delay
  ([ADR 008](008_rollouts.md)). Renovate bumps the tag within 3.0.
  Moving past 3.2 later means renaming the `ssh` and `kas` frontends:
  3.3 rejects a frontend and a backend under one name, and the backend
  names are in the dashboards and the agent-check keys. The official
  image is built on Debian with a newer OpenSSL than the PPA build on
  the VMs. The TLS comparison on `gstg` covers that difference.
- `gitlab-haproxy-agent` wraps the image the agent project publishes,
  so the sidecar also comes from Artifact Registry. It is the same
  binary as on the VMs. It talks to the Consul client on the same node
  through the node address instead of `localhost`.
- `haproxy-init` is the init container image of the pods. Today it
  wraps the official `busybox` image with nothing added. The `ci`
  release uses its `ip` to add the second interface's route
  ([ADR 007](007_ci_network_placement.md)).

## Consequences

- The cookbook's templates are ported incrementally into argocd/apps
  values, and the two renderings can be compared line by line while
  both fleets exist.
- Each release has its own config template in its shard values. The
  backend pools, hostnames, thread count, and resources are environment
  values. The log formats and Cloudflare ranges are global values. A
  backend change is one edit for every release.
- Pulls never go to Docker Hub or `registry.gitlab.com` at runtime.
- The client address handling depends on the pod seeing the real source
  address: `set-src` from `CF-Connecting-IP` on 80 and 443, and
  `expect-proxy` on 22 and 8150. `externalTrafficPolicy: Local` on a
  passthrough NLB provides it.

## Alternatives considered

### Upstream haproxytech/haproxy chart

The [haproxytech/haproxy chart](https://github.com/haproxytech/helm-charts/tree/main/haproxy)
runs one HAProxy Deployment or DaemonSet from a `config: |` string. It
has `includes` for map files, `sidecarContainers`, `initContainers`,
`extraVolumes`, HPA or KEDA, a PDB, a `LoadBalancer` Service, and a
ServiceMonitor. It accepts the config as a string like ours does.
Rejected because the Kubernetes objects it renders do not fit the
releases:

- It renders one Deployment and one Service that selects that
  Deployment's pods. The releases need three Deployments, one per zone,
  behind one Service.
- Sidecars are raw container specs pasted into values and repeated per
  release. There is no image tag Renovate can bump.
- It has no preStop drain sequence. Adding one means wrapping the chart
  in another chart, at which point the wrapper is the chart.

### Official image straight from Docker Hub

Nothing has to be built. Rejected because every pull under HPA and node
churn would depend on Docker Hub's availability and rate limits, Wiz
would not scan the image, and GKE image streaming only works for images
in Artifact Registry. Wrapping it means a small Dockerfile and one more
image to keep up to date.

### Agent image from its own registry

The agent project publishes its own image to `registry.gitlab.com`
through goreleaser. It works as is. Rejected because every other
workload image comes from Artifact Registry and the argocd/apps values
assume that. A wrapper in ci-images follows the pattern.

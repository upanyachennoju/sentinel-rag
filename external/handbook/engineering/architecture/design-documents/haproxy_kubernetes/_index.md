---
title: HAProxy on Kubernetes
description: Moving the GitLab.com HAProxy fleet from Chef-managed VMs to GKE Deployments with HPA, and how traffic is moved across without changing the proxy.
status: implemented
creation-date: "2026-09-11"
authors: [ "@igorwwwwwwwwwwwwwwwwwwww" ]
coaches: []
dris: [ "@igorwwwwwwwwwwwwwwwwwwww" ]
owning-stage: "~group::Networking & Incident Management"
participating-stages: []
toc_hide: true
---

<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Status

Implemented. The tracking issue is
[production-engineering#29644](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29644).
The control plane this design depends on is done and documented in
[A Control Plane for HAProxy](/handbook/engineering/architecture/design-documents/haproxy_control_plane/).

## Summary

GitLab.com ingress behind Cloudflare was 80 HAProxy VMs in `gprd`, managed by Chef, sized for
peak traffic plus a spare zone's worth of capacity around the clock. This
document describes the move of the same HAProxy configuration into GKE Deployments with
HPA, one Deployment per zone, deployed through argocd/apps, without changing the
proxy technology. Runtime state is already desired state in Consul KV
applied by `gitlab-haproxy-agent`. The pods run the same agent as a
sidecar, so the control mechanism does not change.

The main challenge is moving
traffic from the VMs to the pods without interruption and with a fast
way back, across three different kinds of entry point. For HTTP on `gitlab.com` the cells
http-router already sits in front of us and can split traffic per request.
For raw TCP on ssh and kas nothing programmable sits in front of the GCP
address, so the switch is per port. Customers point DNS at the pages
address, so it has to move as it is. Each needs its own mechanism,
described in [ADR 001](decisions/001_traffic_cutover.md).

## Motivation

The HAProxy fleet is the last large stateless Chef-managed fleet on
GitLab.com. Postgres, Redis, and Gitaly remain on VMs. The application
tier, the runner managers, and most supporting services already run on
Kubernetes. The two problems that make the VM fleet expensive to operate
are the runtime state control path and the VMs themselves. The control
plane work fixed the first, this document addresses the second.

### Why invest in HAProxy at all

The plan to remove HAProxy from GitLab.com has existed for years. A
Kubernetes migration was evaluated in 2022
([production-engineering#15064](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/15064)),
and the
[Envoy Gateway migration](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/1641)
is the current successor. None of these
efforts has been funded through to production, and HAProxy still fronts
every request to gitlab.com. Three consequences:

- Mission-critical infrastructure gets invested in for as long as it is
  in service, including when it is on its way out. Ingress is where a
  reliability problem costs the most, and "it will be replaced" is not a
  reason to leave a Chef-managed fleet of fixed size, upgraded by hand,
  in that position for another unknown number of years.
- The fleet has had incidents and is expensive to change. The
  server-state file cached stale backend addresses
  ([production-engineering#12152](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/12152)),
  reloads reset canary state, and rebooted nodes lost their drain state
  ([production-engineering#27563](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/27563)).
  The control plane work fixed those. Changes are still a role JSON edit
  and a Chef converge across 80 nodes, with no rendered diff to review,
  no rolling rollout, and no rollback except another converge. That
  makes every blocklist entry, canary weight, and version bump rare and
  risky, and it has nothing to do with which proxy is running.
- A modernized fleet is easier to remove. Once the ingress addresses,
  the cutover procedure, and the observability wiring exist for pods,
  replacing the proxy inside them is a much smaller change than
  replacing the VM fleet, and Envoy Gateway needs those parts as well.

The same reasoning held for
[GitLab Runner](/handbook/engineering/architecture/design-documents/runner_managers_kubernetes/):
docker-machine was deprecated
and scheduled for removal, and the work to run it well on Kubernetes
after years without investment was still worth it, both for reliability
and for how much simpler the executor migration became.

### Pain points

- **Provisioning is unreliable.** A new node is a Terraform apply
  followed by a Chef bootstrap that installs packages, clones
  repositories, and converges the role, with no machine image at any
  point. The bootstrap depends on the Chef server, package mirrors, and the ops git
  mirrors being reachable and current at that moment, and it fails often
  enough that adding a node is something people schedule and watch. The
  recorded game day runs put a replacement at 9 to 30 minutes to
  provision plus 13 to 24 minutes to bootstrap when it works
  ([recovery measurements](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/disaster-recovery/recovery-measurements.md#haproxytraffic-routing-zonal-outage-dr-process-time)).
- **No autoscaling.** 60 `haproxy-main`, 5 `haproxy-pages`, 6
  `haproxy-registry`, and 9 `haproxy-ci` VMs in `gprd`, all
  `t2d-standard-8`, sized for peak plus the loss of one zone, and running
  at that size all day. `gstg` has 10 and `pre` has 3, with no ci fleet.
- **Chef and Ubuntu Pro.** The fleet depends on Chef converges, a Chef
  server, and paid OS support. The stateless services have already been
  moved off all three.
- **Manual upgrades.** The `haproxy` package is excluded from unattended
  upgrades because a binary upgrade needs a coordinated drain, so version
  bumps are done by hand. Node OS patching is recurring manual work
  ([production-engineering#29158](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29158)).
- **Per-VM identity everywhere.** Dashboards, alerts, drain scripts and
  the Terraform instance-group constraints all assume a fixed, named set of
  machines.
- **Configuration from five places.** Role JSON in chef-repo, cookbook
  attributes and templates, two git repositories cloned onto every node
  for the deny and captcha lists, the Cloudflare IP ranges fetched by
  URL, and secrets from Vault. Each has its own update path and cadence.
- **Zonal outage recovery.** Losing a zone
  removes a third of the fleet, and the recovery procedure is to
  provision replacement VMs in the other zones. The quarterly game day on
  `gstg` exercises that procedure and nothing else: it times the
  provisioning path above, which is the weakest part, and never the
  traffic path. It has not been run on `gprd`.

### Goals

- Every HAProxy flavor runs as pods on GKE with HPA, config rendered from
  Helm values that mirror today's role JSON, secrets and lists from Vault
  through External Secrets.
- Traffic is moved from VMs to pods per service and per port with a tested
  single-command rollback at every step, and every switch can be undone
  until the VMs are decommissioned.
- The pods emit the same metrics as the VMs, with the same `backend`
  and `frontend` labels, as their own `haproxy` service with one shard
  per release. The release-tools promotion check and the SLIs of the
  services behind HAProxy read the pods.
- HAProxy request logs are still written to BigQuery with the fields
  the `haproxy_logs` table has today.
- Per flavor, the VM fleet, its Chef roles, its Terraform modules, and
  the chef-repo helper scripts are removed once the pods have served
  production long enough that the team no longer wants the VMs back.

### Non-Goals

- Changing the proxy. No Envoy, no Cloudflare Load Balancer, no GCP
  Application Load Balancer. The configuration is ported as it is.
- Changing the control plane. ChatOps and the agent are unchanged.
- Changing what HAProxy does: blocklists, origin-pull verification, and
  proxy-protocol handling are unchanged. Building a replacement for
  the two remaining per-process rate limits in the application or
  Cloudflare is out of scope.
- Solving cells routing for ssh. The global gitlab-shell design does that
  behind HAProxy and is independent of this work.
- Sending HAProxy logs anywhere other than BigQuery. Elasticsearch or
  the OTel/ClickHouse pipeline can be added later on top of Cloud
  Logging.

## Proposal

Lift and shift the HAProxy configuration into GKE. Each decision
below has its own record under [Decision log](#decision-log), with the
alternatives considered.

- Our own Helm chart in
  [gl-infra/charts](https://gitlab.com/gitlab-com/gl-infra/charts),
  deployed through argocd/apps, rendering `haproxy.cfg` from values that
  mirror today's role JSON. Thin images in ci-images, pulled from
  Artifact Registry. ([ADR 002](decisions/002_chart_and_images.md))
- One release per protocol group and address, eight per environment:
  `main-http`, `main-ssh`, `main-kas`, `main-internal-http`,
  `main-internal-kas`, `registry`, `pages`, `ci`. Each with its own address and Service, on dedicated
  node pools in the regional Dataplane V2 cluster the cluster
  consolidation created in each environment. ([ADR 003](decisions/003_release_topology.md))
- One Deployment per zone per release, each rendering its own zone's
  backends as primary and the other two as `backup`, as the VMs do today.
  ([ADR 004](decisions/004_zone_locality.md))
- Certificates, credentials and deny lists from Vault through External
  Secrets. The Cloudflare IP ranges are a chart value, rendered into the
  config and into each Service's allowed source ranges. ([ADR 005](decisions/005_configuration_inputs.md))
- The pods as the `haproxy` service with one shard per release, logs
  as JSON to stdout through a Cloud Logging sink into BigQuery.
  ([ADR 006](decisions/006_observability.md))
- Rolling updates with a startup probe as the automated halt.
  ([ADR 008](decisions/008_rollouts.md))
- Ingress through GKE `LoadBalancer` Services on addresses reserved in
  Terraform, with Cloudflare Spectrum in front as today. Traffic is moved per
  entry point: the http-router splits HTTP per request, each Spectrum
  app's origin moves per port, internal clients move by DNS and by
  config. Pages and registry have publicly advertised addresses that
  cannot change, so they hand them over per port, with 20 to 90 seconds
  of disruption per step. Their forwarding rules are the only GCP object the
  VMs and the pods share. ([ADR 001](decisions/001_traffic_cutover.md))
- `ci` runs on the Dataplane V2 cluster, whose HAProxy node pools have
  a second interface in the `ci-gateway` VPC, with GKE creating the
  internal load balancer there. The runner egress firewall allows the
  new subnet, and the gateway URL of each runner shard has the name of
  the new load balancer ([ADR 007](decisions/007_ci_network_placement.md)).

### What must keep working

- `/chatops gitlab run canary` and the SRE zonal-drain workflow:
  unchanged, they write KV and the agent applies it. The pods are more
  nodes running the agent.
- The release-tools `canary up` promotion check. It queried a metric of
  the old `haproxy_exporter` and passed on the empty result;
  <https://gitlab.com/gitlab-org/release-tools/-/merge_requests/5448>
  moves it to `haproxy_backend_status`, averaged per backend across
  instances. It selects on `backend`, not `type`, and the pods emit the
  same series.
- Zone locality. Each VM routes to the backends in its own zone and
  falls back to the other two, so most traffic is inside one zone and
  a zonal drain is a drain of one zone's load balancers. One Deployment
  per zone, rendering its own zone's servers as primary and the other
  two as `backup`, preserves both ([ADR 004](decisions/004_zone_locality.md)).
- Client IP handling: proxy-protocol v2 from Spectrum on 22 and kas 8150,
  `CF-Connecting-IP` on 80 and 443, the Cloudflare-only source ACLs, and
  origin-pull client certificate verification on 443.
- Per-process rate limits. Two were left in HAProxy: the registry
  per-source-IP limit (4000 requests per 10 s) and the ssh
  `rate-limit sessions 110`. The effective limit is the value times the
  instance count, which was fixed on the VMs and floats under HPA. The
  ssh limit is removed on the pods, the registry limit is unchanged
  ([ADR 002](decisions/002_chart_and_images.md)).
- The pages and registry addresses. Customers point custom-domain DNS at
  the pages address, and the registry address is published in the
  GitLab.com settings documentation for allowlists. Both move to the
  pods, neither changes. Nothing else has an address anyone outside sees:
  the Spectrum ports show Cloudflare's addresses, and the internal
  gateway and ci-gateway clients use hostnames.
- ci-gateway: job VMs fetch repositories and upload artifacts through
  `*.ci-gateway.int.gprd.gitlab.net`, over VPC peering into the
  `ci-gateway` VPC, with source ranges allowlisted in the frontend. The
  replacement for the VMs has to be reachable over that peering with the
  source addresses preserved.

### What changes

The configuration is ported as it is. What changes around it:

- One process per VM serving every frontend becomes one release per
  protocol group and address, eight per environment. Internal gateway
  clients have their own pods.
- A fixed fleet becomes an HPA per zone and release. A zone loss is a
  scale-up on the other two zones instead of a rebuild.
- A change is an MR with a rendered diff and a rolling deploy, rolled
  back by revert, instead of a role JSON edit and a converge. Version
  bumps are Renovate MRs instead of a manual drain.
- The pipeline of the repository that owns the deny lists and the
  captcha list publishes them to Vault, and External Secrets mounts them
  into the pods, instead of git clones on every node.
- Only Cloudflare's address ranges can connect to 22 and 8150, through
  each Service's allowed source ranges. The VMs' firewall is open on
  those ports and only 443 checks who connects.
- The HAProxy binary is the official 3.0 LTS build from Artifact
  Registry instead of the PPA build on Ubuntu Pro, the same version
  the VMs run.
- HAProxy writes one JSON object per request to stdout, which a Cloud
  Logging sink of its own exports to a new BigQuery table. The VMs
  write the positional format fluentd parses.

### Risks

- **Circular dependency on the cluster.** Once the consolidation moves
  canary and kas onto the same cluster, the pods route to ILBs of the
  cluster they run in, and a cluster-wide incident takes ingress down
  with it. The pods run on dedicated, tainted node pools, so node
  failures, node pool upgrades, and other workloads' resource use do
  not affect them. What remains is the control plane and the cluster
  network. Accepted: a dedicated LB cluster would protect ingress for
  the zonal clusters' backends only, since canary and kas are down in
  that incident either way, and it is one more cluster to run against
  the consolidation direction. ([ADR 003](decisions/003_release_topology.md))
- **HPA and long-lived connections.** CPU tracks TLS load, but
  websockets, kas tunnels, and ssh sessions do not release on scale-in.
  Conservative scale-down, a per-pod `maxconn` sized to requests, and the
  same 30 minute cutoff the VMs have through `hard-stop-after`. Checked
  on `gstg` by holding websocket, kas and ssh connections open through a
  forced scale-in and a deploy: they end at the 30 minute cutoff and not
  before. A new pod receives only new connections, so the minimum of
  a release is sized for its load
  ([ADR 003](decisions/003_release_topology.md#scaling)).
- **Startup window.** HAProxy before 3.1 treats every backend as UP until the
  first health checks complete. On VMs that only happens at boot. Under
  HPA it happens on every scale-up and deploy, and it matters most when
  a backend ILB is down, which is exactly when HPA is likely to be
  scaling. The startup probe's initial delay is one health-check round
  (`inter × fall` plus `spread-checks`), so the pod receives no traffic
  until then. Checked on `pre` by making one backend unreachable and
  scaling up: the new pod's first connections go to the other backends.
- **Instance identity in observability.** Pod names churn and the
  instance count floats. Every dashboard, alert and runbook step that
  names a VM has to be updated. The pods are the `haproxy` service of
  the metrics catalog, one shard per release, with `pod` as the
  instance label. The SLIs of the services behind HAProxy select
  `type="haproxy"` and the shard ([ADR 006](decisions/006_observability.md)).
- **Nodes leaving the load balancer.** A cordoned GKE node can remain
  in the load balancer's backend list until it is deleted. New connections
  sent to it find no pod, and open ones hang until they time out. This
  is what caused the hour-long runner manager hangs on the kas ILB in
  [production-engineering#29764](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29764).
  With `externalTrafficPolicy: Local` the health check should remove a
  node as soon as its last pod is deleted. Whether that also happens on a
  cordoned node is checked on `gstg` and asked of GCP.

## Design and implementation details

### Architecture Overview

Runtime state (Consul KV, `gitlab-haproxy-agent`, `agent-check`) is left
out of these diagrams. It is the same on VMs and pods.

#### Before

Four fleets, four kinds of entry point. Every GCP address is a Terraform
forwarding rule per port pointing at a target pool of VMs.

```mermaid
graph TB
    subgraph edge ["Cloudflare"]
        spec["Spectrum gitlab.com<br/>22 direct (PROXY v2), 80 http, 443 https"]
        altssh["Spectrum altssh.gitlab.com<br/>443 to 22 (PROXY v2)"]
        kas["Spectrum kas.gitlab.com<br/>443 to 8150 (PROXY v2)"]
    end
    dns_reg["DNS registry.gitlab.com<br/>not proxied"]
    dns_pages["DNS *.gitlab.io + custom domains<br/>IPv4 and IPv6, not proxied"]
    int["clients inside the network<br/>Gitaly, cert-check"]
    psc["runner and job VMs<br/>VPC peering to the ci-gateway VPC"]

    subgraph gcp ["GCP, Terraform"]
        a_main["main address<br/>22, 80, 443, 8150"]
        a_reg["registry address<br/>80, 443"]
        a_pages["pages address<br/>80, 443, IPv6 via TCP proxy"]
        ilb_int["internal-gateway.gprd.gitlab.net ILB<br/>80, 443, 11443, 22"]
        ilb_ci["ci-gateway ILB in the ci-gateway VPC<br/>regional, 8989"]
    end

    subgraph vms ["haproxy VMs, Chef"]
        v_main["haproxy-main x60"]
        v_reg["haproxy-registry x6"]
        v_pages["haproxy-pages x5"]
        v_ci["haproxy-ci x9<br/>second NIC in the ci-gateway VPC"]
    end

    spec --> a_main
    altssh --> a_main
    kas --> a_main
    dns_reg --> a_reg
    dns_pages --> a_pages
    int --> ilb_int
    psc --> ilb_ci
    a_main --> v_main
    ilb_int --> v_main
    a_reg --> v_reg
    a_pages --> v_pages
    ilb_ci --> v_ci
    v_main --> be["GKE service ILBs<br/>web, api, git, ssh (zonal), canary, kas"]
    v_reg --> be
    v_pages --> be
    v_ci --> be

    classDef old fill:#ffcdd2,stroke:#b71c1c,color:#4a0d0d
    class v_main,v_reg,v_pages,v_ci old
```

#### After

Every address is reserved in Terraform. Every forwarding rule and backend
service is created by GKE for a `LoadBalancer` Service. Spectrum and DNS
point at the new addresses. Pages and registry have the same addresses.

```mermaid
graph TB
    subgraph edge ["Cloudflare"]
        spec["Spectrum gitlab.com<br/>22, 80, 443"]
        altssh["Spectrum altssh.gitlab.com<br/>443 to 22"]
        kas["Spectrum kas.gitlab.com<br/>443 to 8150"]
    end
    int["clients inside the network<br/>Gitaly, cert-check"]
    dns_reg["DNS registry.gitlab.com"]
    dns_pages["DNS *.gitlab.io + custom domains"]
    psc["runner and job VMs<br/>VPC peering"]
    relay["job router Relay<br/>PSC"]

    s_http["main-http<br/>80, 443"]
    s_ssh["main-ssh<br/>22"]
    s_kas["main-kas<br/>8150"]
    s_int["main-internal-http<br/>11443"]
    s_ikas["main-internal-kas<br/>8150"]
    s_reg["registry<br/>80, 443"]
    s_pages["pages<br/>80, 443, IPv6"]
    s_ci["ci<br/>8989"]

    spec -->|"80, 443"| s_http
    spec -->|"22"| s_ssh
    altssh --> s_ssh
    kas --> s_kas
    int --> s_int
    relay --> s_ikas
    dns_reg --> s_reg
    dns_pages --> s_pages
    psc --> s_ci
    s_http --> be["GKE service ILBs"]
    s_ssh --> be
    s_kas --> be
    s_int --> be
    s_ikas --> be
    s_reg --> be
    s_pages --> be
    s_ci --> be

    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class s_http,s_ssh,s_kas,s_int,s_ikas,s_reg,s_pages,s_ci new
```

### Operations

- Every change replaces pods, nothing reloads a running process. Config
  changes and image bumps are rolling updates with a startup probe that
  stalls a broken config at the first pod, `pre` and `gstg` before
  `gprd`, rollback by revert. List changes restart the pods that mount
  them through Reloader. ([ADR 008](decisions/008_rollouts.md))
- HPA scale-down is slow (15 minute window, 10 percent per 5 minutes) so
  long-lived connections drain instead of being cut in bulk. A
  PodDisruptionBudget per zone Deployment lets a node drain evict one
  pod per zone at a time.
- GKE node pool upgrades use the default surge strategy. The PDB and the
  30 minute grace period are enough.

### Alignment

Each decision record lists the teams whose review it needs.

### Rollout

1. `pre`, against a fleet of one VM per flavor and no ci fleet, in this
   order: node pool, images, chart, the `main-http` release with the
   rendered config, certificates and lists from Vault, the log sink,
   the metrics catalog and dashboard changes, then the release enabled,
   then its address and the cutover. The `pre` cutover is the per-port
   Spectrum origin switch, rehearsed there before `gprd`. This is the
   first place the pods run.
2. `gstg`, all fleets, running alongside the Chef fleet: the http-router
   split, the per-port origin switch and its rollback, the address
   handover on registry and pages, and
   `/chatops gitlab run canary --gstg` against pods.
3. `gprd` main 80 and 443 through the http-router, starting at a small
   share of requests, rolled back by a flag change.
4. `gprd` internal gateway, kas 8150, 22 and altssh, the PSC paths of
   the runner managers, then the Spectrum origins of 80 and 443.
5. `gprd` ci, one runner shard at a time.
6. `gprd` pages, then registry: IPv4 per port, IPv6 for pages as a
   switch of the TCP proxy load balancer's backends, then the address
   handover to the Service.
7. Decommission per fleet: the VMs, the Chef roles, the Terraform
   modules of the VM fleets, the chef-repo helper scripts, and the
   http-router rule.

The VM fleets ran at full capacity until they were stopped, so that
any switch could be undone. At list price the 80 gprd VMs cost about
$20k per month for as long as that lasted.

### Open Questions

To observe on `gstg` before any production window:

- How quickly a Spectrum origin change takes effect for new connections,
  and what happens to connections in flight on the old origin.
- Node membership of a backend-service-based L4 load balancer when a
  node is cordoned but Ready, with `externalTrafficPolicy: Local`: does
  the `healthCheckNodePort` check remove it once the pods are deleted, and
  how long does that take.

## Decision log

- [ADR 001: Traffic cutover](decisions/001_traffic_cutover.md)
- [ADR 002: Chart and images](decisions/002_chart_and_images.md)
- [ADR 003: Release topology](decisions/003_release_topology.md)
- [ADR 004: Zone locality](decisions/004_zone_locality.md)
- [ADR 005: Configuration inputs](decisions/005_configuration_inputs.md)
- [ADR 006: Observability](decisions/006_observability.md)
- [ADR 007: ci network placement](decisions/007_ci_network_placement.md)
- [ADR 008: Rollouts](decisions/008_rollouts.md)

## Alternative Solutions

### Replace the proxy

The Envoy Gateway migration is the long-term answer, is in its
non-production phase, and is not
blocked by this work. The pain points above are independent of the proxy
technology and are fixed with much smaller scope.

### Kubernetes Ingress or Gateway API

An ingress controller is configured through route resources instead of a
config file. Most of what the config file does today (ACLs, rate
limits, TCP frontends with proxy protocol, origin-pull verification,
the agent checks for the control plane) has no equivalent in Ingress
and only a partial one in Gateway API, so this is a rewrite of the
configuration and a new control plane, not a port. It also puts the
same effort into a second proxy stack while Envoy Gateway is the
long-term answer. Putting an ingress controller in front of HAProxy
instead adds a proxy hop and cost for routing HAProxy already does. The
design has one `LoadBalancer` Service per release and HAProxy as the
only proxy.

### Do nothing

Keep the VM fleet as it is until the proxy is replaced. The
[motivation](#why-invest-in-haproxy-at-all) covers why not: the
replacement has been planned for years without reaching production, and
the fleet's provisioning, change process, and zonal recovery are
liabilities now.

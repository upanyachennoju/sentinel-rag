---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 001: Traffic cutover'
description: "How traffic is moved from the HAProxy VMs to the pods for each entry point, and how each move is undone."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management: the procedure and its rollbacks
- Cells: the http-router rule, its configuration, and its removal
- Delivery, release managers in particular: canary behavior during the mixed-fleet period, PCL timing around the windows
- Package (registry) and Pages: the address handover and the seconds of disruption per port
- Environments (kas): the 8150 origin switch
- Runners Platform: the gateway URL of the runner shards

## Context

Traffic is moved from the VMs to the pods with these constraints:

- No interruption, or seconds of it where a published address allows
  no other way.
- Rollback is one command or one MR revert, and works until the VMs are
  decommissioned.
- Per service or per port, never all at once.
- No change visible to clients: addresses, hostnames, certificates, and
  the client address HAProxy sees are the same on both sides.

The fleet has four kinds of entry point, and what sits in front of each
decides how finely traffic can be split and where the switch is made:

- HTTP on `gitlab.com` passes through the cells http-router Worker, which
  can route per request. Behind the Worker, 80 and 443 are `http` and
  `https` ports of the same Spectrum application that has 22 as a
  `direct` port, so the Worker's origin fetch goes to the Spectrum
  origin, not to a plain proxied record.
- ssh, altssh and kas are Spectrum `direct` ports: one port, one origin
  address, and nothing on the Cloudflare side that can route per
  request.
- The pages and registry addresses are visible to customers. Custom
  domain DNS points at the pages address, and the registry address is
  published in the GitLab.com settings documentation for allowlists.
  Neither is behind Cloudflare.
- The internal gateway ILB and the ci-gateway ILB have only our own
  clients, which use hostnames we control.

Terraform owns the external addresses, the DNS records, and the Spectrum
apps that point at them. GKE's L4 controller owns the forwarding rules,
backend services, NEGs, and health checks it creates for each
`LoadBalancer` Service.

## Decision

Every release has its own address, reserved in Terraform and handed to
the `LoadBalancer` Service by name. The VMs and the pods share no GCP
object, with one exception: pages and registry have publicly advertised
addresses that cannot change, so their forwarding rules are shared
during the handover. The old addresses, forwarding rules, and target
pools exist until the VMs are decommissioned, so that any switch can
be undone until then, with one exception: the last step of the pages
and registry IPv4 handover deletes the Terraform forwarding rules, and
after it rollback means recreating them. That step is done last, once
the retargeting has shown the pods work, at a chosen time.

A release that moves to another cluster needs a second set of addresses
and NEG names for the time both run. An address attaches to one
forwarding rule, and zonal NEG names are unique per project and zone,
not per cluster. The second set remains after the migration.

Before any production traffic, each release is tested from Cloudflare
through a Spectrum app on a test hostname pointing at the new address,
with the same ports and proxy-protocol settings as production. This
exercises origin-pull verification on 443 and the proxy-protocol source
ACL on 22, which no handoff through the VMs would.

WAF, custom rules, and rate limits are zone settings. The router origin
names are records in the zone the request arrives on, so the router
path has the zone's rules: the WAF has run before the Worker fetches
the origin. A test hostname is covered by the managed ruleset and none
of the host-scoped rules, so fewer rules apply to it than to production.

The mechanism for each entry point is the one its constraint allows.
Everything else in this record follows from this table.

| Entry point | Constraint | Mechanism | Granularity | Switch and rollback |
|---|---|---|---|---|
| 80 and 443 (`main-http`) | Behind Cloudflare, the http-router already chooses origins | `cf.resolveOverride` in the router, Flagship rollout percentage | per request, any percentage | seconds, a Flagship rule |
| 22 and kas 8150 (`main-ssh`, `main-kas`), altssh | TCP, invisible to the router. Spectrum has an origin list per app | `[VM, GKE]` then `[GKE]` in the app's origin list, set by hand, recorded in Terraform | per connection, half then all | seconds, an API call |
| registry and pages IPv4 | Published address, no Cloudflare | forwarding rule retargeted to the Service's target pool, the Service lists the address in `externalIPs` | all or nothing per port | 20 to 30 seconds, Terraform apply, back with `set-target` per port |
| registry and pages IPv6 | Same address, on a global TCP proxy | backend service switched from the VM instance groups to the Service's zonal NEGs | all or nothing per port | apply duration with draining, revert |
| internal gateway 11443 (`main-internal-http`) | Clients inside the network that resolve a name, forwarding rules on an ephemeral address, so no retarget | the release's internal address added next to the VM ILB's in the A records, then alone | about half per resolver, then all | DNS TTL, up to 5 minutes each way |
| ci 8989 | ILBs and runner peering in a separate VPC, peering is not transitive, so the pods have an interface there ([ADR 007](007_ci_network_placement.md)) | a second name for the pod load balancer, set as the gateway URL per runner shard | per runner shard | a runner config change per shard |

Two rules follow. The VM path is reachable during every move, so
rollback is a configuration change and never a rebuild. And the switch
is made by hand only where a Terraform apply would race it (the
Spectrum origin list). Everywhere else Terraform is the switch.

The `main` fleet during the migration, with the http-router splitting HTTP and
the Spectrum origins for 22 and 8150 moved per port:

```mermaid
graph TB
    subgraph edge ["Cloudflare"]
        hr["http-router<br/>gitlab.com/*"]
        spec["Spectrum gitlab.com"]
        kas["Spectrum kas.gitlab.com"]
    end

    subgraph gcp ["GCP"]
        a_http["main-http address (Terraform)<br/>rule (GKE): 80, 443"]
        a_ssh["main-ssh address (Terraform)<br/>rule (GKE): 22"]
        a_old["old main address (Terraform)<br/>rules per port: 22, 80, 443, 8150"]
        a_kas["main-kas address (Terraform)<br/>rule (GKE): 8150"]
        p_http["main-http pods"]
        p_ssh["main-ssh pods"]
        v_main["haproxy-main VMs<br/>target pool"]
        p_kas["main-kas pods"]
    end

    spec -->|"80, 443"| hr
    hr -->|"share of requests<br/>resolveOverride"| a_http
    hr -->|"rest"| a_old
    spec -->|"22, before the switch"| a_old
    spec -.->|"22, after the switch"| a_ssh
    kas -->|"8150, before"| a_old
    kas -.->|"8150, after"| a_kas
    a_http --> p_http
    a_ssh --> p_ssh
    a_old -->|"target pool"| v_main
    a_kas --> p_kas

    classDef old fill:#ffcdd2,stroke:#b71c1c,color:#4a0d0d
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class v_main old
    class hr,p_http,p_ssh,p_kas new
```

The `main` fleet at the end, with the old address removed and the
http-router rule removed:

```mermaid
graph TB
    subgraph edge ["Cloudflare"]
        hr["http-router<br/>gitlab.com/*"]
        spec["Spectrum gitlab.com"]
        kas["Spectrum kas.gitlab.com"]
    end

    subgraph gcp ["GCP"]
        a_http["main-http address (Terraform)<br/>rule (GKE): 80, 443"]
        a_ssh["main-ssh address (Terraform)<br/>rule (GKE): 22"]
        a_kas["main-kas address (Terraform)<br/>rule (GKE): 8150"]
        p_http["main-http pods"]
        p_ssh["main-ssh pods"]
        p_kas["main-kas pods"]
    end

    spec -->|"80, 443"| hr
    hr --> a_http
    spec -->|"22"| a_ssh
    kas -->|"8150"| a_kas
    a_http --> p_http
    a_ssh --> p_ssh
    a_kas --> p_kas

    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class p_http,p_ssh,p_kas new
```

### HTTP on `gitlab.com`

A rule in the http-router sends a share of requests to the pods, with
`cf.resolveOverride` pointing the origin fetch at a hostname for the new
address.

- **Split by share only.** Both fleets render the same frontends and
  backends, so a split by path would move requests to the same backends
  through a different HAProxy and show nothing a percentage does not.
- **Hostname in the request's zone.** `resolveOverride` only applies
  when the override hostname is in the same zone as the request,
  so it is `haproxy-<release>-gke.staging.gitlab.com` in `gstg` and
  `haproxy-<release>-gke.gitlab.com` in `gprd`: a proxied A record for
  the new address, managed in config-mgmt with the zone's other records.
  Authenticated origin pulls are on for these two zones and not for
  `gitlab.net`, which rules that zone out for the origin names. Per
  environment the name needs: the proxied record, the name in the zone's
  edge certificate pack, a cert-manager issuer in the cluster with a
  Cloudflare token that covers the zone, and the Vault role binding for
  the release.
- **TLS unchanged.** `Host` and SNI remain `gitlab.com`, so the pods
  answer with the `gitlab.com` certificate already on the 443 bind, and
  the zone's authenticated origin pulls supply the client certificate
  that `verify required` expects.
- **Controlled by a flag.** The hostname is a Flagship flag value, and
  the share is the flag's percentage rollout, which Flagship evaluates
  per request
  ([http-router!1342](https://gitlab.com/gitlab-org/cells/http-router/-/merge_requests/1342)).
  On `gstg`, `resolveOverride` redirects the origin
  connection of a Spectrum `https` hostname as intended.
- **Origin rules are overridden too.** `cf.resolveOverride` wins over
  a Cloudflare origin rule's DNS override, so a path an origin rule
  sends elsewhere (`/assets/` to a bucket) would be sent to the pods
  instead and fail. The router has a per-host path exclusion list for those
  paths, filled from the zone's origin rules before the share grows.
- **Cleanup.** Once Spectrum's 443 origin has moved, the rule is
  removed. The certificate for the origin hostname on the pods is
  removed before the WAF rule and the record for that hostname.

### ssh, kas, and the Spectrum ports

The new release's address is added to each Spectrum app's origin
list, one port at a time: 22 and 8150 first, then 80 and 443 once the
router has moved HTTP.

- **A two-entry list is a half step.** Spectrum spreads new connections
  across all `origin_direct` entries, with no weights and no health
  check. `[vm, gke]` is half of new connections, `[gke]` all of them,
  and removing the entry again is the rollback. This is the only
  gradual step available on 22 and 8150, where the router cannot help.
- **Failures during the half step.** A dead pod side fails its share of new
  connections until the entry is removed.
- **Applied by hand, then recorded.** The change is made with
  `glsh cloudflare-spectrum-origin`, since the dashboard form accepts one
  origin and drops the others. `port_ip_override` in config-mgmt is
  updated once the port is stable. A plan does not reliably show an
  origin list that was changed by hand. The procedure is in the
  [HAProxy runbook](https://runbooks.gitlab.com/haproxy/haproxy/#moving-a-spectrum-origin).
- **Existing connections do not move.** A step changes where new
  connections go. Long-lived sessions, kas gRPC streams in particular,
  remain on the VMs until they reconnect, so request share lags
  connection share.

### Pages and registry IPv4

The address cannot change: the registry address is in the GitLab.com
documentation for customer allowlists, custom-domain A records point at
the pages address, and neither hostname is behind Cloudflare in `gprd`.
It is handed over per port by retargeting the forwarding rule.

1. The release's Service is the target-pool kind, with the published
   address as an `externalIP` and no address of its own. GKE builds a
   target pool of the nodes with pods, and the nodes accept traffic for
   the address.
1. A firewall rule allows the release's ports to the nodes for that
   address.
1. Port by port, the VM module's forwarding rule is pointed at GKE's
   pool through a `target_pool_override`, applied by Terraform. Each
   flip is 20 to 30 seconds without a served request on that port, in
   either direction, and cuts established connections through the
   address.
1. Once every port is on the pods and proven, the Service takes over
   the address (`loadBalancerIP` on the target-pool Service), GKE
   creates its own forwarding rules for it, and Terraform removes ours
   along with the pools and health checks. One more interruption at a
   chosen time, 10 to 37 seconds in `gstg` and 60 to 90 in `gprd`,
   IPv6 unaffected. The `externalIPs` entry and the handover firewall
   rule are removed after that.

The Terraform module instances for pages and registry remain as owners
of the published address, the DNS records, and the IPv6 load balancer.

Pages IPv4: the Terraform rules retargeted per port from the VM pool to
GKE's pool, then the final step onto GKE's own rules. Registry is the
same:

```mermaid
graph TB
    clients["clients<br/>custom-domain DNS, docker"]

    subgraph gcp ["GCP"]
        addr["published address (Terraform)"]
        rules["rules 80, 443 (Terraform)"]
        rules_gke["rules 80, 443 (GKE)"]
        pool_vm["target pool (Terraform)"]
        pool_gke["target pool (GKE)<br/>nodes with pods"]
        vms["haproxy-pages VMs"]
        pods["pages pods<br/>externalIP: published address"]
    end

    clients --> addr
    addr --> rules
    addr -.->|"final step"| rules_gke
    rules -->|"before, per port"| pool_vm --> vms
    rules -.->|"after, per port"| pool_gke --> pods
    rules_gke -.-> pods

    classDef old fill:#ffcdd2,stroke:#b71c1c,color:#4a0d0d
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class vms old
    class pods new
```

### Pages and registry IPv6

Pages, and registry in `gstg`, also have an IPv6 address, on a global
TCP proxy load balancer whose backend service points at the VM
instance groups. The `gprd` registry has no IPv6 address.
A backend service cannot have instance groups and NEGs as backends at
once, so the switch is per port, all or nothing: one Terraform apply
replaces the backends with the pods' zonal NEGs (from the
`cloud.google.com/neg` annotation on the Service). New connections are
on the pods before the old backends have finished draining, and a
firewall rule for Google's front-end ranges allows the health checks to
the nodes. IPv6 is about 19 percent of the pages HTTPS connections in
`gprd`.

With both, each address moves in two Terraform changes, and the fleet
can be decommissioned once both have been applied. A later move between
GKE clusters is gradual on IPv6, since the backend service accepts NEGs
from both clusters at once, and a pool switch per forwarding rule on
IPv4 as before.

Pages IPv6, with the backend service switched from the VM instance
groups to the pods' NEGs. Registry is the same:

```mermaid
graph TB
    clients["IPv6 clients"]

    subgraph gcp ["GCP"]
        addr6["IPv6 address (Terraform)"]
        proxy["TCP proxy LB (Terraform)<br/>rules 80, 443"]
        bs["backend service (Terraform)"]
        ig["VM instance groups"]
        neg["zonal NEGs (GKE)<br/>one per zone"]
        vms["haproxy VMs"]
        pods["pods"]
    end

    clients --> addr6 --> proxy --> bs
    bs -->|"before"| ig --> vms
    bs -.->|"after"| neg --> pods

    classDef old fill:#ffcdd2,stroke:#b71c1c,color:#4a0d0d
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class vms old
    class pods new
```

### Internal gateway

The clients are inside the network and resolve
`internal-gateway.gprd.gitlab.net`. The VM side is an internal load
balancer on an ephemeral address, so there is no forwarding rule to
retarget. The VM load balancer forwards 22, 80, 443, and 11443, and
only 11443 has traffic, so the release serves 11443. The `main-internal-http` release has a reserved
internal address, which is added next to the VM ILB's address in the A
records, then alone once the VM address is removed. Each resolver picks one,
so the first step is about half the clients and rollback is removing
the record again, with a TTL of 300 seconds each way. The internal
gateway is moved after the public ports of `main`.

The internal gateway during the move, with both records in DNS:

```mermaid
graph TB
    clients["clients inside the network<br/>Gitaly, cert-check"]
    dns["DNS internal-gateway.gprd.gitlab.net<br/>two A records, TTL 300"]

    subgraph gcp ["GCP"]
        ilb_vm["internal LB (Terraform)<br/>ephemeral address, 11443"]
        ilb_gke["internal LB (GKE)<br/>reserved address, 11443"]
        vms["haproxy-main VMs"]
        pods["main-internal-http pods"]
    end

    clients --> dns
    dns -->|"about half"| ilb_vm
    dns -->|"about half"| ilb_gke
    ilb_vm --> vms
    ilb_gke --> pods

    classDef old fill:#ffcdd2,stroke:#b71c1c,color:#4a0d0d
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class vms old
    class pods new
```

### Relay over Private Service Connect

The runner managers in the ci project reach kas for Relay through a
PSC service attachment on an internal load balancer in front of the
`haproxy-main` VMs. The `main-internal-kas` release has its own
internal load balancer with nothing attached yet. An attachment's
target is immutable, so the move is a second attachment on the
release's forwarding rule, new consumer endpoints in the ci project,
the runner managers switched to the new endpoint, then the VM
attachment and load balancer removed. Rollback is switching the
runner managers back while both attachments exist. This is the same in
`gstg` and `gprd`, and it is the last entry point to move in `gstg`.
The runner managers need a restart to reconnect through the new
endpoint.

### ci-gateway

The pod load balancer has a second name,
`us-east1-gke.ci-gateway.int.<env>.gitlab.net`, and each runner shard's
gateway URL is changed to it, one shard at a time. Once every shard is
on the pods, the old name `us-east1.ci-gateway.int.<env>.gitlab.net`
points at the pod load balancer too. How the pods have an interface in
the `ci-gateway` VPC is [ADR 007](007_ci_network_placement.md).

## Consequences

- Terraform references GKE-created resources in three places. The
  pages and registry IPv4 forwarding rules point at GKE's target pools
  during the handover, and the pool name derives from the Service, so
  a Service recreated during the handover needs the override updated.
  The pages and registry IPv6 backend services point at the pods' NEGs
  for good. The PSC
  attachment for `main-internal-kas`
  ([ADR 003](003_release_topology.md)) points at the Service's
  forwarding rule for good once Relay has been moved. Everywhere else
  the two sides share nothing, so there is no `ignore_changes` and no paused ArgoCD sync.
- The http-router's upstream fetch has a flag-driven `resolveOverride`
  for the legacy cell. The dns-record module needs no change.
- No fallback when the pod origin fails: that share of requests fails
  until the flag changes, and rollback time is flag propagation
  time. A retry without the override would hide a
  pod outage at small shares, so there is none.
- Splitting per request is safe on the HAProxy side. Two mechanisms could
  break if a client's requests alternate between VMs and pods: the
  `websockets` backend's session cookie, which pins a client to a
  server, and the canary routing. The cookie contains a server name, and
  the VMs and the pods have the same server names in that backend, so
  the cookie is valid on both. Canary routing is decided per request
  from cookies, with the same rules on both sides.
- The http-router's Cloudflare Worker logs are sampled at 1 percent in
  `gprd`. The HAProxy logs in BigQuery are unsampled, which is why the
  rollout is monitored from those.
- The origin hostname is a public DNS record, so anyone can send
  requests to `https://haproxy-main-http-gke.gitlab.com/` directly. The
  pods would serve them as `gitlab.com`, but the WAF rules and rate
  limits that match on the `gitlab.com` hostname would not apply. A
  WAF rule blocks every request whose `Host` header is the origin
  hostname. Router traffic is unaffected, since `resolveOverride`
  changes the address the request is sent to and the `Host` header
  remains `gitlab.com`.
- `externalIPs` on a Service is denied by default on GKE because of
  CVE-2020-8554. Allowing it is a control-plane update of about 25
  minutes on the `gprd` cluster, done ahead of the first handover and
  turned off again once no Service on the cluster lists an
  `externalIP`.
- Backends that allowlist the HAProxy VM subnets in a firewall rule or
  a NetworkPolicy need the cluster's pod range added. Before the first
  release on a cluster, those rules are found in config-mgmt,
  argocd/apps, and k8s-workloads by the subnet names and addresses,
  and the backend status on the pods is compared with the VMs before
  any traffic is moved.
- The VM fleet runs at full capacity until it is decommissioned, so
  that rollback is always possible.
- HAProxy cannot count connections that never arrive, so its metrics
  and SLIs do not show an interruption at the load balancer. A switch
  is watched from the client side as well.

## Alternatives considered

### Retargeting the forwarding rules for the Spectrum ports too

Do for the `main` address what is done for pages and registry: repoint
each port's forwarding rule from the VM target pool to GKE's target pool. It would
work. Rejected because Terraform and GKE should not manage the same
objects where that can be avoided, and here it can: nothing requires
the `main` address to be the same after the migration, only Cloudflare
connects to it, and changing the Spectrum origin is a switch per port
as well. Pages and registry are the exception because their addresses
cannot change.

### Handing the address over in one step

Point the Service at the published address, delete the Terraform
forwarding rules, and let GKE create its own. Rejected as the way to
move traffic: all ports move at once, the address is unreachable for
10 to 40 seconds while GKE binds it and the health checks come up, and
rollback means recreating the Terraform rules, which takes minutes. It
is the last step of the IPv4 handover instead, once every port is on
the pods and the retargeting has shown they work.

### Pods on the host network behind the existing load balancer

Run the pods with `hostNetwork` and add the GKE node instance groups to
the existing load balancer next to the VM instance groups. No
interruption, and the move is gradual per node. Rejected because
`hostNetwork` pods bind the node's ports, so one pod per node, no
Service, no network policy, and the node drain and upgrade behaviour of
a plain Deployment no longer applies. The releases are plain
Deployments behind `LoadBalancer` Services on purpose, and a second
variant of the chart for two fleets would undo that.

### Socket Workers for ssh

Cloudflare's
[inbound TCP connections to Workers](https://blog.cloudflare.com/grpc-workers/),
in private beta, together with the outbound
[`connect()` API](https://developers.cloudflare.com/workers/runtime-apis/tcp-sockets/),
would give ssh and kas the same per-connection split that the
http-router gives HTTP. Rejected: a beta feature in the
ssh path, and it would need the client address passed to the Worker for
the PROXY protocol header, egress from Cloudflare's published ranges,
and connections that last longer than the Worker isolate. Worth a look if a
programmable TCP ingress is wanted later.

### Weighted handoff through the VMs

Add the pods' load balancer as a server in each backend on the VMs and
raise its weight through the agent. This was the proposal in the
tracking issue. It works for every protocol, per service, with instant
rollback and no Cloudflare or GCP change. Rejected for two reasons.
It puts HAProxy in front of HAProxy, so every request makes an extra
hop, both fleets run at full capacity throughout, and the topology is
one that has not been run or debugged. And it moves the risk to the end
instead of spreading it: the VMs terminate TLS, verify the origin-pull
certificate, and read the PROXY protocol header before forwarding, so
those parts of the pod config see no traffic until the final switch,
when every part that has not seen traffic is hit at once. The direct switches exercise
the whole pod config from the first connection.

### Spectrum origin list for HTTP as well

The two-entry origin list used for 22 and 8150 would work for 443 too.
Rejected because it is a half split of new connections with no weights
and no health check, and the http-router gives HTTP a per-request share
with a rollback that is a flag change.

### Same-address mix of VMs and pods in one GCP load balancer

Put VMs and pods behind the same load balancer and move the weight
between them. Rejected because GCP has no load balancer that does this:
target pools accept VMs only, a backend service accepts instance groups
or NEGs but not both, and GKE creates its own backend service rather
than joining an existing one. Making it work would mean `hostNetwork`
pods (above) or a controller of our own that maintains a NEG of VMs and
nodes, weeks of work for a state that ends when the VMs are
decommissioned.

### Cloudflare Load Balancer, Workers routing code, DNS for registry

Three more ways to split traffic. A Cloudflare Load Balancer as the
Spectrum origin: rejected because it means adopting and paying for a
product for a few weeks of use, when the Spectrum origin list does the
same split. New routing code in a Worker: rejected because it puts new
logic in the path of every gitlab.com request, where the http-router
flag is a small change to a Worker that already runs. Moving
`registry.gitlab.com` or `*.gitlab.io` to a new address through DNS:
rejected because customers allowlist those addresses and point their
own records at them, and DNS round robin with resolver caches is slower
to apply and to roll back than any of the mechanisms above.

### A new hostname for the internal gateway

Give the `main-internal-http` release its own hostname and point the
clients at it one at a time, instead of adding its address to the
existing record. The move is then per client rather than per resolver,
and rollback is that client's config. Rejected: the clients are owned
by several teams, the full list is not known, and the existing name is
in certificates and firewall rules. A second A record moves every
client without touching any of them.

## References

- [GKE LoadBalancer Services: target pools and backend services](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/service-load-balancer)
- [Private Service Connect](https://docs.cloud.google.com/vpc/docs/private-service-connect)

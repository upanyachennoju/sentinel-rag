---
title: "GitLab Omnibus-Adjacent Kubernetes ADR 007: Support only Kubernetes clusters external to the Omnibus host"
description: "Decision to support only Kubernetes clusters that run outside Omnibus hosts, and to reduce Omnibus automation for advanced components to its own side of each connection: settings, secrets, and an NGINX component proxy."
owning-stage: "~devops::gitlab delivery"
toc_hide: true
---

This ADR supersedes the `oak` configuration model of
[ADR-003: Omnibus is agnostic to Kubernetes service exposure](003_omnibus_agnostic_k8s_service_exposure.md),
the Helm values generation parts of
[ADR-004: Multi-node Omnibus support in OAK](004_multi_node_omnibus_support.md),
and the colocated architecture described in the [OAK design document](../_index.md).

## Context

The OAK Beta was designed around a lightweight Kubernetes distribution running on the same host
as a single-node Omnibus instance (a _colocated_ cluster). To make that setup work, the `oak`
cookbook in Omnibus does three things:

1. **Helm values generation.** It writes `/etc/gitlab/openbao-helm-values.yaml` for the
   OpenBao chart.
1. **NGINX binding to the cluster network.** It adds `oak['network_address']`, the address of
   the Omnibus host as the cluster sees it, to the NGINX listen addresses, so pods can reach
   GitLab on that address. The same address is used as the PostgreSQL host in the generated
   Helm values.
1. **A per-component NGINX reverse proxy.** It renders an NGINX server block that terminates TLS
   for the component's external URL and forwards traffic into the cluster (today, for OpenBao).

The colocated topology has proven to be the wrong default:

- **Resource contention.** Omnibus and the Kubernetes cluster compete for CPU, memory, and disk
  I/O on one host. Sizing guidance has to add both together, and a noisy workload on either side
  degrades the other.
- **Host-level conflicts.** Many small distributions install load balancers that bind to ports 80
  and 443, which Omnibus NGINX already uses. Users must disable them, and NGINX needs extra
  listen-address handling to route requests by server name.
- **Network exposure.** PostgreSQL, Redis, and NGINX must listen on the network shared with the
  cluster, which exposes them to every pod scheduled there.
- **It doesn't lead anywhere.** OAK is a transitional architecture whose path leads to cloud-native
  GitLab. A cluster that shares a host with Omnibus has to be rebuilt elsewhere before that
  migration, while a separate cluster can grow with the customer.
- **The expected setups already run the cluster separately.** For multi-node Omnibus, the
  [ADR-004 review](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/19272#note_3244679306)
  concluded that the cluster should not share a node with Rails, and should stay isolated on its
  own node or on a managed service, because colocating it reintroduces the noisy neighbor that
  multi-node avoids. Managed Kubernetes services run on separate infrastructure by definition,
  and the
  [external cluster setup for OpenBao](https://docs.gitlab.com/administration/secrets_manager/linux_package_integration/)
  uses none of the three automations above.

Once the cluster runs on separate infrastructure, none of the three automations justifies its
current form.

### Helm values generation

The generated OpenBao values file is filled from four inputs:

| Value | Source | Unique to Omnibus? |
|---|---|---|
| Network address | Typed by the user in `gitlab.rb` (`oak['network_address']`) | No |
| PostgreSQL port | `postgresql['port']` | No, and irrelevant with an external database |
| GitLab URL (OIDC issuer) | `external_url` | No, and the OIDC discovery endpoint is public |
| OpenBao external URL | Typed by the user in `gitlab.rb` | No |

The database name and user are hardcoded and the password is created by hand. When the database
is not the Omnibus-managed PostgreSQL, the PostgreSQL host the template fills in (the network
address) is wrong.

The facts that are unique to Omnibus are its generated secrets (`gitlab-secrets.json`) and its
installed version. The values file uses neither. On multi-node installations, no single node has
the full picture either, so the "Rails node is authoritative" rule from ADR-004 doesn't hold for
every component.

Configuring a Kubernetes workload belongs with the tooling that manages the cluster: today, the
chart and its documentation. Users enter the same facts once, in the place where they are
consumed. The secrets that Omnibus does own are handled on the Omnibus side (Decision 4), not
through generated values.

### NGINX binding to `oak['network_address']`

`oak['network_address']` is the address of the Omnibus host as the cluster sees it. It doesn't
require a colocated cluster, but it has no remaining consumers once Helm values generation is
removed and advanced components don't use the Omnibus-managed PostgreSQL
([ADR-008](008_no_omnibus_managed_data_stores.md)):

- The default `nginx['listen_addresses']` is `['*']`, so NGINX already listens on that address.
  The OAK code only adds it when an operator has narrowed the listen addresses, and
  `nginx['listen_addresses']` covers that case directly.
- Pods reach GitLab over the private network by using that address, or by resolving the
  `external_url` hostname to it with private DNS. Neither needs an Omnibus setting.

### Per-component NGINX reverse proxy

The proxy forwards to an `internal_url`, which can be any address that NGINX can reach, so it
could also work with an external cluster on a shared network. In practice:

- **It's tied to the `oak` namespace and to one component.** Only OpenBao has the proxy, and the
  [OpenBao documentation](https://docs.gitlab.com/administration/secrets_manager/linux_package_integration/)
  uses it only for the colocated setup. Each new component would need its own settings and
  template under `oak`.
- **It covers only clients that reach a component directly.** Rails and Sidekiq call the
  component over the private network, so the cluster must make it reachable from the GitLab
  hosts anyway. The proxy serves clients outside GitLab, such as runners fetching secrets from
  OpenBao.

The need behind the proxy remains, and is expected to grow as more advanced components reach
Beta or GA:

- **The cluster can't be assumed to be reachable from outside, or to run a functional Gateway or
  Ingress controller.** In the
  [Early Self-Managed Advanced](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/#early-self-managed-advanced-sma)
  stage of the self-managed segmentation design, all inbound, web-based traffic comes through
  Foundation.
- **DNS, TLS, and network policy are where customers feel the friction.** A separate public entry
  point for the cluster means another hostname, another certificate, and more firewall rules.
- **Custom server blocks don't scale.** Omnibus documents
  [custom server blocks](https://docs.gitlab.com/omnibus/settings/nginx/#insert-custom-settings-into-the-nginx-configuration)
  for reverse proxying to any backend application, but relying on them leaves customers to write
  and maintain NGINX configuration that grows with every component.

Omnibus NGINX is configured by Omnibus, so forwarding traffic through it to a component is on the
Omnibus side of the connection, like the settings and secrets of the services that call the
component. Exposing the component inside the cluster stays with the cluster.

## Decision

1. **OAK supports only Kubernetes clusters that run outside the Omnibus hosts.** Running the
   cluster on a host that also runs Omnibus services is not supported, documented, or tested.
   Omnibus does not detect or block it.
1. **Omnibus does not generate Helm values** or any other Kubernetes configuration for advanced
   components. Users write chart values against the chart documentation.
1. **Omnibus NGINX does not bind to cluster networks, and the per-component proxy under `oak` is
   removed.**
   - The cluster exposes advanced components to the GitLab hosts on an address they can reach,
     such as a NodePort, a LoadBalancer IP, or a Gateway or Ingress if the cluster has one.
   - Clients outside GitLab, such as runners, reach a component either directly through the
     cluster, or through the Omnibus NGINX component proxy (Decision 4) when the GitLab host must
     be the only public entry point.
1. **Omnibus takes care of its own side of each connection to an advanced component.** It doesn't
   configure the cluster or host a component's own data. For each component, Omnibus provides:
   - **Settings** in the namespace of the consuming service, as it already does for external
     services. For example, `gitlab_rails['openbao']`, or `gitlab_rails['orbit_enabled']`,
     `gitlab_rails['orbit_grpc_endpoint']`, and `gitlab_rails['orbit_secret']`.
   - **Secrets.** As with other external services, a shared secret is a setting on each side, and
     Omnibus generates, validates and stores in `gitlab-secrets.json` only the secrets it owns,
     such as `gitlab_rails['orbit_secret']`. As a convenience, a `gitlab-ctl` command can export
     and import the specific secret values shared between Omnibus and a component, in a form that
     can be applied as a Kubernetes Secret. It works in both directions: Omnibus secrets that a
     component needs, and secrets owned by a component that Omnibus services need. It handles
     secret values only, not configuration, and never exports the whole `gitlab-secrets.json`. It
     also covers services that Omnibus ships today, such as KAS or Pages, if they move to a
     cluster later.
   - **An NGINX component proxy** for clients outside GitLab that reach a component through the
     GitLab host. Each component gets an entry under the existing `nginx` settings, and shared
     defaults keep most entries to a hostname and its upstreams:

     ```ruby
     nginx['component_proxy_defaults'] = {
       'protocol'         => 'https',   # http | https | grpc | grpcs
       'upstream_ca_file' => '/etc/gitlab/trusted-certs/cluster-ca.crt',
     }

     nginx['component_proxy']['openbao'] = {
       'external_url' => 'https://openbao.gitlab.example.com',
       'upstreams'    => ['10.0.1.10:30200', '10.0.1.11:30200'],
     }
     ```

     - Upstreams can be a NodePort, a LoadBalancer IP, or a Gateway if the cluster has one. The
       proxy doesn't assume the cluster has a Gateway or Ingress controller.
     - TLS everywhere: NGINX terminates TLS with the GitLab certificate, or adds the hostname to
       the Let's Encrypt certificate, and re-encrypts to the upstream, verifying its certificate by
       default.
     - The defaults suit components: a large body limit, request buffering off, and long
       timeouts. An entry can override the defaults, such as `upstream_server_name`,
       `client_max_body_size`, or `proxy_read_timeout`, only from a fixed list of keys. There is
       no free-form NGINX snippet: `reconfigure` rejects keys that aren't on the list, and adding
       one needs an Omnibus merge request with a reason. Routing details stay with the component,
       and a component that needs more than the list offers should go through the cluster ingress
       instead.
     - TLS passthrough by SNI is out of scope. The Omnibus NGINX build doesn't include the
       `stream` modules, so adding it would be a separate change.
   - **Its side of internal traffic** between the GitLab services and components, in both
     directions: Rails and Sidekiq calling a component, and a component calling the GitLab API or
     an Omnibus service. How each connection is made depends on how the charts expose components
     on the private network, and is worked out as components need it.

   Omnibus builds each of these when the first component needs it, so its details are shaped by
   how that component is used. Exact command and setting names are confirmed during
   implementation.
1. **The `oak` configuration namespace is deprecated and then removed.** The deprecation notice
   ships in the first release after this ADR is accepted. Removal happens in the first required
   upgrade stop at least three months after that release. OAK is a
   [Beta feature](https://docs.gitlab.com/policy/development_stages_support/#beta), so it can be
   removed outside a major release. With a GitLab 19.7 announcement, removal lands in 19.11.

## Consequences

- Users of the colocated setup must move the cluster to separate infrastructure before the
  removal release, replace `oak['components']['openbao']` with `gitlab_rails['openbao']`, write
  their own chart values, and expose OpenBao through the cluster or route it through the Omnibus
  NGINX component proxy (Decision 4).
- Until removal, `gitlab-ctl reconfigure` prints a deprecation warning for any `oak[...]` setting
  in `gitlab.rb`. After removal, reconfigure fails if `oak[...]` settings remain, like any other
  removed Omnibus setting.
- The deprecation notice asks users who rely on the OpenBao proxy to give feedback in
  [omnibus-gitlab#10150](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/10150). The
  feedback shapes the Omnibus side: if users rely on the OpenBao proxy, OpenBao is the first
  component to get an `nginx['component_proxy']` entry, before the `oak` namespace is removed.
- The [Early Self-Managed Advanced](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/#early-self-managed-advanced-sma)
  traffic model stays supported: the component proxy lets all inbound traffic for advanced
  components go through Foundation. Exposing a component directly from the cluster is also
  supported.
- This direction doesn't depend on Bridge
  ([gitlab-operator#2308](https://gitlab.com/gitlab-org/cloud-native/gitlab-operator/-/work_items/2308))
  for 20.0 GA. Omnibus covers its side with settings, secrets, and the component proxy, and the
  component and chart documentation covers the cluster side. Bridge can automate parts of the
  cluster-side setup later, as an improvement.
- Running two separate installations always has some friction. The team revisits this split,
  and what Omnibus automates, based on feedback from the first customers who run an advanced
  component on OAK.
- The removal deletes the `oak` cookbook, the NGINX `oak['network_address']` binding, the OAK
  BATS tests and the `OAK:smoke-test` CI job.
- The [OAK component integration guide](https://gitlab.com/gitlab-org/omnibus-gitlab/-/blob/master/doc/development/oak_component_integration.md)
  is reduced to the Omnibus-side settings, secrets, and component proxy, following the Orbit
  pattern.
- Traffic between the cluster and Omnibus always crosses hosts. Omnibus takes care of its side of
  that traffic in both directions, with the details worked out as components need it. Each
  component must encrypt it, and its documentation must describe how. If a component needs
  Omnibus to terminate mutual TLS for traffic from the cluster, that is decided for the component,
  not by this ADR.
- [ADR-001](001_dont_package_or_bless_kubernetes_distros.md) still holds: GitLab does not
  package or recommend a Kubernetes distribution. Without colocation, the lightweight
  distributions validated during discovery have no special status.
- Data stores for advanced components are covered by
  [ADR-008](008_no_omnibus_managed_data_stores.md).

## Alternatives considered

- **Keep colocated clusters as a supported setup.** Rejected for the reasons in
  [Context](#context). It keeps the most fragile topology supported, and it needs the most
  Omnibus code.
- **Keep the per-component proxy under `oak`.** Rejected in favor of the `nginx['component_proxy']`
  settings. The current proxy is specific to OpenBao and the `oak` namespace, and each new
  component would need its own settings and template.
- **A separate cookbook per component, following the `<service>['nginx']` pattern** used by
  services that Omnibus runs, such as `gitlab_kas['nginx']`. Rejected because Omnibus doesn't run
  advanced components, and each new component would need a new cookbook.
- **A single generic forward to a cluster Gateway**, with one upstream and a list of hostnames.
  Rejected because it assumes the cluster runs a functional Gateway or Ingress controller, and
  because components need different upstreams and some need their own settings.
- **Leave the proxy to custom server blocks.** Rejected because it shifts NGINX configuration that
  grows with each component onto customers, and Omnibus NGINX is on the Omnibus side of the
  connection.
- **Require a cluster ingress from day one, and leave component exposure to the cluster.** This
  would keep routing knowledge in one place, the component charts, and prepare customers for
  cloud-native GitLab, where they need cluster ingress anyway. Rejected because it can't assume
  a Gateway or Ingress controller, adds DNS, TLS, and firewall work for customers who want the
  GitLab host as their only entry point, and drops the Early Self-Managed Advanced traffic model.
  Bridge doesn't change this: it runs against the cluster and doesn't configure Omnibus NGINX.
- **Keep Helm values generation for external clusters.** Rejected because Omnibus contributes no
  information to it that the user doesn't type in themselves, and some of what it does fill in is
  wrong once the database is not the Omnibus-managed PostgreSQL.

## References

1. [omnibus-gitlab#10150: Reduce OAK scope: deprecate Helm values generation and NGINX wiring for add-ons](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/10150)
1. [gitlab-operator#2308: Bridge for mixed environments](https://gitlab.com/gitlab-org/cloud-native/gitlab-operator/-/work_items/2308)
1. [Install OpenBao for a Linux package deployment of GitLab](https://docs.gitlab.com/administration/secrets_manager/linux_package_integration/)
1. [ADR-003: Omnibus is agnostic to Kubernetes service exposure](003_omnibus_agnostic_k8s_service_exposure.md)
1. [ADR-004: Multi-node Omnibus support in OAK](004_multi_node_omnibus_support.md)
1. [ADR-008: Omnibus does not manage data stores for advanced components](008_no_omnibus_managed_data_stores.md)

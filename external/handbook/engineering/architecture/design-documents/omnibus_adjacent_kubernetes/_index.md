---
title: Omnibus-Adjacent Kubernetes
status: proposed
creation-date: "2026-02-09"
authors: [ "@Alexand" ]
coaches: [ "@WarheadsSE" ]
dris: [ "@Alexand", "cjwilburn", "@mbruemmer", "@mbursi" ]
owning-stage: "~devops::gitlab delivery"
participating-stages: []
# Hides this page in the left sidebar. Recommended so we don't pollute it.
toc_hide: true
---

<!--
Document statuses you can use:

- "proposed"
- "accepted"
- "ongoing"
- "implemented"
- "postponed"
- "rejected"

-->

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

Omnibus-Adjacent Kubernetes (OAK) is a transitional architecture designed to bridge the gap between traditional Omnibus GitLab deployments and cloud-native GitLab. It enables self-managed customers to run GitLab Omnibus alongside a Kubernetes cluster that runs on separate infrastructure, allowing them to leverage cloud-native components (such as OpenBao for secrets management) without requiring a full cloud-native deployment.

This design document started from the findings of our discovery phase, where we successfully validated that three lightweight Kubernetes distributions—k3s, k0s, and microk8s—can be integrated with Omnibus GitLab on a single node. We demonstrated end-to-end functionality by deploying OpenBao (a secrets management solution) on Kubernetes and integrating it with Omnibus GitLab's secrets manager feature.

OAK serves as a stepping stone for the [Segmentation proposal](../selfmanaged_segmentation/_index.md), enabling Early Self-Managed customers to adopt advanced features that require cloud-native components while maintaining the operational simplicity of Omnibus.
It also supports the default of building new features as modular services, delivered to every deployment target through the [Theseus platform](/handbook/engineering/architecture/design-documents/theseus_platform_vision/).

**Note:** [ADR-007](decisions/007_external_kubernetes_clusters_only.md) replaced the colocated
architecture that the discovery phase validated. OAK supports only Kubernetes clusters that run
outside the Omnibus hosts. Omnibus doesn't generate Helm values or bind NGINX to the cluster
network, and takes care only of its own side of each connection to an advanced component:
settings, secrets, an NGINX component proxy, and its side of internal traffic.
[ADR-008](decisions/008_no_omnibus_managed_data_stores.md) moves the data stores of advanced
components out of Omnibus. This document reflects both decisions.

## Motivation

### Problem Statement

GitLab's product roadmap includes advanced features (such as native secrets management) that are architected for cloud-native deployments. However, many self-managed customers are not ready to migrate to a full cloud-native setup due to operational complexity, cost, or infrastructure constraints. This creates a gap where customers cannot access these advanced features without a complete architectural overhaul.

Additionally, the Segmentation proposal requires a transitional offering for Early Self-Managed Advanced component tier customers. OAK provides this transition path by allowing customers to run Omnibus alongside a Kubernetes cluster, enabling them to adopt cloud-native components incrementally.

### Goals

- **Enable advanced features for self-managed customers**: Allow customers to use cloud-native GitLab features (like secrets management) without requiring a full cloud-native deployment.
- **Provide a clear transition path**: Establish OAK as a stepping stone toward eventual cloud-native adoption, reducing friction for customers considering migration. Omnibus core components could also run in OAK before a final migration to a cloud provider.
- **Establish operational patterns**: Document proven patterns for service interconnection, network configuration, and deployment procedures that can guide future implementations.
- **Support Segmentation proposal**: Enable the Early Self-Managed Advanced tier offering by providing a viable deployment architecture for Omnibus users that don't want to do a full cloud-native deployment.

## Decisions

- [ADR-001: Don't package or bless any kubernetes distributions](./decisions/001_dont_package_or_bless_kubernetes_distros.md)
- [ADR-002: OAK Testing and Integration Ownership](./decisions/002_oak_testing_and_integration_ownership.md)
- [ADR-003: Omnibus is agnostic to Kubernetes service exposure](./decisions/003_omnibus_agnostic_k8s_service_exposure.md)
- [ADR-004: Multi-node Omnibus support in OAK](decisions/004_multi_node_omnibus_support.md)
- [ADR-005: Zero-Downtime Upgrades](decisions/005_zero_downtime_upgrades.md)
- [ADR-006: No automated database preparation for OAK components](decisions/006_no_automated_database_preparation.md)
- [ADR-007: Support only Kubernetes clusters external to the Omnibus host](decisions/007_external_kubernetes_clusters_only.md)
- [ADR-008: Omnibus does not manage data stores for advanced components](decisions/008_no_omnibus_managed_data_stores.md)

## Proposal

### Architecture Overview

OAK consists of the following components:

1. **Omnibus GitLab**: Running on one or more hosts, providing the core GitLab application, PostgreSQL, Redis, and other services.
2. **Kubernetes cluster**: Running on separate infrastructure, such as its own nodes or a managed Kubernetes service, providing a container orchestration platform for cloud-native components. Running the cluster on an Omnibus host is not supported ([ADR-007](decisions/007_external_kubernetes_clusters_only.md)).
   - Deployed and operated by the user.
3. **Cloud-Native Components**: Services like OpenBao deployed on Kubernetes, integrated with Omnibus through well-defined APIs.
4. **External data stores**: Data stores for the cloud-native components, outside the Omnibus deployment ([ADR-008](decisions/008_no_omnibus_managed_data_stores.md)).
5. **Private network**: The Omnibus hosts and the cluster reach each other over a private network that the customer designs.

### Validated Kubernetes Distributions

Based on our discovery work, we have validated that 3 small kubernetes
distributions work for this purpose: `k0s`, `k3s`, and `microk8s`.

For more details on the finding for each for them, refer to the [OAK milestone 1 epic](https://gitlab.com/groups/gitlab-com/gl-infra/software-delivery/-/work_items/30).

Discovery validated these distributions on the same host as Omnibus. Since [ADR-007](decisions/007_external_kubernetes_clusters_only.md), they have no special status: any Kubernetes cluster that runs outside the Omnibus hosts works, and GitLab doesn't package or recommend a distribution ([ADR-001](decisions/001_dont_package_or_bless_kubernetes_distros.md)).

### Service Interconnection Pattern

Omnibus takes care of its own side of each connection to an advanced component, and the cluster takes care of the other ([ADR-007](decisions/007_external_kubernetes_clusters_only.md)):

1. **Data stores**: Advanced components use external data stores, not the Omnibus-managed PostgreSQL or Redis ([ADR-008](decisions/008_no_omnibus_managed_data_stores.md)).
2. **Service Access**: Omnibus is agnostic to how Kubernetes services are exposed. Users provide an address (IP, hostname, or `IP:port`) where the service is reachable from the Omnibus hosts, such as a NodePort, a LoadBalancer IP, or a Gateway. See [ADR-003](./decisions/003_omnibus_agnostic_k8s_service_exposure.md).
3. **Settings and secrets**: The Omnibus services that use a component are configured with settings in their own namespace, such as `gitlab_rails['openbao']`. Omnibus generates and stores only the secrets it owns, and can export or import the secret values shared with a component.
4. **NGINX component proxy**: When the GitLab host must be the only public entry point, Omnibus NGINX forwards outside clients, such as runners, to a component with `nginx['component_proxy']` settings.
5. **Authentication**: Services like OpenBao use OIDC/JWT authentication with GitLab as the identity provider.

### Network Security Model

- **The cluster doesn't need to be exposed externally**: The cluster can stay private, with the GitLab host as the single external entry point through the NGINX component proxy. Customers who prefer it can expose components directly from the cluster instead. OAK doesn't assume the cluster runs a Gateway or Ingress controller.
- **Traffic crosses hosts**: Traffic between the Omnibus hosts and the cluster crosses a network in both directions, so it must be encrypted. Omnibus services listen on the private network only where a component needs them, with tokens and firewall rules as each component documents.
- **No external Kubernetes API exposure**: The Kubernetes API server does not need to be exposed externally.
- **TLS**: The NGINX component proxy terminates TLS for outside clients, such as a runner talking to OpenBao, with the GitLab certificate or a hostname added to the [Let's Encrypt certificate](https://docs.gitlab.com/omnibus/settings/ssl). It re-encrypts traffic to the cluster and verifies the upstream certificate by default.

### Multi-Node Omnibus Support

OAK supports multi-node Omnibus deployments. Network configuration and service exposure are the customer's responsibility. The automation planned for the Beta phase, combined with existing Omnibus settings, covers what customers need to get up and running. Anything beyond that is out of scope — Omnibus only manages its own node and has no knowledge of or control over other nodes in the deployment.

Multi-node Omnibus deployments enable zero-downtime upgrades following existing Omnibus ZDU procedures. For details on ZDU strategy for OAK, see [ADR-005: Zero-Downtime Upgrades](decisions/005_zero_downtime_upgrades.md).

For detailed information on multi-node Omnibus support, see [ADR-004: Multi-node Omnibus support in OAK](decisions/004_multi_node_omnibus_support.md).

### Offline installations

OAK does not introduce new offline deployment requirements at the Omnibus level. [Offline](https://docs.gitlab.com/topics/offline/) Omnibus installations and offline Helm chart installations are already supported through existing mechanisms. Customers design their own network to allow Omnibus and advanced components to communicate, and no Omnibus-level changes are expected for this scenario.

### FIPS compliance

OAK does not introduce new FIPS compliance requirements at the Omnibus level. Omnibus already supports FIPS, no new components have been added to Omnibus as part of OAK, and advanced components deployed in the cluster, as well as the cluster itself, must independently satisfy FIPS requirements.

### Kubernetes tools distribution

OAK does not distribute or manage Kubernetes tools such as `helm` or `kubectl`. Customers are responsible for installing and managing these tools. Introducing tool distribution would move Omnibus into an orchestration role, which is outside its intended scope.

### Helm automation level

OAK does not automate Helm chart installation, and Omnibus does not generate Helm values ([ADR-007](decisions/007_external_kubernetes_clusters_only.md)). Customers install charts manually, writing values against the chart documentation. Automating `helm install` would expand Omnibus into an orchestration layer and create implicit support contracts for chart lifecycle management, both of which are outside its intended scope.

### Sizing guidance

OAK does not define separate sizing guidelines. Existing Omnibus sizing recommendations apply, and the Kubernetes cluster should meet the resource requirements of the advanced components being deployed. The cluster and the component data stores run on separate infrastructure, so they are sized separately from Omnibus.

### Monitoring & Logging

Monitoring and logging for OAK deployments are customer-managed through existing infrastructure patterns. No Omnibus-level changes are required.
Existing GitLab configurations and standard tooling provide sufficient flexibility for users to design solutions that fit their infrastructure.

**Monitoring**: Users can leverage existing `prometheus['scrape_configs']` in Omnibus to consolidate metrics from advanced components. Advanced components expose Prometheus-compatible metrics (for example, OpenBao exposes metrics at `/v1/sys/metrics`). Users can either expose metrics externally (NodePort, LoadBalancer) to scrape via `prometheus['scrape_configs']`, or use Kubernetes-native patterns (PodMonitor, Prometheus Operator).

**Logging**: GitLab already provides logging functionality. Users are responsible for configuring their log aggregation solution (choosing tools like Filebeat, Fluent Bit, ELK, Loki and others) based on their infrastructure needs. Both Omnibus logs and Kubernetes pod logs can be collected using standard shipper/agent patterns (such as DaemonSet for Kubernetes, agents on VMs for Omnibus).

## Beta Implementation Proposal

Based on discussions with the team, the following represents a proposed Beta implementation of OAK. This Beta phase focuses on establishing a minimal viable product that enables single-node customers to adopt advanced components while intentionally introducing some friction to encourage eventual migration to cloud-native architectures.

### Beta Goals

- **Enable advanced component adoption**: Allow single-node Omnibus customers to deploy and use advanced cloud-native components (such as OpenBao for secrets management).
- **Establish operational patterns**: Validate the service interconnection patterns and deployment workflows with real customers.
- **Gather customer feedback**: Understand customer pain points and preferences for automation levels.

### Beta Scope: What's Included

#### 1. Omnibus Automation

Omnibus takes care of **its own side of each connection** to an advanced component ([ADR-007](decisions/007_external_kubernetes_clusters_only.md)), and builds each piece when the first component needs it:

- **Settings** for the Omnibus services that use a component, in the namespace of that service, such as `gitlab_rails['openbao']` or `gitlab_rails['orbit_*']`.
- **Secrets**: Omnibus generates and stores the secrets it owns, and a `gitlab-ctl` command can export and import the secret values shared with a component.
- **NGINX component proxy**: `nginx['component_proxy']` entries forward outside clients through the GitLab host to a component in the cluster.
- **Its side of internal traffic** between the GitLab services and components, in both directions.

Omnibus does not generate Helm values or other Kubernetes configuration, and does not expose its PostgreSQL or Redis to the cluster ([ADR-008](decisions/008_no_omnibus_managed_data_stores.md)).

#### 2. Deployment Workflow (Ordered Steps)

The Beta implementation follows a deliberate three-step workflow that introduces minimal friction while maintaining clear separation of concerns:

**Step 1: User provides the Kubernetes cluster and data stores**

- User provides a Kubernetes cluster that runs outside the Omnibus hosts, such as a managed Kubernetes service or a cluster on its own nodes, on a private network that the Omnibus hosts can reach.
- User provides the external data stores the component needs ([ADR-008](decisions/008_no_omnibus_managed_data_stores.md)).
- This step is intentionally manual because our ADR 001 informs that we won't be Kubernetes distributors.

**Step 2: User installs Helm charts manually**

- User writes chart values against the component and chart documentation, and installs the chart.
- Example: `helm install openbao gitlab/openbao -f openbao-values.yaml`
- This step is intentionally manual to:
  - Ensure users learn Helm basics (required for eventual cloud-native migration)
  - Maintain clear separation between Omnibus and Kubernetes management
  - Initially, avoid creating implicit support contracts for Helm automation. To be considered for future automation.

**Step 3: User reconfigures Omnibus**

- User sets the component settings for the Omnibus services that use it, such as `gitlab_rails['openbao']`, and, if needed, an `nginx['component_proxy']` entry.
- User runs `gitlab-ctl reconfigure`.

#### 3. Service Interconnection in Beta

For Beta, service interconnection follows these patterns:

- **Data store access**: Components connect to their own external data stores.
- **GitLab to component**: Rails and Sidekiq call the component on an address that the cluster exposes on the private network, configured in the settings of the calling service.
- **External client access**: Outside clients, such as runners, reach a component through the NGINX component proxy, or directly through the cluster. Omnibus is agnostic to how the service is exposed in Kubernetes (NodePort, LoadBalancer, or Gateway).
- **Component to GitLab**: Components like OpenBao that need to communicate back to GitLab (such as for OIDC) are configured with the GitLab URL in their chart values.

##### Architecture Diagram

```mermaid
graph TB
    subgraph omnibus["Omnibus GitLab hosts"]
        direction TB
        puma["Puma<br/>(Rails)"]
        sidekiq["Sidekiq"]
        nginx["NGINX<br/>(component proxy)"]
        postgres["PostgreSQL"]
        redis["Redis"]

        puma --> postgres
        puma --> redis
        sidekiq --> postgres
        sidekiq --> redis
    end

    subgraph k8s["Kubernetes cluster (separate infrastructure)"]
        direction TB
        subgraph pods["Kubernetes Pods"]
            openbao["OpenBao<br/>(Advanced Component)"]
            future["Future Advanced<br/>Components"]
        end

        subgraph services["Kubernetes Services"]
            openbao_svc["OpenBao Service<br/>(NodePort / LB / Gateway)"]
            future_svc["Future Services<br/>(NodePort / LB / Gateway)"]
        end

        openbao --> openbao_svc
        future --> future_svc
    end

    datastores["External data stores"]

    subgraph external["External Clients"]
        runner["GitLab Runner"]
        browser["Web Browser"]
        api["API Clients"]
    end

    runner -->|HTTPS| nginx
    browser -->|HTTPS| nginx
    api -->|HTTPS| nginx

    nginx -->|HTTPS, user-provided upstreams| openbao_svc
    nginx -->|HTTPS, user-provided upstreams| future_svc
    puma -->|private network| openbao_svc

    openbao --> datastores
    future --> datastores

    openbao -->|OIDC/API| nginx
    future -->|API| nginx

    style omnibus fill:#e8f4f8
    style k8s fill:#f0e8f8
    style pods fill:#fff0f0
    style services fill:#f0fff0
    style external fill:#fffacd
```

**Key architectural points:**

- **Separate infrastructure**: The Kubernetes cluster runs outside the Omnibus hosts
- **Optional single entry point**: Outside clients can reach components through the NGINX component proxy, so the cluster can stay private
- **External data stores**: Components don't use the Omnibus-managed PostgreSQL or Redis
- **Bi-directional communication**: Advanced components can communicate back to GitLab for authentication and API calls

#### 4. NGINX component proxy

Each component that outside clients reach through the GitLab host gets an `nginx['component_proxy']` entry. Shared defaults in `nginx['component_proxy_defaults']` keep most entries to a hostname and its upstreams:

- Exposes the component on its own hostname, such as `openbao.gitlab.example.com`.
- Forwards to the upstreams provided by the user, such as NodePorts, a LoadBalancer IP, or a Gateway, over HTTP or gRPC, with or without TLS.
- Terminates TLS with existing Omnibus certificate management, and re-encrypts to the upstream, verifying its certificate by default.
- Allows overrides only from a fixed list of keys, with no free-form NGINX snippets.

See [ADR-007](decisions/007_external_kubernetes_clusters_only.md) for the full design.

#### 5. Documentation and Support

Beta documentation includes:

- **Step-by-step guides**: For each advanced component on how to enabled them using OAK.
- **Troubleshooting guides**: Common issues and how to debug them.
- **Architecture diagrams**: Showing the service interconnection patterns.
- **Helm chart documentation**: Links to official Helm chart documentation for each advanced component.

#### 6. Object Storage Requirements

Advanced components deployed in OAK may have different storage requirements:

- **Stateless components** (such as OpenBao): These components store state in external databases (PostgreSQL, Redis) outside the Omnibus deployment. No additional object storage is required.
- **Stateful components requiring disk**: Any advanced component that requires persistent disk storage (beyond what can be stored in PostgreSQL/Redis) must use object storage. Omnibus administrators deploying such components must migrate to object storage for all data that would otherwise be stored on local disk.

**Key principle**: Kubernetes components should not rely on local disk storage. Instead, they should either:

1. Store state in external PostgreSQL or Redis
2. Use object storage (S3-compatible, GCS, Azure Blob Storage, etc.) for file-based data

This ensures that components can be properly scaled, backed up, and migrated in the future. Omnibus administrators should plan for object storage adoption as they deploy advanced components that require persistent data storage beyond databases.

### Beta Scope: What's NOT Included

The following are explicitly deferred from Beta and will be addressed in future phases:

- **Automatic Helm installation**: Omnibus does not automatically run `helm install` commands. Users must do this manually.
- **Air-gapped deployments**: Not supported/validated in Beta; internet access is required.
- **Automatic service discovery**: Service addresses are statically configured via `gitlab.rb` values.
- **Mutual TLS**: Not provided by Omnibus. If a component needs Omnibus to terminate mutual TLS for traffic from the cluster, that is decided for the component.
- **Kubernetes tool distribution**: Users must install Helm, kubectl, and other tools themselves.

### Beta Success Criteria

The Beta phase is considered successful when:

1. **Functionality**: Single-node customers can successfully deploy and use at least one advanced component (OpenBao) with OAK.
2. **Documentation**: The following documentation artifacts are created and published:
   - **Runbook**: Step-by-step deployment guide for OAK with OpenBao on an external cluster
   - **Troubleshooting guide**: Common issues, error messages, and resolution steps
   - **Recorded demo**: Video walkthrough showing end-to-end installation (Kubernetes cluster → OpenBao → Omnibus)
3. **Customer feedback**: We have feedback from at least 2-5 beta customers on the setup experience and automation level.
4. **Operational patterns**: The service interconnection patterns are validated and documented.
5. **Support readiness**: Support team has access to:
   - Runbook and troubleshooting guides
   - Recorded demo for reference
   - Two AMA (Ask Me Anything) sessions scheduled during Beta to address customer questions. Be open to more AMAs on-demand.
6. **Security review**: AppSec has reviewed the architecture and implementation.

### Transition from Beta to GA

The path to GA is not yet set in stone. Rather than committing to a fixed GA scope upfront, we have chosen a feedback-driven approach: Beta will remain active while we gather real-world customer data to determine whether, and in what form, GA makes sense.

#### Beta feedback period

Beta will run for approximately **6 months**, during which we aim to:

- Collect feedback from **at least 5 beta customers**.
- Quantify adoption using instrumentation of the `gitlab.yml` configuration keys (such as, counting instances of `oak['enabled']: true`).
- Gather qualitative feedback through a public issue and by announcing the Beta to CS and partner users.

#### Decision criteria at the end of the feedback period

At the end of the feedback period, we will assess:

1. **Do we have enough data?** If not, we may choose to leave Beta running longer.
2. **Was the feature well accepted and needs no significant improvements?** → Toggle Beta to GA as-is, with no additional feature work before the release. Any identified nice-to-haves become future improvements.
3. **Does the feature need improvements before GA?** → Decide whether those improvements are required for GA or whether we can toggle Beta to GA and treat them as future-looking work.
4. **Did the feature fail to attract users?** → We retain the option to retire OAK from Beta before it ever reaches GA, which gives us the flexibility to drop the feature cleanly.

#### Out of scope before GA

We are intentionally **not** investing in additional automation or infrastructure work until feedback validates the need. The following items that were originally scoped as GA prerequisites are now on hold, pending feedback data:

- Automation expansion (such as automatic Helm installation).
- Advanced air-gapped deployment support beyond what Omnibus already provides.
- Distribution of Kubernetes-related tools.

These remain valid future improvements and will be revisited if customer feedback indicates demand.

### Rationale for Beta Approach

The Beta approach balances several competing concerns:

- **Customer experience**: Omnibus takes care of its own side of each connection, including the NGINX component proxy and secrets, so customers don't write NGINX configuration or copy secrets by hand.
- **Maintenance burden**: By keeping Helm installation manual, we avoid creating a complex automation system that would require ongoing maintenance.
- **Learning opportunity**: Requiring manual Helm installation ensures customers learn Kubernetes fundamentals, preparing them for eventual cloud-native migration.
- **Clear boundaries**: Separating Omnibus and Kubernetes management maintains clear operational boundaries and reduces support surface area.
- **Feedback gathering**: The manual steps provide natural points where customers can provide feedback on what automation would be most valuable.

## Next Steps

### Immediate Actions (Design Document Phase)

1. **Stakeholder alignment**: Present this design document to technical leaders, product managers, and engineering managers to align on the open questions.
2. **Decision documentation**: Document decisions made on new ADRs for each open question and update this design document accordingly. Can/should be done in subsequent follow-up MRs. This will help us to split the work and provide a cleaner focused discussion on each topic.
3. **Detailed requirements**: Based on decisions, create detailed requirements for the implementation phase.
4. **Architecture refinement**: Refine the architecture based on stakeholder feedback and decisions.

### Implementation Phase (Following Design Document Approval)

1. **Omnibus automation**: Implement Omnibus configuration and automation for OAK setup as described in the Beta proposal.
2. **NGINX component proxy**: Implement the `nginx['component_proxy']` settings when the first component needs them.
3. **Secrets export and import**: Implement the `gitlab-ctl` command when the first component needs it.
4. **Documentation**: Extend OpenBao documenation to guide users on how to deploy it with OAK.
5. **Testing and validation**: Have a CI pipeline automated test.
6. **Security review**: AppSec review of the architecture and implementation.
7. **Beta release**: Release OAK as a beta feature for early adopters.

## References

- [Parent Epic: Omnibus Adjacent Kubernetes (OAK) - Operate Implementation](https://gitlab.com/groups/gitlab-com/gl-infra/software-delivery/-/work_items/22)
- [Completed Discovery Phase: Milestone 1](https://gitlab.com/groups/gitlab-com/gl-infra/software-delivery/-/work_items/30)
  - [k3s Discovery Issue](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/9525)
    - [k3s Documentation](https://docs.k3s.io/)
  - [k0s Discovery Issue](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/9526)
    - [k0s Documentation](https://docs.k0sproject.io/)
  - [microk8s Discovery Issue](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/9527)
    - [microk8s Documentation](https://canonical.com/microk8s)
- [Design Document Phase Epic](https://gitlab.com/groups/gitlab-com/gl-infra/software-delivery/-/work_items/33)
- [GitLab Segmentation Proposal](../selfmanaged_segmentation/_index.md)

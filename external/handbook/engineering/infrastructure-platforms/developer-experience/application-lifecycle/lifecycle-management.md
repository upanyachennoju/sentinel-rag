---
title: "Developer Experience: Application Lifecycle / Lifecycle Management"
description: "Owns the lifecycle tooling for GitLab deployments, including the GitLab Helm chart, platform charts, GitLab Operator, and Bridge."
---

## Mission

Lifecycle Management is a functional team within [Application Lifecycle](_index.md). The team builds and maintains the tooling that deploys, scales, and upgrades GitLab instances across deployment targets.

We keep GitLab Helm Charts, the GitLab Operator, and the cloud-native container images installable and upgradeable, so operators can run and update GitLab with predictable results.

## Vision

TBD.

## Areas of responsibilities

### Kubernetes deployment tooling

- **GitLab Charts (Helm):** The primary method for deploying GitLab on Kubernetes. Repository: [gitlab-org/charts/gitlab](https://gitlab.com/gitlab-org/charts/gitlab). Documentation: [docs.gitlab.com/charts](https://docs.gitlab.com/charts/).
- **GitLab Operator:** Kubernetes-native lifecycle management for GitLab on OpenShift and vanilla Kubernetes. The current Operator is in limited availability. Repository: [gitlab-org/cloud-native/gitlab-operator](https://gitlab.com/gitlab-org/cloud-native/gitlab-operator).
- **Platform charts:** Helm charts for platform dependencies that GitLab deployments rely on, maintained under [gitlab-org/cloud-native/charts](https://gitlab.com/gitlab-org/cloud-native/charts) (for example OpenBao, Zoekt, and ingress-nginx).
- **Bridge:** A web UI over the GitLab Operator that lets administrators install and manage GitLab on Kubernetes without writing YAML. Bridge is in development.
- **Cloud Native GitLab (CNG) images:** The container images that GitLab Charts, platform charts, and the Operator deploy.

### Upgrades and scaling

- Upgrade processes and upgrade-path guidance for each deployment method the team owns.
- Scaling tooling and processes for horizontal and vertical scaling.
- Zero-downtime upgrade and operation of multi-node and cloud-native deployments.

### Modular delivery direction

- Aligning deployment tooling with the modular service delivery direction provided by [Theseus](https://theseus.gitlab.net/), as referenced on the [Application Lifecycle page](_index.md).

### GitLab Environment Toolkit (GET) and Reference Architectures

- [GET](https://gitlab.com/gitlab-org/gitlab-environment-toolkit) and [Reference Architectures](https://gitlab.com/gitlab-org/reference-architectures) are currently in a maintenance and transition posture. The team continues to maintain them while their long-term disposition is decided.
- Questions about GET go to `#gitlab_environment_toolkit`. Questions about Reference Architectures go to `#reference-architectures`.

### Out of scope

- Omnibus deployment mechanics are co-owned with the [Build](../../gitlab-delivery/build/_index.md) team.
- GitLab instance settings and configuration consistency are owned by [Instance Configuration](instance-configuration.md).
- Component readiness requirements and checks are owned by [Platform Readiness](platform-readiness.md).

## Team members

{{< team-by-manager-slug manager="cjwilburn" team="Application Lifecycle:Lifecycle Management" >}}

- Engineering Manager: [Courtney Wilburn](https://gitlab.com/cjwilburn) (@cjwilburn)
- Product Manager: [Martin Brümmer](https://gitlab.com/mbruemmer) (@mbruemmer)

## Working with us

| Description | Link |
| ----------- | ---- |
| **Slack channel** | `#g_application_lifecycle` |
| **GitLab team handle** | [`@gitlab-org/quality/application-lifecycle`](https://gitlab.com/gitlab-org/quality/application-lifecycle) |
| **Group label** | `group::application lifecycle` |
| **Functional team label** | `team::lifecycle management` |

For requests that need support from the team, see the [Application Lifecycle working with the team](_index.md#working-with-the-application-lifecycle-team) section, including support requests for help and environment build requests.

## How we work

We follow the Application Lifecycle team workflow, including the Kanban board, ceremonies, and issue weights. See [Application Lifecycle Team Workflows](workflow.md).

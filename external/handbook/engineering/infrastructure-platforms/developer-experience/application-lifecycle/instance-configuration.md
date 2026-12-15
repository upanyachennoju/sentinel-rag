---
title: "Developer Experience: Application Lifecycle / Instance Configuration"
description: "Enables a consistent, operationally effective experience for configuring and running GitLab instances, including GitLab and its dependencies."
---

## Mission

Instance Configuration is a functional team within [Application Lifecycle](_index.md). The team owns the configuration experience of a GitLab instance and its dependencies across deployment methods.

We aim for operators to configure GitLab the same way, with the same results, whether they deploy with the Linux package, Helm, or the Operator.

## Vision

TBD.

## Areas of responsibilities

### Configuration surface

- **Linux package (Omnibus):** Configuration through `gitlab.rb`, in co-ownership with the [Build](../../gitlab-delivery/build/_index.md) team for deployment mechanics.
- **GitLab Charts (Helm):** Configuration through Helm values.
- **GitLab Operator:** Configuration through the Operator custom resource definitions.
- **Dependencies:** Configuration of services that GitLab depends on, such as PostgreSQL, Redis, and object storage, as they relate to the GitLab instance.

### Configuration consistency

- Settings that mean the same thing behave the same way across Omnibus, Helm, and the Operator.
- Differences between deployment methods are documented, and gaps are tracked as issues.
- Defaults are production-ready and kept consistent where the deployment method allows.

### Upgrade-path configuration changes

- Identify configuration changes that an upgrade requires, such as removed, renamed, or newly required settings.
- Work with [Lifecycle Management](lifecycle-management.md) so upgrade guidance includes these changes.

### Omnibus Adjacent Kubernetes (OAK)

- Define and develop the OAK direction for configuring GitLab on Kubernetes with the operational model of Omnibus. Exact scope and timing to be confirmed.

### Out of scope

- Deploying, scaling, and upgrading instances is owned by [Lifecycle Management](lifecycle-management.md).
- Component readiness requirements and checks are owned by [Platform Readiness](platform-readiness.md).
- Application feature settings remain owned by the development teams that build those features.

## Team members

{{< team-by-manager-slug manager="cjwilburn" team="Application Lifecycle:Instance Configuration" >}}

- Engineering Manager: [Courtney Wilburn](https://gitlab.com/cjwilburn) (@cjwilburn)
- Product Manager: [Martin Brümmer](https://gitlab.com/mbruemmer) (@mbruemmer)

## Working with us

| Description | Link |
| ----------- | ---- |
| **Slack channel** | `#g_application_lifecycle` |
| **GitLab team handle** | [`@gitlab-org/quality/application-lifecycle`](https://gitlab.com/gitlab-org/quality/application-lifecycle) |
| **Group label** | `group::application lifecycle` |
| **Functional team label** | `team::instance configuration` |

For requests that need support from the team, see the [Application Lifecycle working with the team](_index.md#working-with-the-application-lifecycle-team) section, including support requests for help.

## How we work

We follow the Application Lifecycle team workflow, including the Kanban board, ceremonies, and issue weights. See [Application Lifecycle Team Workflows](workflow.md).

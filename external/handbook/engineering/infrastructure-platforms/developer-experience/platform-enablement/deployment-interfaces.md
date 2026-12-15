---
title: "Developer Experience: Platform Enablement / Deployment Interfaces"
description: "The Deployment Interfaces team owns the common contract between the teams that build GitLab and the people who operate it."
---

## Mission

We own the contract between the teams that build GitLab and the people who operate it, so a service deploys the same way everywhere GitLab runs: an engineer's laptop, GitLab.com, Dedicated, Cells, and every Self-Managed customer.

## What we own

Deployment Interfaces owns [Fairway](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway). Developers write a short manifest describing their service, and Fairway turns it into a deployable Helm chart.

As we move to modular services, every new service has to run locally, in CI, on GitLab.com, Dedicated and Self-Managed. Without Fairway, each team writes its own charts, no two alike, and most find out at rollout that they missed a constraint in one environment. Fairway takes that specialized knowledge off their plate, and every service comes out built the same way.

## Vision

Any team can take a service from idea to every environment without knowing what's underneath.

This is the [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/) contract in practice: teams declare what they need, and Fairway produces the chart that ships everywhere. [Caproni](https://gitlab.com/gitlab-org/caproni) runs that same chart locally, so environment problems show up on your laptop, not during rollout.

## Platform bindings

A Fairway manifest says what a service needs, not how to get it. A line like "I need a PostgreSQL-compatible database" is a request, and each environment's operator decides how to meet it in the way that fits that environment. Theseus calls this a [platform binding](/handbook/engineering/architecture/design-documents/theseus_platform_vision/#platform-bindings). The team writing the service doesn't have to know which one it gets.

## How we decide what to build

- **Paved paths over one-offs.** We build what helps the most teams, so the easy way to ship is also the right way. We don't build features for a single team or service.
- **We never block anyone.** If Fairway doesn't cover your case yet, escape hatches let you ship anyway. We treat that case as input for what to build next.
- **Generalize by design.** A new service pattern should be a small change to Fairway, not a rebuild.

## Team Members

{{< team-by-manager-slug manager="mkomor1" team="Deployment Interfaces(.*)" >}}

## Primary Projects

| Name | Description |
|------|-------------|
| [Fairway](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway) | Generates a self-contained Helm chart from a `FairwayManifest` that declares a service's deployment shape and its infrastructure dependencies. Fairway is the concrete implementation of the Deployment Interfaces contract for Kubernetes-based targets. |

## Current focus (FY27 Q4)

We're re-architecting Fairway so it handles any service pattern, instead of adding support one request at a time. By Theseus GA on January 29, 2027, a new team should be able to onboard a service end to end without hands-on help from us. We track this in [&472](https://gitlab.com/groups/gitlab-org/quality/-/epics/472).

This includes:

- [Multiple workloads in one chart](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway/-/work_items/33)
- [A dedicated migration step](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway/-/work_items/49)

## Direction (FY28)

- **Fairway is the default.** Every team deploys with Fairway, not just new modular services.
- **Reach decides priority.** We rank work by how many teams a change helps.
- **Agent-friendly by default.** A small, validated manifest is easier for an agent to write and for a reviewer to check than a hand-written Helm chart. The [Fairway skill](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway/-/work_items/42) in common-template-copier is the first step.

## Working with us

| What | Links |
|------|-------|
| **Slack** | [`#g_deployment-interfaces`](https://gitlab.enterprise.slack.com/archives/C0BJ19WFZV3) |
| **Requests and bugs** | [Fairway issue tracker](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway/-/issues) |
| **Docs** | [Fairway README](https://gitlab.com/gitlab-com/gl-infra/platform/runway/fairway) |
| **Theseus** | [Theseus documentation](https://theseus.gitlab.net/) |

## How we work

Each quarter's work rolls up to the [Platform Enablement quarterly epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/468).

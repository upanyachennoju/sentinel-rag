---
title: "Developer Experience: Platform Enablement / Deployment Environments"
description: "The Deployment Environments team owns Hangar: on-demand, production-like GitLab environments for engineers and agents."
---

## Mission

We give engineers and agents somewhere production-like to run their change, and we make sure it gets cleaned up afterward.

## What we own

Deployment Environments owns [Hangar](https://gitlab.com/gitlab-org/quality/hangar), a shared place to run [Caproni](https://gitlab.com/gitlab-org/caproni) environments when your laptop isn't enough. The [Development Tooling](/handbook/engineering/infrastructure-platforms/developer-experience/development-tooling/) team owns Caproni. We own where it runs remotely and the guardrails that make it safe to share.

This matters more as GitLab splits into services that have to work together. If you want to see your change running somewhere production-like, a laptop is a single node only you can see, and CI isn't something you can drive yourself. Environments people stand up by hand don't get cleaned up, and the costs quietly pile up. Hangar fills that gap.

## Vision

Anyone, engineer or agent, can spin up something that looks like production, test a change and throw it away. It should be cheap, isolated, and close enough to production that "it worked in Hangar" actually means something.

For [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/), this is the shift-left part of the story: your service runs against real operators before it ever reaches staging, using the same Caproni setup you use locally. It also fits our AI-first direction. Agents are going to create far more environments than people do, and they need somewhere real to show their change works, not just that the tests pass.

## Boundaries

- **We own** the shared host cluster and everything around it: team playgrounds, isolation between teams, routing, expiry and cleanup, quotas, and cost visibility.
- **Development Tooling owns** Caproni itself, including how you deploy GitLab with it.
- **Not in scope:**
  - Replacing `staging-ref`
  - Long-lived shared environments. You create your own, and it expires.
  - Fleet operations for GitLab.com

## Team Members

{{< team-by-manager-slug manager="mkomor1" team="Deployment Environments(.*)" >}}

## Primary Projects

| Name | Description |
|------|-------------|
| [Hangar](https://gitlab.com/gitlab-org/quality/hangar) | On-demand, production-like GitLab environments on one shared host cluster. Each team gets a playground and creates as many short-lived environments in it as it needs. Caproni deploys GitLab into them. |

## Current focus (FY27 Q4)

This quarter we're making Hangar work for teams, not just individuals. Each team gets its own playground with quotas, idle environments get cleaned up, and teams can see what they're spending. We're aiming for January 29, 2027. Per-team cost reporting depends on a permanent home and billing for the host cluster, so that part may land later. We track this in [&463](https://gitlab.com/groups/gitlab-org/quality/-/epics/463).

## Direction (FY28)

- **Multi-cluster.** As Caproni goes multi-cluster, Hangar has to as well. Otherwise cross-cluster bugs only show up in production.
- **Operator parity.** Hangar runs the same operators as each target environment, so we test the system we actually ship.
- **Ready for agents.** Agents will spin up and tear down environments far more often than people do. Hangar has to handle that volume without costs or cleanup getting away from us.

## Working with us

| What | Links |
|------|-------|
| **Slack** | [`#g_deployment-environments`](https://gitlab.enterprise.slack.com/archives/C0BQ47JJH9N) |
| **Requests and bugs** | [Hangar issue tracker](https://gitlab.com/gitlab-org/quality/hangar/-/issues) |
| **Getting started** | [Hangar docs](https://gitlab.com/gitlab-org/quality/hangar/-/blob/main/docs/README.md), starting with the [deployment guide](https://gitlab.com/gitlab-org/quality/hangar/-/blob/main/docs/deploying-gitlab-to-remote-vcluster.md) |
| **Caproni** | [Caproni documentation](https://gitlab-org.gitlab.io/caproni/) |

Hangar environments are reachable only from the company VPN.

## How we work

Each quarter's work rolls up to the [Platform Enablement quarterly epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/468).

---
title: "Development Health Group"
description: "Development Health Group under Developer Experience section"
---

## Strategy

### Vision

Every GitLab project gets a development health score out of the box: real-time, self-service visibility into SDLC friction, potential bottlenecks, and actionable signals, without any custom instrumentation. The patterns we prove on GitLab's own engineering become the default telemetry available to every team using GitLab.

### Mission

We surface development health signals across the SDLC and make them visible to the teams that own them. We are customer zero: we prove patterns on GitLab's own Engineering first, then influence and collaborate with product teams to ship them to every customer. We work with both the GitLab monolith and Modular Components as first-class targets — each initiative focuses on whichever platform makes sense, but we keep both in mind.

### Strategic Pillars

#### Development Health Signal Platform

Own the full SDLC signal layer for GitLab engineering, covering both the monolith and Modular Components. Push development health data into the product so it is available to users, AI agents, and dashboards. Deliver scorecards from engineer to VP level.

Support stakeholder teams by providing a rich data source, observability and alerting for CI health (e.g. detailed job failure categorization), Merge Request signals (e.g. cycle time, CI minutes per merge), and fine-grained test execution data (e.g. duration, flakiness).

#### Customer Zero -> Product Influence

We operate as an internal lab embedded in GitLab Engineering. We identify development health gaps, build lightweight signals and/or instrumentation to surface them, and validate their value on real Engineering work — across both the monolith and Modular Components. Then we partner with product teams to bring those signals natively into GitLab — so every customer gets them without custom instrumentation.

#### Tooling Stewardship

Maintain the tools GitLab engineering depends on: Triage Ops, Roulette, Dangerfiles, EP Infrastructure. As we move to [risk-based code review](/handbook/engineering/workflow/code-review/), where low-risk changes merge without a human reviewer, Roulette focuses on routing the medium- and high-risk changes that still need one. Progressively migrate custom tooling into the product rather than running it in parallel. AI agents take over L1 automation work currently done by humans or scripts.

## Roadmap

Whatever we build internally, we build with the product in mind. Customer zero means we validate signal patterns inside GitLab first, then push them into the product so every GitLab customer benefits.

See the [Development Health roadmap issue](https://gitlab.com/gitlab-org/quality/analytics/team/-/work_items/921) for the initiatives that we work on this quarter and next quarter.

## How we work

### Internal Rotation & Support Requests

#### Internal Rotation

We use [an internal rotation](https://gitlab.com/gitlab-org/quality/analytics/internal-rotation#process) for support requests and other team maintenance tasks. This frees up time for other Engineers in the team to work on planned work.

#### Support Requests

- If one finds a bug, needs assistance, or identifies an improvement opportunity then raise support requests using the `~"group::development health"` and `~"development-health::support-request"` labels. If the issue is urgent, escalate to the designated Slack channel - [`#g_development_health`](https://gitlab.enterprise.slack.com/archives/C064M4D2V37).
- If a request first comes through Slack, either the requester or a `group::development health` member should open an issue with the correct labels to ensure proper tracking and triage.
- The team reviews the [support request board](https://gitlab.com/groups/gitlab-org/-/boards/9098093?label_name%5B%5D=development-health%3A%3Asupport-request) and prioritizes accordingly. Generally, the team reserves ~20% of weekly time for support tasks, though this may vary based on current priorities.

### Tools/Repository Maintenance

- Team does not automatically watch every new issue created in each group-owned repository—use the group labels or escalate in Slack to ensure visibility.
- We highly promote self-served Merge Requests. If one already identified a fix or improvement, we request opening an MR for faster turnaround. The `~group::development health` maintainers will review and merge as appropriate.
- Feature work and bug fixes follow the team's current priorities.
- Find the version management rituals for `~group::development health` owned repositories:

| Repository                             | Release Process                                                                                 |
|----------------------------------------|-------------------------------------------------------------------------------------------------|
| **gitlab-roulette**                    | Version updates are not scheduled on a set cadence. A release can be cut whenever a version-update MR is submitted. |
| **gitlab-dangerfiles**                 | Same as above—no regular cadence; release triggered by a version-update MR.                     |
| **triage-ops**                         | A new release is initiated after merging a new commit into the default branch.                            |
| **engineering-productivity-infrastructure** | Dependency update MRs are generated by Renovate bot.                                            |

## Team members

{{< team-by-manager-slug manager="pjphillips" department="DevEx Development Health Team" >}}

## Core Responsibilities

```mermaid
flowchart LR
    DH[Development Health Team]

    DH --> MRCT[CI Health Insights]
    DH --> Tools[Tooling Maintenance]

    MRCT --> Analytics[Analytics & Observability]
    MRCT --> ExecTime[Pipeline Execution Time Optimization]
    MRCT --> ReviewEng[Review Engagement Enhancement]
    MRCT --> PipeStab[Pipeline Stability Insights]

    Tools --> Triage[Triage Ops]
    Tools --> Roulette[GitLab Roulette]
    Tools --> Danger[Dangerfiles]
    Tools --> EPInfra[Engineering Productivity Infrastructure]
    Tools --> CNG[CLI for Cloud Native GitLab deployment]

    click Triage "https://gitlab.com/gitlab-org/quality/triage-ops"
    click Roulette "https://gitlab.com/gitlab-org/gitlab-roulette"
    click Danger "https://gitlab.com/gitlab-org/ruby/gems/gitlab-dangerfiles"
    click EPInfra "https://gitlab.com/gitlab-org/quality/engineering-productivity-infrastructure"
    click Analytics "https://gitlab.com/groups/gitlab-org/-/epics/16185"
    click ExecTime "https://gitlab.com/groups/gitlab-org/-/epics/15989"
    click ReviewEng "https://gitlab.com/groups/gitlab-org/-/epics/16028"
    click PipeStab "https://gitlab.com/groups/gitlab-org/-/epics/16186"
    click MRCT "https://gitlab.com/groups/gitlab-org/-/epics/16026"
    click CNG "https://gitlab.com/gitlab-org/gitlab/-/tree/master/qa/gems/gitlab-cng"
```

## Dashboards

Development Health dashboards are listed on [Developer Experience Dashboards page](/handbook/engineering/infrastructure-platforms/developer-experience/dashboards)

The [Test Health](/handbook/engineering/infrastructure-platforms/developer-experience/development-health/test-health) page explains the per-group test-suite health scores (Flaky, Quarantine, and Slow pillars) and how to act on them.

## Common Links

| **Category**            | **Handle**                                                                                                                 |
|-------------------------|----------------------------------------------------------------------------------------------------------------------------|
| **GitLab Group Handle** | [`@gl-dx/development-health`](https://gitlab.com/gl-dx/development-health)                                           |
| **Slack Channel**       | [`#g_development_health`](https://gitlab.enterprise.slack.com/archives/C064M4D2V37)                                     |
| **Slack Handle**        | `@dx-development-health`                                                                                                |
| **Team Boards**         | [`Team Issues Board`](https://gitlab.com/groups/gitlab-org/-/boards/8966549?label_name%5B%5D=group::development%20health), [`Team Epics Board`](https://gitlab.com/groups/gitlab-org/-/epic_boards/2068920?label_name[]=group%3A%3Adevelopment%20health), [`Support Requests`](https://gitlab.com/groups/gitlab-org/-/boards/9098093?label_name%5B%5D=development-health::support-request)                                           |
| **Issue Tracker**       | [`Development Health Issues`](https://gitlab.com/gitlab-org/quality/analytics/-/issues)                       |
| **Team Repositories** | [Development Health](https://gitlab.com/gitlab-org/quality/analytics)                                                   |

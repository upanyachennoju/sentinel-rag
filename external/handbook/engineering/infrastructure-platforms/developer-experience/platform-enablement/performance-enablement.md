---
title: "Developer Experience: Platform Enablement / Performance Enablement"
description: "The Performance Enablement team owns the tools GitLab teams use to check that their code holds up under real load."
---

## Mission

We help every team find out for themselves whether their code holds up under real load, before customers do.

## What we own

Performance Enablement owns the tools teams use to check that their code holds up under real load: the [GitLab Performance Tool (GPT)](https://gitlab.com/gitlab-org/quality/performance), the [Component Performance Tool (CPT)](https://gitlab.com/gitlab-org/quality/component-performance-testing) in MR pipelines, [SiteSpeed](https://gitlab.com/gitlab-org/quality/performance-sitespeed) for the browser side, [xk6-git](https://gitlab.com/gitlab-org/quality/quality-engineering/xk6-git), and the [data seeders](https://gitlab.com/gitlab-org/quality/data-seeder) behind them. We don't run tests for other teams. We give them the tools and the know-how to do it themselves.

That matters more with modular services. Every new service needs performance evidence before it ships, and there are going to be a lot of them. If that evidence depends on us running tests, we become the bottleneck. If teams can produce it themselves, it scales with them.

## Vision

Performance testing is part of the paved path, not something teams bolt on at the end. Teams own their tests, thresholds and evidence, and they get a signal early enough to act on it.

This is how performance fits into [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/):

- [Fairway](/handbook/engineering/infrastructure-platforms/developer-experience/platform-enablement/deployment-interfaces/) gives every service the same shape, so performance testing can plug in the same way for every service.
- [Caproni](https://gitlab.com/gitlab-org/caproni) can run a larger GitLab locally with its performance setup, so teams can test before they push.
- [Hangar](/handbook/engineering/infrastructure-platforms/developer-experience/platform-enablement/deployment-environments/) is where tests go when a laptop isn't big enough.
- An automatic performance check in the MR is part of how we trust code that agents write.

## North Star

Every modular feature ships with a self-served performance profile, produced with our tooling. A profile has four parts:

- A baseline, with a regression check in the MR
- A minimum footprint
- A scaling curve
- Known behavior when it degrades

We track progress with these measures:

| Measure | What it tells us |
|---------|------------------|
| Modular features with a performance baseline in CI, using our tooling | Whether teams are adopting it |
| Modular features with a published sizing profile | Whether teams know how their feature scales |
| Time from a new team starting to its first result | How fast we get people results |
| Teams onboarded from the docs alone, without us | Whether we're enabling teams or doing the work for them |

## Principles

1. **Own a theme, not a project.** Projects end, and performance doesn't.
1. **Tooling, not testing.** Teams pick their own thresholds, with input from their PM or others close to customers, and own their tests. We make that easy.
1. **Pull, not mandate.** We make the tools good enough that teams want to use them.
1. **Generalize by design.** It's fine to help the first team hands-on, but the reusable version is the deliverable.
1. **Ship value every quarter** to a named team.

Performance is part of the quality and reliability each team owns for what it ships. A team holds its performance bar and cuts scope rather than shipping a known regression. As teams adopt error budgets, a spent budget pauses feature work until reliability recovers.

## Boundaries

| We own | We enable | We don't own |
|--------|-----------|--------------|
| Performance tooling: k6 extensions, CPT, GPT, SiteSpeed, xk6-git and data seeders | Onboarding, pairing, docs and examples | Other teams' tests, results, triage or sign-off |
| Sizing and scaling methodology for modular features | [PREP](/handbook/engineering/infrastructure-platforms/production/prep/) Performance & Scalability guidance | Older tooling just because Developer Experience built it |
| Shared patterns: baselines, MR checks and data generation | Teams producing their own performance evidence | General-purpose test tooling |

## Who we work with

- **Now:** Orbit, Artifact Central (formerly Artifact Registry) and GATE.
- **Next:** services whose job is serving other services, where load between services starts to matter.
- **Frontend teams**, through SiteSpeed.

## What we don't do

- Open-ended test matrices that run every combination just in case.
- Load testing on staging or GitLab.com. These are shared environments, and load testing them affects everyone.
- We focus on modular services. Monolith performance work is a lower priority unless it supports them.

## Team Members

{{< team-by-manager-slug manager="mkomor1" team="Performance Enablement(.*)" >}}

## Current focus (FY27 Q4)

Our tooling hasn't kept up with GitLab. GPT misses GraphQL and many newer endpoints, our test data no longer looks like production, and CPT is still in beta. This quarter we're fixing that foundation: checking coverage against GitLab today, looking at recent production issues that better testing should have caught, and bringing our data closer to production. We fix things as we find them. We track this in [&482](https://gitlab.com/groups/gitlab-org/quality/-/epics/482).

## Direction (FY28)

- **CPT out of beta** and in wider use across teams.
- **Realistic data and load** in Caproni and Hangar environments, so teams can test at real scale.
- **Early warning** signals and reporting that catch regressions before customers do.
- **Adoption** through working directly with teams and showing what good looks like.

## Primary Projects

| Name | Description |
| :---: | :--- |
| [GitLab Performance Tool (GPT)](https://gitlab.com/gitlab-org/quality/performance) | Performance testing for any GitLab instance. |
| [Component Performance Tool (CPT)](https://gitlab.com/gitlab-org/quality/component-performance-testing) | Uses containers and automated tests to measure the performance of individual components, including in MR pipelines. |
| [SiteSpeed](https://gitlab.com/gitlab-org/quality/performance-sitespeed) | A [SiteSpeed](https://www.sitespeed.io/) wrapper that measures frontend performance in the browser across GitLab environments. |
| [xk6-git](https://gitlab.com/gitlab-org/quality/quality-engineering/xk6-git) | A k6 extension for load testing Git operations. |
| [GitLab Verify Playbook](https://gitlab.com/gitlab-org/quality/quality-engineering/gitlab-verify-playbook) | Experimental tool that checks a GitLab instance is up and working after deployment or reconfiguration. |

## All Projects

| Name | Description |
| :---: | :--- |
| [Data seeders](https://gitlab.com/gitlab-org/quality/data-seeder) | Populates a GitLab instance with realistic data, so tests run against something closer to a large production instance. |
| [Performance Test Data](https://gitlab.com/gitlab-org/quality/performance-data) | LFS data repository for the GitLab Performance Tool. |
| [Performance Docker Images](https://gitlab.com/gitlab-org/quality/performance-images) | Docker builder and registry for GitLab performance testing. |

## Working with us

To ask for help with performance testing a new feature, create an issue in the [GPT project](https://gitlab.com/gitlab-org/quality/performance/-/issues) using the request for help template. For individual questions, reach out in Slack.

We respond to requests for help based on priority:

- **Critical (immediate):** a customer-impacting production incident, or a complete platform outage that prevents releases.
- **High (2 business days):** general platform bugs or missing required functionality.
- **Standard (1 week):** usage questions, shadowing, help interpreting results, and other general questions.

Please check the project docs before raising a standard-priority request.

| What | Links |
|------|-------|
| **Slack** | [`#g_performance_enablement`](https://gitlab.slack.com/archives/C081476PPAM) |
| **GitLab Team Handle** | [`@gl-dx/performance-enablement`](https://gitlab.com/gl-dx/performance-enablement) |
| **Team Boards** | [Epic Board](https://gitlab.com/groups/gitlab-org/-/epic_boards/2079993) \| [Issue Board (by assignee)](https://gitlab.com/groups/gitlab-org/-/boards/8955771) \| [Issue Board (by status)](https://gitlab.com/groups/gitlab-org/-/boards/9759214) |
| **Recently created** | [Issues](https://gitlab.com/groups/gitlab-org/-/issues/?sort=created_date&state=opened&label_name%5B%5D=group%3A%3Aperformance%20enablement&first_page_size=100) \| [Epics](https://gitlab.com/groups/gitlab-org/-/epics?sort=created_date&state=opened&label_name%5B%5D=group%3A%3Aperformance%20enablement&first_page_size=100) |
| **Services and component ownership** | [Performance Enablement Ownership](https://docs.google.com/spreadsheets/d/1529zsP-rdml_pI7pfCHwBTzHzXjV38sun4F8N57GTLw/edit?gid=0#gid=0) |

## How we work

We use whichever mode gets the work done. Pairing, design discussions and unblocking each other often go faster on a call. Status and decisions go in the issue so anyone can follow along. With other teams we default to async, in our projects' issue trackers. We also have a regular team meeting, and 1-1s between each engineer and the Engineering Manager.

Each quarter's work rolls up to the [Platform Enablement quarterly epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/468). Ongoing support of our tools is tracked in the [business-as-usual epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/469).

---
title: "Third-Party Data Working Group"
description: "One platform that brings third-party data to Orbit and every other GitLab product."
status: active
---

## Attributes

| Property        | Value |
|-----------------|-------|
| Date Created    | November 20, 2026 |
| Target End Date | In the [delivery plan epic](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/29), which is confidential |
| Slack           | #data_eng_third_party_data |
| Epics           | [Orbit](https://gitlab.com/groups/gitlab-org/orbit/-/work_items/20), [DIP](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/19) |
| Team needs      | [What each team needs](https://gitlab.com/gitlab-org/analytics-section/platform-insights/architecture/-/merge_requests/1) |
| Design          | [Third-party integration](https://gitlab.com/gitlab-org/analytics-section/platform-insights/architecture/-/tree/main/third-party-integration) |
| Owners          | [Components and decisions](/handbook/company/working-groups/third-party-data/components/) |

## Context

Our customers' top ask for Orbit is data from outside GitLab, mostly Jira, Confluence and Slack. Orbit only knows GitLab data today, so it can't tell you which merge requests link to the Jira epics behind last week's incident. Other teams need the same data, and Data Foundations already has it on its charter. So instead of a pipeline for Orbit alone, we build one platform that every product reads from, and Orbit is its first consumer. This group exists to ship that platform to customers. Once it does, the group disbands and the ownership is distributed in data engineering.

## After GA

When the group disbands, each part goes to the team that owns it for the long term:

| Part | Owner |
|------|-------|
| Connectors and their lifecycle | Intelligence Integrations |
| Runtime, credentials, landing zone and Silver | Data Foundations |
| Indexing and query in Orbit | Orbit |
| Ontology and analytics | Analytics Instrumentation |

Connectors run on the runtime and write through one contract that Data Foundations defines. That contract is what lets any team add a connector without waiting on another team. We agreed on this split in the [team needs review](https://gitlab.com/gitlab-org/analytics-section/platform-insights/architecture/-/merge_requests/1).

## Exit criteria

| Milestone | Exit criteria | DRI |
|-----------|---------------|-----|
| Design accepted | The last stage of the design is merged and moved to the handbook. It covers each component and how it fails. | Jean-Gabriel Doyon |
| Customer Zero | GitLab uses Jira, Confluence, Slack and incident.io on GitLab.com, from the connector to an Orbit query. Telemetry, the security review and the PRR are done. | Jean-Gabriel Doyon |
| Beta | Customers on GitLab.com turn it on for their group, and the user docs show how to connect a source. | Jean-Gabriel Doyon |
| Platform GA | Every GA bar in the components is met on GitLab.com, Dedicated and Self-Managed. | Jean-Gabriel Doyon |

We accept the design one stage at a time, and each stage's build starts when its design merges. The serving and write contracts go first, because Orbit and Intelligence Integrations build on them. Each connector then goes from beta to GA on its own date, so platform GA doesn't wait for any one connector. The dates, scope, staffing and risks are in the [delivery plan epic](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/29), because they're plans for a product that hasn't shipped.

## Roles and responsibilities

| Working Group Role | Person | Responsibility |
|--------------------|--------|----------------|
| Executive Sponsor | [Saurabh Chopra](https://gitlab.com/chopras) | Set the first ownership and staffing |
| Executive Sponsor | [Angelo Rivera](https://gitlab.com/michaelangeloio) | Staffing and escalations |
| DRI | [Jean-Gabriel Doyon](https://gitlab.com/jgdoyon1) | Owns the outcome until customers have third-party data |
| Functional Lead, Platform | [Ankit Bhatnagar](https://gitlab.com/ankitbhatnagar) | Tech lead for the runtime and the write contract |
| Functional Lead, Orbit | [Jean-Gabriel Doyon](https://gitlab.com/jgdoyon1) | Tech lead for Orbit |
| Functional Lead, Intelligence Integrations | [Abhinaba Ghosh](https://gitlab.com/ghosh-abhinaba) | Connectors after GA, off the critical path of the group |
| Functional Lead, Analytics Instrumentation | [Ashwin Bilgi](https://gitlab.com/abilgi) | Usage events |
| Mentor | [Brian Greene](https://gitlab.com/bgreene1) | Advises on the Integration Factory |

## Cadence

- A 30-minute weekly sync with every DRI.
- A weekly async update on the delivery plan epic.

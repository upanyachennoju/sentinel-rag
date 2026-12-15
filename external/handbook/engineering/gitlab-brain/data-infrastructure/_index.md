---
title: "Data Infrastructure"
description: "Runs GitLab's datastores and data movement as internal services. Every system here has an owner who answers for its SLOs, capacity, cost, and upgrades."
---

## Scope

Data Infrastructure is a stage in the [GitLab Brain](/handbook/engineering/gitlab-brain/) section. We run GitLab's datastores and data movement as internal services. Every system here has an owner who answers for its SLOs, capacity, cost, and upgrades. We don't write product queries or business logic: the [Event Platform](/handbook/engineering/gitlab-brain/event-platform/) writes into this layer, and [GitLab Intelligence](/handbook/engineering/gitlab-brain/intelligence/) reads from it.

We run the **Data Insights Platform (DIP)**. This stage was previously part of the Platform Insights group, and repositories, runbooks, dashboards and older documents often use the DIP name for the team too.

## Groups

The stage has two groups.

### Data Storage

This group runs [ClickHouse](#clickhouse-datastore) and the rest of GitLab's analytics datastores. It is a complicated-subsystem group: deep expertise, narrow surface. The group answers for SLOs, capacity, cost, and upgrades, and stays out of product queries and business logic. It also runs the core of the [Query API](/handbook/engineering/architecture/design-documents/data_insights_platform_querying_api/), the read path from the GitLab application into these stores. Its first customer is [Intelligence Engine](/handbook/engineering/gitlab-brain/intelligence/#intelligence-engine).

### Messaging & Replication

This group runs the pipes. [NATS JetStream](/handbook/engineering/architecture/design-documents/data_insights_platform/) is the messaging backbone that every event and every change passes through. [Siphon](/handbook/engineering/architecture/design-documents/siphon/) handles replication and change data capture (CDC) out of GitLab's [transactional databases](/handbook/engineering/data-engineering/database-excellence/) into Data Storage. Producers write through the [Event Platform](/handbook/engineering/gitlab-brain/event-platform/) ingesters, and everything downstream reads from here against one published lag.

## What we own

| | What |
|---|---|
| Ours | Siphon and NATS; ClickHouse and the analytics datastores; the core of the [Query API](/handbook/engineering/architecture/design-documents/data_insights_platform_querying_api/), including the service, its physical tables and the ontology it publishes; DIP and Siphon on every deployment type (GitLab.com, Dedicated, Self-Managed and Cells). |
| Shared | The Query API's design and domain definitions: [Intelligence Engine](/handbook/engineering/gitlab-brain/intelligence/#intelligence-engine) and other consumers shape what it can answer, and feature teams own the GraphQL and REST APIs built on it. The ClickHouse tooling in the GitLab monolith (the ClickHouse client, the ClickHouse database schema and the migration framework), with GitLab Intelligence and the [ClickHouse maintainers](https://gitlab.com/groups/gitlab-org/maintainers/clickhouse/-/group_members). The platform for third-party data, with Event Platform and Intelligence Integrations. |
| Ours for now | Rails features inherited from Platform Insights and Observability, such as error tracking, alerts, incidents, on-call schedules and status page, until each one is made Cells-ready, removed or handed over. |
| Not ours | Dashboards, the Data Analyst Agent, GLQL, the aggregation engines and the semantic layer (GitLab Intelligence), the ingesters and data contracts (Event Platform), and the Knowledge Graph (Orbit). These teams are our customers. |

## Focus

- DIP and Siphon generally available on every deployment type, with SLOs, alerts that page a named person, and runbooks good enough to hand to SREs.
- ClickHouse and DIP on Cells, with Siphon, NATS and ClickHouse kept cell-local.
- One published freshness for every consumer: GitLab Intelligence, Orbit, Usage Billing and Analytics Instrumentation.
- Snowplow pipelines moved onto DIP, and duplicate read and write paths retired.
- The platform side of third-party data: the runtime, the connector write contract and the landing zone.

### Where our work sits in the R&D priorities

We rank our work against the R&D priority tiers, and the platform we run sits under all three:

- **Foundational 1:** Cells. Siphon, NATS, ClickHouse and our inherited Rails features have to run on every cell.
- **Revenue 1:** usage reporting for monetization, which runs on DIP, and GitLab Orbit, which reads GitLab data through Siphon, NATS and ClickHouse.
- **Strategic 1:** Eventing, one of the GitLab Platform primitives, and Analytics, including cost per accepted change. Both depend on the data this stage moves and stores.

Work that serves none of these tiers waits until they are staffed.

Our charter, priorities and onboarding are in the [internal handbook](https://internal.gitlab.com/handbook/engineering/data-engineering/analytics-platform/analytics-data-infrastructure/) (internal). The long-term direction is in [Data Insights Platform: The Path Forward](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/19).

## How data moves through the platform

Events, through Event Platform's ingesters, and Postgres changes, through Siphon, both pass through NATS into ClickHouse. GitLab Intelligence reads them back through the Query API, which we run. The highlighted boxes are ours.

```mermaid
flowchart LR
    subgraph EV["Event path (Event Platform)"]
        ES[Event sources] --> ING[Ingesters]
    end

    subgraph CD["CDC path (Data Infrastructure)"]
        PG[(PostgreSQL)] --> SP[Siphon producer]
    end

    ING --> NATS[[NATS JetStream]]
    SP --> NATS
    NATS --> ENR[Enricher and exporters]
    NATS --> SC[Siphon consumer]
    ENR --> CH[(ClickHouse)]
    SC --> CH
    CH --> QA[Query API]
    QA --> RAILS[GitLab Rails]
    RAILS --> PROD[Dashboards and Data Analyst Agent]

    classDef ours stroke-width:3px
    class SP,NATS,SC,CH,QA ours
```

## Team

| Role | Team member |
|---|---|
| Engineering Manager | {{< member-by-gitlab "sripagidi" >}} |

### Team members

| Team member | Role |
|---|---|
| Arun Sori | Staff Backend Engineer, tech lead |
| Patrick Taylor | Senior Staff Software Engineer |
| Nikhil Erkimutt | Senior Backend Engineer |
| Appunni Mohanan | Senior Backend Engineer |
| Ankit Bhatnagar | Principal Engineer, DIP tech lead |
| Adam Hegyi | Principal Engineer, Siphon and ClickHouse tech lead |

## How we work

We operate by GitLab's [Operating Principles](/handbook/company/operating-principles/): Speed with Quality, Ownership Mindset, and Customer Outcomes.

- **We are a platform team.** Our consumers own their products, and we own the platform under them. Their milestones set our dates.
- **Reliability comes first.** Urgent blockers and company-level P1s, such as an incident or a consumer launch, come before planned work. Planned work is ranked by impact and deadline.
- **We own what we run, including on-call.** Every system has an owner who answers for its SLOs, capacity, cost and upgrades, and every paging alert reaches a named person. When a service falls below its error budget, reliability work comes before feature work.
- **Agents write the code.** From FY28 (February 2027), we use agents to write, test and improve software instead of editing code by hand. We delegate complete tasks: we set the outcome, the constraints and the acceptance criteria, then let the agent work between checkpoints. Engineers stay accountable for the design, quality, security and reliability of what they ship. The EM also uses agents to ship improvements to our code.
- **Engineers are the DRI for their own work.** We pick work from the current milestone and keep the epic up to date so stakeholders don't have to ask for status.
- **Review follows risk.** We use the R&D risk-based review model: low-risk changes merge once automated checks and Duo findings are clear, medium-risk changes need one human reviewer, and high-risk changes need a second, independent reviewer. Repositories in SOX scope keep their required reviews.
- **Our services are modular.** DIP is a service that deploys separately from the GitLab monolith.

We plan against the [GitLab Brain](/handbook/engineering/gitlab-brain/#how-we-work) process. Day-to-day practices, access and on-call are in the [internal handbook](https://internal.gitlab.com/handbook/engineering/data-engineering/analytics-platform/analytics-data-infrastructure/) (internal).

## ClickHouse Datastore

Analytics features have big data and insert-heavy requirements that are not a good fit for Postgres or Redis. [ClickHouse](https://github.com/ClickHouse/ClickHouse) is an open-source, column-oriented database that can efficiently filter, aggregate, and sum across large numbers of rows. It is GitLab's standard datastore for these features. It is not intended to replace Postgres or Redis in GitLab's stack.

On GitLab.com we run on ClickHouse Cloud. Siphon fills the analytics ClickHouse service from Postgres, the monolith syncs some data into it on a schedule, and DIP exports events into it. The scheduled syncs are a legacy path that will move to NATS and DIP. ClickHouse Cloud handles the servers, but the SLOs, capacity, cost and upgrades are ours. We are now bringing ClickHouse to [Cells](/handbook/engineering/infrastructure-platforms/tenant-scale/cells-infrastructure/).

Learn more: [ClickHouse Datastore Working Group](/handbook/company/working-groups/clickhouse-datastore/) and [ClickHouse within GitLab](https://docs.gitlab.com/development/database/clickhouse/clickhouse_within_gitlab/).

## Projects

| Project | What it is |
|---|---|
| [DIP core](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core) | The Data Insights Platform: one Go binary with ingesters, the enricher, exporters and the DIP side of the Query API |
| [Siphon](https://gitlab.com/gitlab-org/analytics-section/siphon) | Postgres CDC producers and consumers |
| [Replicated tables](https://gitlab.com/gitlab-org/gitlab/-/tree/master/db/siphon/tables) | Which Postgres tables Siphon replicates. Ships with each GitLab release |
| [DIP runbooks](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/data-insights-platform) and [Siphon runbook](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/siphon/README.md) | How we operate the platform |

Design documents: [Data Insights Platform](/handbook/engineering/architecture/design-documents/data_insights_platform/), [Siphon](/handbook/engineering/architecture/design-documents/siphon/), [Query API](/handbook/engineering/architecture/design-documents/data_insights_platform_querying_api/) and [Real-time analytics with Siphon and DIP](/handbook/engineering/architecture/design-documents/analytics_with_siphon_data_insights_platform/).

## Working with us

- [#g_analytics_platform_insights](https://gitlab.slack.com/app_redirect?channel=g_analytics_platform_insights) Slack channel (internal)
- [#data-insights-platform](https://gitlab.slack.com/app_redirect?channel=data-insights-platform) for DIP questions, and [#f_siphon](https://gitlab.slack.com/app_redirect?channel=f_siphon) for Siphon (internal)
- Open an issue in [platform-insights/general](https://gitlab.com/gitlab-org/analytics-section/platform-insights/general/-/issues)

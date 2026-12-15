---
title: "GitLab Brain"
description: "GitLab Brain turns what GitLab knows into intelligence for every person and every agent who builds."
---

## Mission

We power GitLab's intelligence for every person and every agent who builds.

## Vision

In the agent era, GitLab's advantage is what it knows: the code, the reviews, the pipelines, and the permission model that governs them. GitLab Brain turns that knowledge into a working mind: observed as it happens (events), remembered in durable infrastructure (storage), recalled instantly (search), reasoned over into insight. This is how GitLab becomes a system of intelligence.

## Organization Structure

GitLab Brain is a section with four stages. Each stage is one function of the brain: the Event Platform observes, Data Infrastructure processes and remembers, Search & Retrieval recalls, and GitLab Intelligence reasons. Each stage is made up of groups.

```mermaid
flowchart LR
    BRAIN[GitLab Brain]
    click BRAIN "/handbook/engineering/gitlab-brain/"

    BRAIN --> EP[Event Platform]
    click EP "/handbook/engineering/gitlab-brain/event-platform/"
    BRAIN --> DI[Data Infrastructure]
    click DI "/handbook/engineering/gitlab-brain/data-infrastructure/"
    BRAIN --> SR[Search & Retrieval]
    click SR "/handbook/engineering/gitlab-brain/search/"
    BRAIN --> INT[GitLab Intelligence]
    click INT "/handbook/engineering/gitlab-brain/intelligence/"

    EP --> EI[Events Instrumentation]
    click EI "/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/"
    EP --> IS[Event Ingestion]
    click IS "/handbook/engineering/gitlab-brain/event-platform/#event-ingestion"
    EP --> DC[Ontology & Data Contracts]
    click DC "/handbook/engineering/gitlab-brain/event-platform/#ontology--data-contracts"
    EP --> CA[Cost Attribution]
    click CA "/handbook/engineering/gitlab-brain/event-platform/#cost-attribution"

    DI --> DS[Data Storage]
    click DS "/handbook/engineering/gitlab-brain/data-infrastructure/#data-storage"
    DI --> MQ[Messaging & Replication]
    click MQ "/handbook/engineering/gitlab-brain/data-infrastructure/#messaging--replication"

    SR --> GSE[Search Experience]
    click GSE "/handbook/engineering/gitlab-brain/search/#search-experience"
    SR --> SI[Search Infrastructure]
    click SI "/handbook/engineering/gitlab-brain/search/#search-infrastructure"

    INT --> IE[Intelligence Engine]
    click IE "/handbook/engineering/gitlab-brain/intelligence/#intelligence-engine"
    INT --> II[Intelligence Integrations]
    click II "/handbook/engineering/gitlab-brain/intelligence/#intelligence-integrations"
    INT --> IX[Intelligence Experience]
    click IX "/handbook/engineering/gitlab-brain/intelligence/#intelligence-experience"
    INT --> AGI[Agentic Intelligence]
    click AGI "/handbook/engineering/gitlab-brain/intelligence/#agentic-intelligence"
```

## Stages

| Stage | Lead | What it owns |
|---|---|---|
| [Event Platform](/handbook/engineering/gitlab-brain/event-platform/) | {{< member-by-gitlab "abilgi" >}} | Instrumentation, ingestion, and the contracts events must meet. |
| [Data Infrastructure](/handbook/engineering/gitlab-brain/data-infrastructure/) | {{< member-by-gitlab "sripagidi" >}} | The datastores and data movement, run as internal services. |
| [Search & Retrieval](/handbook/engineering/gitlab-brain/search/) | {{< member-by-gitlab "johnmason" >}} (acting) | Search across every content type, and the indexes underneath. |
| [GitLab Intelligence](/handbook/engineering/gitlab-brain/intelligence/) | {{< member-by-gitlab "ghosh-abhinaba" >}} | The query layer, the integrations, the dashboards, and the agent. |

The section is led by {{< member-by-gitlab "siva-gl" >}}.

## Working with us

Start with the stage that owns what you need. Each stage page lists its groups, team and how to raise a request.

## How we work

We rank our bets against the R&D priority tiers: Foundational, Revenue, and Strategic. Eventing and Analytics, including cost per accepted change, are Strategic 1 priorities.

- [Portfolio and headcount planning](/handbook/engineering/gitlab-brain/portfolio-and-headcount-planning/): how we plan our portfolio, roadmap and hiring in one spreadsheet, with a template you can view or download. The sample data in it is fictional.
- [Quarterly planning](/handbook/engineering/data-engineering/quarterly-planning/): how we plan a quarter: ranked, right-sized bets inside a capacity ceiling, a 20-minute review every fourteen days, swap and deprioritize rules, and a say/do score at quarter close.
- [Priorities tracker guide](/handbook/engineering/data-engineering/priorities-tracker/): the companion reference for the tracker spreadsheet: the tabs, the Two-pager, the columns on a row, the capacity arithmetic and the checks a row must pass before plan lock.
- [Pre-mortems for launches](/handbook/engineering/data-engineering/pre-mortems/): an optional, forty-five-minute practice for surfacing launch-specific risks before the ship date. The launch DRI decides whether to run one.

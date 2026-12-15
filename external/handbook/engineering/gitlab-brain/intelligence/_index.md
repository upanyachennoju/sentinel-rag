---
title: "GitLab Intelligence"
description: "The part of GitLab Brain that reasons. Every fact about how software gets built already lives in GitLab; we turn those facts into answers you can defend."
---

## Vision

By the end of FY28, GitLab is the system of record for how software gets built and for the return on AI spend.

GitLab holds the software lifecycle end to end, on GitLab.com, Self-Managed and Dedicated: the work of people, of GitLab Duo and other AI tools, and of the Software Factory. GitLab Intelligence makes that record answer the questions leaders ask. The Software Factory is the first proof: leaders see the cost of change, how fast work ships and whether quality holds, so they know whether the factory is paying off.

GitLab Intelligence is one destination. Every view sits in one home on one framework and follows the customer's organization, by team and department as well as by group and project. Every view has a data analyst that explains what changed and helps leaders act, and every number carries its definition and source. Customers should not need a separate analytics vendor to understand their own data.

We become the best at measuring work on GitLab first. Then we bring in the planning, incident and AI tools customers use alongside it, as first-class data in GitLab Orbit and the Data Analyst Agent, so one question spans every source on the same definitions.

## Mission

Turn the system of record into a system of intelligence.

## Team

| Role | Team member |
|---|---|
| Engineering Manager | {{< member-by-gitlab "ghosh-abhinaba" >}} |
| Product Manager | {{< member-by-gitlab "jburnsgitlab" >}} |
| Product Designer | {{< member-by-gitlab "diegocapetown" >}} |

Four groups make up the stage. Each has a tech lead who owns its direction, and the engineers are listed with their group below.

## Stage Structure

GitLab Intelligence is a stage in the [GitLab Brain](/handbook/engineering/gitlab-brain/) section. The Event Platform observes, Data Infrastructure remembers, Search & Retrieval recalls. This stage reasons: it reads what the others hold and turns it into something a person can act on.

```mermaid
flowchart LR
    INT[Intelligence Integrations<br/>Third-party data and APIs]
    ENG[Intelligence Engine<br/>Semantic layer and GLQL]
    EXP[Intelligence Experience<br/>Views and insights]
    AGI[Agentic Intelligence<br/>Data Analyst Agent]
    USER([Leaders, teams and agents])

    INT --> ENG
    ENG --> EXP
    ENG --> AGI
    AGI --> EXP
    EXP --> USER
    AGI --> USER
```

### Intelligence Engine

Defines every metric once and serves it everywhere. Owns the semantic layer, the aggregation engines on the Query API that [Data Infrastructure](/handbook/engineering/gitlab-brain/data-infrastructure/) runs, and [GLQL](https://gitlab.com/gitlab-org/glql).

| Role | Team member |
|---|---|
| Tech Lead | {{< member-by-gitlab "pshutsin" >}} |
| Engineers | {{< member-by-gitlab "syarynovskyi" >}} {{< member-by-gitlab "rastonit" >}} |

### Intelligence Experience

Builds the views where intelligence surfaces. Owns the experience framework, the bespoke dashboards such as AI Impact and DORA, custom dashboards, GLQL views, and who sees which level of data.

| Role | Team member |
|---|---|
| Tech Lead | {{< member-by-gitlab "blabuschagne" >}} |
| Engineers | {{< member-by-gitlab "ekigbo" >}} {{< member-by-gitlab "apennells" >}} {{< member-by-gitlab "rcrespo3" >}} {{< member-by-gitlab "anshitbansal" >}} |

### Agentic Intelligence

Builds the Data Analyst Agent. Owns plain-language analytics, agent-built views and briefs, analytics agents over MCP, and the evaluation harness.

| Role | Team member |
|---|---|
| Tech Lead | {{< member-by-gitlab "drosse" >}} |
| Engineers | {{< member-by-gitlab "antimatter96_gitlab" >}} {{< member-by-gitlab "ansingh7" >}} |

### Intelligence Integrations

Connects GitLab Intelligence to the tools around it. Owns third-party connectors and identity resolution, the organization hierarchy, and the metrics API, exports and MCP server.

| Role | Team member |
|---|---|
| Tech Lead | {{< member-by-gitlab "pranjaljn" >}} |
| Engineers | {{< member-by-gitlab "tjain10" >}} |

## Architecture Overview

The diagrams show how analytical data moves from its sources to the surfaces that consume it.

### Current State

![Current state: usage events, PostgreSQL data replicated by Siphon, and data from Monolith workers go to raw tables in Monolith-owned ClickHouse. Raw tables feed prepared tables. The Monolith GraphQL API queries them with SQL. Dashboards and the Data Analyst Agent use GLQL or direct GraphQL. Orbit reads ClickHouse.](/images/handbook/engineering/gitlab-brain/intelligence/current-state.svg)

The Monolith owns the full path. It writes data to ClickHouse, transforms raw tables into prepared tables, and serves them through its GraphQL API. From the [Data Insights Platform](/handbook/engineering/gitlab-brain/data-infrastructure/) (DIP), it uses only [Siphon](/handbook/engineering/architecture/design-documents/siphon/), which replicates PostgreSQL data to ClickHouse.

### Desired Target State

![Desired target state: EventsDot data, PostgreSQL data replicated by Siphon, and external data from the External Ingestion service go to raw tables in DIP-owned ClickHouse. Raw tables feed prepared tables. The DIP Query API queries them. Dashboards and the Data Analyst Agent send GLQL queries directly to the Query API. Orbit reads ClickHouse. Future designs: a data enrichment service in DIP that extends Query API results, a separate authorization and access service, the External Ingestion service writing to PostgreSQL, and Orbit reading the Query API.](/images/handbook/engineering/gitlab-brain/intelligence/target-state.svg)

DIP owns ingestion, storage, data transformation and the Query API. Dashboards and the Data Analyst Agent send [GLQL](https://gitlab.com/gitlab-org/glql) queries directly to the Query API. Future designs add data enrichment in DIP and a separate service for authorization and access control.

### Key Differences in Desired Target State

- ClickHouse ownership moved from the Monolith to DIP.
- ClickHouse data transformation ownership moved from the Monolith to DIP.
- Legacy usage data pipeline is eliminated in favor of EventsDot pipeline.
- The External Ingestion service ingests external data.
- Query API is used as a single surface to query analytical data.
- GLQL is used as a unified way to express analytical queries in dashboards.
- Future design: a separate service handles authorization and access control.
- Future design: DIP handles data enrichment.

## Portal & Roadmap

Where this is going, quarter by quarter, lives in the [GitLab Intelligence portal](https://gitlab-intelligence-portal-70eb0d.gitlab.io/) (internal). Charter, roadmap and current status in one place.

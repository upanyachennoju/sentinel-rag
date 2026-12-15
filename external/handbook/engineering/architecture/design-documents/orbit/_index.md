---
title: GitLab Orbit
description: "Orbit turns GitLab data and code into one graph."
status: ongoing
creation-date: "2025-10-12"
authors: ["@michaelangeloio", "@michaelusa", "@jgdoyon1", "@bohdanpk"]
coaches: ["@ahegyi", "@shekharpatnaik", "@andrewn", "@dgruzd"]
dris: ["@michaelangeloio"]
owning-stage: "~devops::analytics"
participating-stages: ["~devops::secure", "~devops::platforms", "~devops::ai-powered"]
toc_hide: true
---

{{< engineering/design-document-header >}}

## Overview

GitLab Orbit (formerly the GitLab Knowledge Graph) turns GitLab data and code into one graph.
Agents and people query that graph to answer questions that would take many GitLab API calls.

Orbit is a **read-only mirror** of GitLab data. It enforces GitLab permissions and does not copy them:

- **SDLC data**: [Siphon](../siphon/), the replication service of the [Data Insights Platform](../data_insights_platform/) (DIP), copies the GitLab tables that Orbit needs into a data lake. The SDLC indexer turns those rows into nodes and edges.
- **Code**: the code indexer fetches repositories through GitLab and adds files, definitions, and the links between them.
- **Queries**: callers send graph queries through MCP, the Orbit CLI, the REST API, and GitLab Duo. Every request goes through GitLab first. GitLab checks who the caller is and what they can see. Orbit then compiles one bounded SQL query inside that scope. GitLab checks each result again before it goes back.

Results show the graph as of the last indexing run.

We wanted Orbit to add no operational load to GitLab. Orbit never connects to the GitLab database, and it runs every query on its own store.
Orbit runs on GitLab.com, GitLab Dedicated, and GitLab Self-Managed. It ships separately from GitLab.

```mermaid
flowchart LR
    GitLab[GitLab] -- CDC replication --> Siphon[Siphon]
    Siphon -- data lake --> CH[(ClickHouse)]
    CH <-- data lake and graph tables --> Orbit[GitLab Orbit]
    GitLab -- repository archives --> Orbit
    GitLab <-- authorized queries and result checks --> Orbit

    style GitLab fill:#333,color:#fff,stroke:#333
    style Siphon fill:#6E49CB,color:#fff,stroke:#6E49CB
    style CH fill:#FFCC00,color:#000,stroke:#FFCC00
    style Orbit fill:#FC6D26,color:#fff,stroke:#FC6D26
```

## Design documents

The design documents live with the code in the [knowledge-graph repository](https://gitlab.com/gitlab-org/orbit/knowledge-graph/-/tree/main/docs/pages/engineering).
Read them on the [Orbit engineering site](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/):

| Page | Contents |
|---|---|
| [Architecture](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/) | How data gets in, how a question gets answered, and why Orbit is built this way. |
| [Data model](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/data-model/) | The property graph and the ontology that defines it. |
| [Indexing](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/indexing/) | SDLC indexing, code indexing, schema evolution, and resiliency. |
| [Code graph](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/code-graph/) | How source files become files, definitions, and the links between them. |
| [Querying](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/querying/) | The query lifecycle and the query engine. |
| [Security](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/security/) | How each caller sees only the data that GitLab lets them see. |
| [Orbit CLI](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/architecture/orbit-cli/) | How the CLI brings Orbit to the terminal and to AI agents. |
| [Architecture decisions](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/adr/) | The architecture decision records (ADRs) and the reason for each decision. |
| [Testing](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/testing/) | How Orbit proves that a change is correct before it ships. |
| [Runbooks](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/runbooks/) | How to operate Orbit and how to restore it after a disaster. |
| [Development](https://gitlab-org.gitlab.io/orbit/knowledge-graph/engineering/development/) | How to set up Orbit on your computer, change it, and test the change. |

This page keeps only the decisions that involve other stages:

- [Delivery: Orbit and DIP ship as independent charts](decisions/01-delivery.md)

## Resources

| Resource | Location |
|---|---|
| Repository | [gitlab-org/orbit/knowledge-graph](https://gitlab.com/gitlab-org/orbit/knowledge-graph) |
| User documentation | [docs.gitlab.com/orbit](https://docs.gitlab.com/orbit/) |
| Coming soon | [Orbit Next](https://gitlab-org.gitlab.io/orbit/knowledge-graph/next) |
| Videos and demos | [About GitLab Orbit](https://gitlab-org.gitlab.io/orbit/knowledge-graph/about) |
| Team | [Orbit team](https://gitlab-org.gitlab.io/orbit/knowledge-graph/team/) |
| Primary epic | [Orbit as a Service - GA](https://gitlab.com/groups/gitlab-org/-/work_items/19744) |
| Program page | [internal handbook](https://internal.gitlab.com/handbook/engineering/r-and-d-pmo/programs/knowledge-graph-ga/) |

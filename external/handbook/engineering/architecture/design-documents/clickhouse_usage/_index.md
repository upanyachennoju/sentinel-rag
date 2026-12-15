---
title: "ClickHouse Usage at GitLab"
status: proposed
creation-date: "2023-02-02"
authors: [ "@nhxnguyen" ]
coach: "@grzesiek"
approvers: [ "@dorrino", "@nhxnguyen" ]
owning-stage: "~devops::data stores"
participating-stages: ["~section::ops", "~section::dev"]
toc_hide: true
---

{{< engineering/design-document-header >}}

## Summary

[ClickHouse](https://clickhouse.com/) is an open-source column-oriented database management system. It can efficiently filter, aggregate, and sum across large numbers of rows. In FY23, GitLab selected ClickHouse as its standard data store for features with big data and insert-heavy requirements such as Observability and Analytics. This blueprint is a product of the [ClickHouse working group](../../../../company/working-groups/clickhouse-datastore/). It serves as a high-level blueprint to ClickHouse adoption at GitLab and references other blueprints addressing specific ClickHouse-related technical challenges.

## Motivation

In FY23-Q2, the Monitor:Observability team developed and shipped a [ClickHouse data platform](https://gitlab.com/groups/gitlab-org/-/epics/7772) to store and query data for Error Tracking and other observability features. Other teams have also begun to incorporate ClickHouse into their current or planned architectures. Given the growing interest in ClickHouse across product development teams, it is important to have a cohesive strategy for developing features using ClickHouse. This will allow teams to more efficiently leverage ClickHouse and ensure that we can maintain and support this functionality effectively for SaaS and self-managed customers.

### Use Cases

Many product teams at GitLab are considering ClickHouse when developing new features and to improve performance of existing features.

During the start of the ClickHouse working group, we [documented existing and potential use cases](https://gitlab.com/groups/gitlab-com/-/epics/2075#use-cases) and found that there was interest in ClickHouse from teams across all DevSecOps stage groups.

### Goals

As ClickHouse has already been selected for use at GitLab, our main goal now is to ensure successful adoption of ClickHouse across GitLab. It is helpful to break down this goal according to the different phases of the product development workflow.

1. Plan: Make it easy for development teams to understand if ClickHouse is the right fit for their feature.
1. Develop and Test: Give teams the best practices and frameworks to develop ClickHouse-backed features.
1. Launch: Support ClickHouse-backed features for SaaS and self-managed.
1. Improve: Successfully scale our usage of ClickHouse.

### Non-goals

This blueprint does not cover individual features or their ClickHouse schemas. Those belong in each feature's own design document.

### Product roadmap

#### FY24 H2 (past)

In FY24 Q2 we began working to integrate ClickHouse with GitLab.com to support multiple features under development (see [issue](https://gitlab.com/gitlab-com/www-gitlab-com/-/issues/34299)). We did not move forward attempting to integrate with self managed at this time due to the uncertain costs and management requirements for self-managed instances. This near-term implementation will be used to develop best practices and strategy to direct self-managed users. This will also constantly shape our recommendations for self-managed instances that want to onboard ClickHouse early. As of FY24 Q3 ClickHouse is available for use with GitLab.com.

#### FY25 H1 (past)

After we had formulated best practices for managing ClickHouse ourselves on GitLab.com, we began to offer supported recommendations for self-managed instances that want to run ClickHouse themselves, similar to our [approach for Elasticsearch](https://docs.gitlab.com/ee/integration/advanced_search/elasticsearch.html#install-elasticsearch-or-aws-opensearch-cluster).

#### Current state

- ClickHouse is generally available for Self-Managed instances. On GitLab Dedicated it is in beta, and [ClickHouse Cloud can be provisioned](https://docs.gitlab.com/subscriptions/gitlab_dedicated/#clickhouse-cloud) for eligible tenants in supported regions. Features such as [GitLab Orbit](https://docs.gitlab.com/orbit/) require it.
- [Siphon](../siphon/) replicates data from PostgreSQL into ClickHouse through NATS. It is generally available on GitLab.com and rolling out to GitLab Dedicated tenants.
- The [Data Insights Platform](../data_insights_platform/) provides an abstraction for ingesting events into ClickHouse, and the [Query API](../data_insights_platform_querying_api/) is the recommended read path for applications.
- The [Data Infrastructure](/handbook/engineering/gitlab-brain/data-infrastructure/) stage in GitLab Brain owns ClickHouse operations, including its SLOs, capacity, cost and upgrades.

#### Act 2 priorities

Under the Act 2 R&D priorities, ClickHouse work is ranked by the tier it serves:

- **Foundational 1:** running ClickHouse on Cells.
- **Revenue 1:** usage reporting for monetization, and GitLab Orbit, which reads GitLab data from ClickHouse.
- **Strategic 1:** Analytics, including DORA- and VSA-style reporting and cost per accepted change, and the Eventing primitive.

The legacy GitLab Observability features (tracing, logs and metrics on the GitLab Observability Backend), one of the original ClickHouse use cases, are de-scoped and being removed as part of the [deprecation plan for divested Analytics categories](https://gitlab.com/groups/gitlab-org/-/epics/17195).

#### Long-term

We will work towards a packaged reference version of ClickHouse capable of being easily managed with minimal cost increases for self-managed users. We should be able to reliably instruct users on the management of ClickHouse and provide accurate costs for usage. This will mean any feature could depend on ClickHouse without decreasing end-user exposure.

## Best Practices

Best practices and guidelines for developing performant, secure, and scalable features using ClickHouse are located in the [ClickHouse developer documentation](https://docs.gitlab.com/ee/development/database/clickhouse/index.html).

## Cost and maintenance analysis

ClickHouse components cost and maintenance analysis is located in the [ClickHouse Self-Managed component costs and maintenance requirements](self_managed_costs_and_requirements.md).

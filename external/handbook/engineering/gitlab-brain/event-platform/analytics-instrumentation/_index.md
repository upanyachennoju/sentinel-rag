---
title: Analytics Instrumentation Group
description: "The Analytics Instrumentation group work on feature enhancements and implementing privacy focused product analytics across GitLab projects"
---

## What we do

Analytics Instrumentation builds the tooling GitLab teams use to collect product usage data in a privacy-focused manner.
The tooling covers internal events, billing events, and Service Ping.

Our charter and roadmap are in the [internal handbook](https://internal.gitlab.com/handbook/engineering/data-engineering/analytics-platform/analytics-instrumentation/) (internal).

## How we work

We operate by GitLab's [Operating Principles](/handbook/company/operating-principles/): Speed with Quality, Ownership Mindset, and Customer Outcomes.

Our working practices are on the internal handbook page [Analytics Instrumentation: How We Work](https://internal.gitlab.com/handbook/engineering/data-engineering/analytics-platform/analytics-instrumentation/how-to/how-we-work/) (internal).
That page is the single source for the board, the workflow stages, weights, labels, and what we measure.

## How to reach us

If you have any questions start by @ mentioning the product manager for the Analytics Instrumentation Group or by creating an issue in our issue board.

## Responsibilities

### Internal Events

We provide the tooling to allow for instrumentation of product usage events across GitLab's services through a system we call internal events which uses the [Snowplow event collection infrastructure](https://snowplow.io/) under the hood.
A list of all instrumented events can be found in our [metrics dictionary](https://metrics.gitlab.com/snowplow).
It is the responsibility of each engineering group to create and maintain their own events as those are domain specific, but Analytics Instrumentation is always willing to help on those issues be it via pair programming or code reviews.

We are actively monitoring the overall health of internal events via [Monte Carlo alerts and Tableau dashboards](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/monitoring_troubleshooting/#snowplow).

#### Analytics Instrumentation agents and flows

We maintain GitLab Duo Agent Platform agents and flows that help engineering groups plan, implement, and review internal events instrumentation.
For what each agent and flow does and how to start it, see [Analytics Instrumentation agents and flows](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/reference/agents-and-flows/).

### Billing Events

We provide tooling to allow for emitting billing events across GitLab's services, also via the internal events system. You can find more details in the [Usage Billing documentation](https://docs.google.com/document/d/1uJXz4PaRysMPS6yAo8V9W_gOFp4qb27a-q0VYGz1-04/edit?tab=t.0#heading=h.wgt8cuxlxai7).

### Service Ping Metrics

We're responsible to deliver a reliable [Service Ping](https://docs.gitlab.com/ee/development/internal_analytics/service_ping/) that runs every week on SaaS and Self Managed instances. Our responsiblity is tooling and automations for metric collections to set the company up for success to deliver Service Ping data to our data warehouse.
It is the responsibility of each engineering group to create and maintain their own metrics as those are domain specific, but Analytics Instrumentation is always willing to help on those issues be it via pair programming or our [office hours](https://docs.google.com/document/d/13GHTIfaPTHKh_eYXAhhCyYHHisZQvKlVNqhlo6EyqbE).
A list of all metrics can be found on [metrics.gitlab.com](https://metrics.gitlab.com/).

For questions related to a specific metric, its definition and/or implementation, please contact the Product Manager of the group which owns the metric. You can find information about the metric including its [data category](/handbook/legal/privacy/customer-product-usage-information/), whether it is considered an xMAU metric, its group designation and more in the [metric dictionary](/handbook/product/product-processes/analytics-instrumentation-guide/).
We are actively monitoring the overall health of Service Ping via [Monte Carlo alerts and Tableau dashboards](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/monitoring_troubleshooting/#monitoring-1).

### Projects

These are important projects that we maintain besides our involvement in the main GitLab codebase.

1. [Version App](https://gitlab.com/gitlab-org/gitlab-services/version.gitlab.com)
1. [Metrics Dictionary](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/metric-dictionary) and [Metrics Dictionary from Growth group](https://gitlab.com/gitlab-org/growth/product-intelligence/metric-dictionary).
1. [Snowplow Pseudonymization](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/snowplow-pseudonymization)
1. [Iglu Schema repository for GitLab](https://gitlab.com/gitlab-org/iglu)

## Team members

The following people are permanent members of the Analytics Instrumentation Group:

{{< engineering/stable-counterparts role="Analytics.+Analytics.Instrumentation" >}}

## Error budget

We maintain [UsageData API endpoints](https://docs.gitlab.com/ee/administration/settings/usage_statistics.html) under the `service_ping` feature to track events, and because of this we must monitor our [budget spend](/handbook/engineering/error-budgets/).

To investigate budget spend, see the [overview](https://dashboards.gitlab.net/d/stage-groups-analytics_instrumentation?orgId=1) and [details](https://dashboards.gitlab.net/d/stage-groups-detail-analytics_instrument?orgId=1) Grafana dashboards for Analytics Instrumentation. You can also check requests contributing to spending the budget in Kibana by filtering by the `service_ping` feature. See an [example Kibana view](https://log.gprd.gitlab.net/goto/8e82ff10-ecb8-11ec-8656-f5f2137823ba).

Note that the budget spend is calculated proportionally by requests failing apdex or failing with an error, and not by how much the target is exceeded. For example, if we had an endpoint with a set goal of 1s request duration, then bringing the request duration from 10s to 5s would not improve the budget.

## Incidents

Our incident process is in the [internal handbook](https://internal.gitlab.com/handbook/engineering/data-engineering/analytics-platform/analytics-instrumentation/) (internal).

## Out of office coverage process

An OOO coverage process helps reduce the mental load of "remembering all the things" while preparing for being away from work. This process allows us to organize the tasks we need to complete before time off and make the team successful.

Open a new issue in the [Analytics Instrumentation project](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/internal/-/issues/new?issuable_template=out_of_office_coverage_template) with the [`out_of_office_coverage_template`](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/internal/-/blob/master/.gitlab/issue_templates/out_of_office_coverage_template.md).

## Onboarding

All new team members to the Analytics Instrumentation teams are provided an onboarding issue to help ramp up on our analytics tooling. New team member members should create their own onboarding issue in the [gitlab-org/analytics-section/analytics-instrumentation/internal project](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/internal/-/issues) using the `engineer_onboarding` template.

## Quick Links

| Resource                                                                                                                          | Description                                               |
|-----------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| [Internal Analytics Docs](https://docs.gitlab.com/ee/development/internal_analytics/) | Docs for instrumenting internal analytics at GitLab |
| [Analytics Instrumentation Monitoring and Troubleshooting](monitoring_troubleshooting.html) | Information around Troubleshooting Analytics Instrumentation infrastructure|
| [Analytics Instrumentation Infrastructure](infrastructure.html) | Information about the infrastructure we run |
| [Internal Events Data Flows](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/internal-events-data-flows/) | Documentation of internal data flows across different deployment types |
| [Service Ping Data Flows](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/service-ping-data-flows/) | Documentation of service ping data flows across different deployment types |
| [Service Ping Guide](https://docs.gitlab.com/ee/development/internal_analytics/service_ping/)     | An implementation guide for Service Ping      |
| [Privacy Policy](https://about.gitlab.com/privacy/)        | Our privacy policy outlining what data we collect and how we handle it     |

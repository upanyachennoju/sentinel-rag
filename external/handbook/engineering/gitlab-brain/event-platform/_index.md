---
title: "Event Platform"
description: "Everything between an event happening in GitLab and that event sitting safely on the queue: instrumentation, ingestion, and the contracts events must meet."
---

## Scope

Event Platform is a stage in the [GitLab Brain](/handbook/engineering/gitlab-brain/) section. Everything between "an event happens somewhere in GitLab" and "that event is safely on the queue" belongs to this stage: instrumenting the application, running the ingesters, and defining the contracts events must meet. Once an event lands on the [Data Infrastructure](/handbook/engineering/gitlab-brain/data-infrastructure/) movement layer, that stage carries it from there.

## Groups

The stage has four groups.

### Events Instrumentation

Internal events, instrumentation SDKs, and the collection backend. This group's processes and references are on the [Analytics Instrumentation](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/) pages.

### Event Ingestion

This group gets events from their producers onto the message queue. That covers the Snowplow ingester, the CloudEvents ingester, and third-party integrations. The queue itself belongs to [Messaging & Replication](/handbook/engineering/gitlab-brain/data-infrastructure/#messaging--replication) in Data Infrastructure, and this group writes onto it.

### Ontology & Data Contracts

Iglu schemas, the ontology, the event taxonomy, and SDK contracts live here. The group enables rather than gatekeeps: it ships linters, CI checks, and templates so other teams can self-serve. If this ever turns into a review queue, something has gone wrong.

### Cost Attribution

The model that links usage to cost.

## Team

| Role | Team member |
|---|---|
| Engineering Manager | {{< member-by-gitlab "abilgi" >}} |

### Team members

{{< team-by-manager-slug "abilgi" >}}

## Working with us

- [#g_analytics_analytics_instrumentation](https://gitlab.slack.com/app_redirect?channel=g_analytics_analytics_instrumentation) Slack channel (internal)

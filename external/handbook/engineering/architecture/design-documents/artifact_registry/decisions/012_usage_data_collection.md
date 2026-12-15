---
title: "Artifact Registry ADR 012: Usage Data Collection"
owning-stage: "~devops::package"
description: "Decision on how the Artifact Registry collects usage data for product analytics and business intelligence across SaaS and self-managed deployments"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The Artifact Registry needs usage data for product analytics and business intelligence, and separately, billing events.
Usage data answers questions such as which formats are adopted most, how many artifacts are pushed and pulled, how storage grows, how many users use the registry, and how often virtual repositories hit their cache.

The Artifact Registry is a Go service outside the Rails monolith ([ADR-006](006_technology_stack.md)).
The primary GitLab instrumentation framework, [Internal Event Tracking](https://docs.gitlab.com/ee/development/internal_analytics/), is built on Snowplow around the monolith.
Snowplow events flow from a collector through a pipeline that pseudonymizes them, into the Snowflake warehouse.
[LabKit v2](https://gitlab.com/gitlab-org/labkit) provides a native Snowplow tracker, the recommended path for Go services.
It sends events in the background, in batches, with retries.
Other satellite services, such as AI Gateway and the GitLab Language Server, already send events to Snowplow directly.

Collection has to work on every deployment: GitLab.com, Self-Managed and GitLab Dedicated.

## Decision

**The Artifact Registry uses the LabKit v2 Snowplow tracker as its only usage data mechanism, and sends events from the service straight to a Snowplow collector.**
Each event records something that happened, such as a push, a pull or a delete.
Usage data is best effort.
Billing is not usage data and must be reliable, so it follows its own rules ([Billing events](#billing-events)).

Usage data is always on for GitLab.com.
Self-Managed and Dedicated send it by default, and an administrator can opt out.

Aggregated metrics, for example through Service Ping, are out of scope ([Service Ping for opt-out instances](#service-ping-for-opt-out-instances)).
Operational metrics, such as request latency and error rates, are not usage data, and this ADR does not cover them.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Events go straight to Snowplow.** On every deployment, the service sends its analytics events to the GitLab Snowplow collector itself. No analytics event goes through Rails or another service. | Yes: analytics events leave the service only for its configured collector |
| 2 | **Analytics is best effort.** Tracking runs in the service's own process and waits on no other service, so a slow or failed collector never slows or fails a request. An analytics event lost to a restart or an outage is accepted. | Yes: a request completes the same way whether the collector answers, stalls or is down |
| 3 | **The opt-out stops analytics, not billing.** An instance that opts out sends no analytics event. Billing events ignore the opt-out. | Yes: with the opt-out set, no analytics event leaves the instance, and billing events still do |
| 4 | **No billing event is lost silently.** Billing delivery survives process restarts and collector outages, and a re-sent event keeps its event ID, so it is counted once. On GitLab.com, delivery holds only while the billing pipeline still accepts an event. Usage the pipeline no longer accepts is not sent again: it moves to a later event, or the service reports it as lost. One gap is accepted: when expiring records fails part-way, the service reports only the failure, not the usage that the failed attempt already expired. A second gap is accepted: redirected egress, read from storage and CDN logs after its period closes, does not bill a log entry that reaches the meter after its period was read, and the meter alerts only when the late bytes it detects pass a stated share of the bytes ingested over a stated window. On connected Self-Managed and Dedicated, Rails delivers the events, and delivery holds only while the billing pipeline still accepts an event, and the instance logs each failed send and each day the job could not hand to the client inside its window. | Yes: on GitLab.com, a billing event queued before a restart or during an outage is delivered afterwards, with its original event ID, only while the billing pipeline still accepts an event. Usage the pipeline no longer accepts is not sent again, and moves to a later event or is reported as lost, except when expiring records fails part-way, when only the failure is reported. Redirected egress whose log entry reaches the meter after its period was read is not billed, and the meter alerts once the late bytes it detects pass the stated share. On connected Self-Managed and Dedicated, a record re-sent inside the billing pipeline's window keeps its event ID, and the instance logs each failed send and each day the job could not hand to the client inside its window |
| 5 | **Billing travels apart from analytics.** On GitLab.com, billing events go on a separate tracker to an authenticated billing collector. The service builds its own [`billable_usage`](https://gitlab.com/gitlab-org/iglu/-/tree/master/public/schemas/com.gitlab/billable_usage/jsonschema) context instead of using LabKit v2's billing API. | Yes: on GitLab.com, billing events reach only the billing collector, and analytics events never do |
| 6 | **Every analytics event carries both contexts.** [`gitlab_standard`](https://gitlab.com/gitlab-org/iglu/-/tree/master/public/schemas/com.gitlab/gitlab_standard/jsonschema) holds the universal identity and environment fields, so the events land in the same warehouse columns as the monolith's. [`artifact_registry_context`](https://gitlab.com/gitlab-org/iglu/-/tree/master/public/schemas/com.gitlab/artifact_registry_context/jsonschema) holds the AR-specific dimensions, such as the format and the repository kind. An event-specific one-off goes in the event's own payload. A recurring AR-specific dimension that needs its own warehouse column extends `artifact_registry_context` in a new minor version. | Partly: every event carries both contexts; where a new dimension belongs is a judgment |
| 7 | **Identifiers are stable.** Analytics events name the organization by its UUID, never by its integer ID, because the service stores only the UUID ([ADR-022](022_namespace_decoupling.md)). A namespace or a repository travels as its UUID, the join key, beside its readable slug or name, because a slug can change through administrative reclamation. | Yes: no analytics event carries an integer organization ID, and every analytics event that names a namespace or a repository carries its UUID |
| 8 | **The AR namespace is the metering boundary.** Analytics events carry `ar_namespace_id` in `artifact_registry_context`, and billing events carry it in `billable_usage.metadata`, so both aggregate at the same grain. The organization UUID rolls namespaces up to their organization. The billing pipeline reads only the top-level `billable_usage` fields and `metadata`, never the custom contexts, so every AR-specific billing dimension goes in `metadata`. | Yes: every billing event carries `ar_namespace_id` in its metadata, and every analytics event about a namespace carries it in its AR context |
| 9 | **A pull event reports the strongest signal its delivery mode can observe.** A proxied pull fires only after the payload copy finishes cleanly. A redirected pull fires when the service issues the redirect. The event records the mode the response actually used, not the configured one. | Yes: a proxied pull emits one event after a clean copy and none when the copy ends early, a redirect emits one when it is issued, and each event carries the mode it used |
| 10 | **Billed quantity never rests on redirect-mode pull events.** Bytes the service did not stream come from storage and CDN access logs. | Yes: billed quantities never count redirect-mode pull events |

### When a pull event fires

"Download success" is ambiguous once a response can fail after its status is committed.
In proxy mode the service streams the bytes, so it knows whether delivery completed.
Once the status is committed, a client disconnect or a storage read fault emits nothing, because a partial transfer is not a download.
In redirect mode the service hands the client a pre-signed storage or CDN URL and never sees the transfer.
Issuing the redirect is the only moment it can observe, and it counts as one pull.
Leveling proxy mode down to the redirect rule would discard a delivery signal the service holds, and leveling redirect mode up to the proxy rule is impossible.

[ADR-005](005_artifact_delivery_mode.md) lets a namespace override the instance's delivery mode, so the same artifact can be counted under either rule.
The two modes carry different confidence.
A redirect-mode pull can over-count, when the client never follows the redirect, and under-count, when one pre-signed URL serves several transfers within its lifetime or a CDN serves many clients from one origin fetch.
The event carries the mode, so analysis can separate the two; a sum across both blends the two confidence levels.
Billed quantity cannot rest on redirect-mode events: it needs storage or CDN access logs.

### Billing events

The meters differ per deployment:

| Meter | GitLab.com | Dedicated | Connected Self-Managed | Air-gapped Self-Managed (offline or legacy license) |
| --- | --- | --- | --- | --- |
| Component versions | Yes | Yes | Yes | No event. Rails pulls the service's daily component counts and includes them in the offline usage export |
| Storage | Yes | No | No | No |
| Egress | Yes | Yes | No | No |

The egress event carries the bytes sent for one namespace and one delivery mode in one usage period.
The service counts the bytes it streams itself.
It never sees a redirected transfer, so those bytes come from storage and CDN access logs, as [When a pull event fires](#when-a-pull-event-fires) requires ([ADR-029 (internal)](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/artifact_registry/decisions/029_egress_metering/)).

The air-gapped pull is not the Service Ping API that [Service Ping for opt-out instances](#service-ping-for-opt-out-instances) rejects: it reads one stored daily count per namespace, so its cardinality and query cost stay small.

Billing keys on the namespace's billing anchor on GitLab.com ([ADR-022](022_namespace_decoupling.md)), and on the instance's `unique_instance_id` on Self-Managed and Dedicated.

### Adoption path

1. Analytics events for the core actions, such as a push, a pull, a delete and a repository create, each with both contexts.
1. Billing events for each deployment's meters, independent of the analytics phase.
1. More events and dimensions as product analytics asks for them.

## Alternatives Considered

### Do nothing

Ship without usage data or billing events.
Rejected: nothing would answer the adoption and usage questions above, and usage-based billing through GitLab Credits needs billing events.

### Route all events through Rails

The service sends every event to the monolith through an internal API, and the monolith tracks it with Internal Event Tracking.
Rejected:

- Every tracked action becomes a call to the monolith: a runtime dependency on the request path, or a job queue between the two services.
- A slow or unavailable monolith degrades or blocks tracking, while the in-process emitter depends on no other service.
- LabKit v2 sends to the same Snowplow pipeline the monolith uses, so the extra hop adds nothing.
- Other satellite services already send to Snowplow directly, and this would break that pattern.

### OpenTelemetry to ClickHouse

Follow the [CI Job Telemetry](/handbook/engineering/architecture/design-documents/ci_job_telemetry/) pattern: send OTLP traces and metrics to a collector that writes to ClickHouse, and analyze there instead of in Snowflake.
Rejected:

- CI Job Telemetry carries operational traces. Usage data is product analytics, with other queries and other consumers.
- ClickHouse is not available in every deployment, and Snowplow with Snowflake is the established product analytics stack.
- The Analytics Instrumentation team owns the Snowplow pipeline and the Snowflake warehouse, and product managers and analysts query Snowflake. ClickHouse would need new query infrastructure and data models.
- The choice stays open: if ClickHouse becomes the standard analytics store, the pipeline can reroute Snowplow events with no change to the service.

### Service Ping for opt-out instances

Besides Snowplow, expose an internal API that Rails queries during the weekly Service Ping run, for aggregated metrics that also cover instances that opt out of Snowplow.
Rejected:

- Service Ping sends one number per metric per week. The service's dimensions, such as format, repository kind, authentication method, organization and upstream type, multiply into many metric variants once crossed. Service Ping would either flatten them or need hundreds of pre-aggregated metric definitions. Snowplow stores the dimensions with each event.
- Computing the metrics in SQL would scan, on every cycle, tables that are partitioned by namespace and grow to billions of rows on GitLab.com ([ADR-007](007_database_schema.md), [ADR-003](003_system_requirements.md)). The warehouse already has the same data, without touching the production database.
- Redis counters instead of SQL would add an operational dependency, with expiry and recovery after a flush, and an instrumentation point on every push and pull. Snowplow already captures the same data there.
- The metric definitions live in the monolith, so every change needs the monolith team.
- Customers who opt out chose not to share data. The gap is bounded and matches their intent.
- A later ADR can revisit this if product needs aggregated coverage of opt-out instances, once opt-out rates are known.

## Consequences

### Positive

1. Event-level analytics with no new infrastructure: the existing Snowplow pipeline and Snowflake warehouse.
1. One mechanism and one code path, with no coordination with Rails for analytics.
1. Privacy by default: events pass through the existing pseudonymization pipeline.
1. Analytics can roll up by Organization, through its UUID, in line with the Organization-anchored architecture ([ADR-001](001_organizations_as_anchor_point.md)).
1. Billing-ready: the `billable_usage` context gives usage-based billing through GitLab Credits the fields it needs, such as realm, unit of measure and quantity.

### Negative

1. The context schemas live in the GitLab schema registry, outside this repository. A context change must be published there before events that use it pass validation.
1. Instances that opt out send no analytics, though their billing events still flow. This is acceptable, given the customer's explicit choice. If product needs aggregated coverage of those instances, a Service Ping integration can follow in a later ADR.
1. The emitter buffers analytics events in memory, so a restart or an overflow loses them. That is acceptable for analytics, not for billing. The emitter's metrics show overflow and drop rates.

## References

- [LabKit v2 Snowplow tracker](https://gitlab.com/gitlab-org/labkit/-/tree/master/v2/events/snowplow)
- [Event data collection for Self-Managed and Dedicated](https://docs.gitlab.com/administration/settings/event_data)
- [Customer Product Usage Information](/handbook/legal/privacy/customer-product-usage-information/)
- [Internal Events Data Flows](/handbook/engineering/gitlab-brain/event-platform/analytics-instrumentation/internal-events-data-flows/)

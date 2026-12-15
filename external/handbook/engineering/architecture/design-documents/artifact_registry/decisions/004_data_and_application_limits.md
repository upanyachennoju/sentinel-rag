---
title: "Artifact Registry ADR 004: Data and Application Limits"
owning-stage: "~devops::package"
description: "Limits for storage, artifact size, API rate, and entity counts in the Artifact Registry"
toc_hide: true
---

## Context

The Artifact Registry needs explicit limits to stay stable, prevent abuse, and keep resource consumption predictable. Without them, a few tenants can degrade service for everyone, and CI/CD workloads make traffic highly spiky ([ADR-003](003_system_requirements.md)). Limits govern how much data and how many operations are allowed at any time; how long data is kept is retention ([ADR-010](010_data_retention.md)).

This ADR distinguishes three types of constraints:

- **Limits** protect stability and security per request or per time window, and are not tied to billing: artifact size, API rate, entity counts.
- **Quotas** constrain aggregate consumption: storage per namespace.
- **Policies** are business logic that controls access, such as an IP allowlist or blocked users. They are evaluated before limits and quotas, and are out of scope here.

The Artifact Registry targets GitLab.com scale: thousands of API requests per second, tens of petabytes stored, and millions of artifacts per large organization ([ADR-003](003_system_requirements.md)). Limits must be high enough for legitimate enterprise workloads and low enough that no single namespace can destabilize the service. Where applicable, they align with the Package Registry and Container Registry, so GitLab registries behave consistently.

## Decision

**The Artifact Registry enforces quotas and limits at the namespace level, its tenancy and partition boundary, across four dimensions: storage (quota), artifact size (limit), API rate (limit), and entity counts (limit). Plan-tier defaults for rate limits come from the billing anchor (the organization), but every limit and quota is enforced and measured per namespace. An organization that owns multiple namespaces is billed for the sum of their usage; there is no cross-namespace deduplication or pooling.**

Every installation type uses the same defaults, except rate limits on GitLab.com, where each plan tier sets its own. On Self-Managed, administrators can override limits at the instance level, except caps the service holds as constants.

Limits live in the Artifact Registry service's own configuration, with per-namespace values as a first-class property.

**Open questions:** how plan-tier defaults reach the service, since a static configuration cannot inherit them from the namespace's billing anchor, and where the storage quota is configured.

### Storage Quota

Storage is the deduplicated total of a namespace's unique blobs, with deduplication scoped per namespace ([ADR-002](002_storage_deduplication_scope.md)).

The storage quota is a safety limit against abuse, not a billing control: it is the same for every plan, and no purchase changes it.
Storage is billed per GB through GitLab Credits ([ADR-012](012_usage_data_collection.md)).
Billing enforcement is separate from the quota: a plan lapse suspends the namespace to read-only ([ADR-010](010_data_retention.md#subscription-expiration)), and reaching the usage limit gives the usage-limit block ([ADR-010](010_data_retention.md#usage-limit-block)).

The quota is checked before an upload is accepted: a namespace at or over it has the upload rejected. Usage is updated after an upload completes, so concurrent uploads can each pass the check and together overshoot the quota by a small margin. This is accepted, because strict enforcement would serialize uploads, which conflicts with the concurrency targets in [ADR-003](003_system_requirements.md). The overshoot is bounded by the number of concurrent uploads.

### Artifact Size Limits

Each format sets a maximum size per artifact. Size is counted from the bytes read from the request body, never from the `Content-Length` header, which clients can omit or misreport; once the count exceeds the limit, the request is rejected.

In-flight upload sessions are capped per user and per namespace. Idle upload sessions time out, and their partial data is discarded. This mitigates slow-rate denial-of-service attacks, such as Slowloris, and keeps idle sessions from holding resources.

### Rate Limits

A request over its rate limit is rejected with HTTP 429 (Too Many Requests) and a `Retry-After` header.

Per-namespace limits are the primary protection. Per-user limits are a second layer that stops one user from consuming a namespace's whole allowance, and IP-based limits are the outermost layer.

On GitLab.com, defaults depend on the plan tier, and a namespace can have its own limits, set as a first-class property of the configuration rather than as an exception. A single global default would not work: a value high enough for the heaviest legitimate users effectively disables rate limiting for everyone else.

CDN and Runway limits on GitLab.com complement the application's limits but do not replace them.

### Entity Count Limits

Entity count caps, such as repositories per namespace per format, upstream sources per virtual repository, or versions and tags per package, are checked at write time. A write that would exceed a cap is rejected with a client error. Counts are not serialized, so concurrent writes may overshoot a cap slightly.

The version count includes soft-deleted versions until the lifecycle purger hard-deletes them, so deleting and republishing cannot get around the cap.

## Consequences

### Positive

1. **System stability**: runaway workloads cannot destabilize shared infrastructure.
1. **Predictable performance**: bounded entity counts and proxy-chain depth keep metadata queries fast.
1. **Fair multi-tenancy**: namespace-scoped limits and quotas distribute resources across tenants.
1. **Clear expectations**: documented limits let customers plan, and are a prerequisite for meaningful SLOs.

### Negative

1. **Customer friction**: legitimate high-volume workloads may hit defaults and need an increase.
1. **Operational overhead**: monitoring usage and handling increase requests is ongoing work.
1. **Eventually consistent accounting**: usage may be briefly stale after a large upload.
1. **Tuning**: defaults are initial estimates that production traffic will adjust.

## Alternatives Considered

### Alternative 1: No Explicit Limits (Trust Fair Use)

Rely on monitoring and reactive intervention rather than proactive limits.

#### Positive

- No customer friction or limit-tuning overhead

#### Negative

- A single misbehaving tenant can degrade service for all customers
- Reactive intervention is slower than automatic enforcement
- No clear basis for customer communication during incidents

**Why rejected:** At GitLab.com scale, reliable multi-tenancy needs proactive limits. The Container Registry's lack of per-organization limits contributed to [operational complexity](https://gitlab.com/gitlab-org/container-registry/-/issues/1242).

### Alternative 2: Instance-Level Limits Only

Apply limits globally at the instance level rather than per namespace.

#### Positive

- Simpler to implement and reason about

#### Negative

- Does not stop one large namespace from consuming the instance's capacity
- Cannot attribute usage to namespaces for billing and capacity planning

**Why rejected:** Fair multi-tenancy on GitLab.com needs per-namespace limits. The billing anchor ([ADR-022](022_namespace_decoupling.md)) still aggregates its namespaces' usage.

### Alternative 3: Limit at CDN/Load Balancer Only

Enforce all rate limits at the CDN or load balancer (Cloudflare) rather than in the application.

#### Positive

- Offloads rate-limit computation and rejects throttled requests sooner

#### Negative

- Applies to GitLab.com only; Self-Managed would have no equivalent
- Cannot enforce per-namespace limits without complex CDN configuration

**Why rejected:** Only application-layer limits enforce consistently on every installation type. CDN-layer limits can complement them for IP-based throttling but cannot replace them.

## Rollout

On GitLab.com, rate limits and quotas are adopted in three phases:

1. **Observe**: limits only emit metrics and log warnings, for at least one milestone, to set initial defaults from real traffic.
1. **Warn**: requests over a limit are still served, with warning headers that tell clients they are approaching it.
1. **Enforce**: limits reject requests, with defaults adjusted from the first two phases.

## References

- [Rate Limiting Architecture Blueprint](/handbook/engineering/architecture/design-documents/rate_limiting/) - Defines the distinction between limits, quotas, and policies
- [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md) - Organization as the primary resource boundary
- [ADR-002: Storage Deduplication Scope](002_storage_deduplication_scope.md) - How deduplicated storage is measured
- [ADR-003: System Requirements](003_system_requirements.md) - Scale targets
- [Package Registry Rate Limits](https://docs.gitlab.com/administration/settings/package_registry_rate_limits/) - Existing rate limit defaults used as baseline
- [Container Registry Rate Limiting Spec](https://gitlab.com/gitlab-org/container-registry/-/blob/master/docs/spec/gitlab/rate-limiting.md) - The rate limiting approach the Artifact Registry reuses as a pattern

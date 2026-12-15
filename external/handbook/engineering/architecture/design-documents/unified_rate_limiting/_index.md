---
title: "Unified Rate Limiting Architecture"
description: "Technical design for unifying application-level rate limiting through labkit in three phases: application unification, externalized configuration, and a dynamic external service."
status: ongoing
creation-date: "2026-04-30"
authors: [ "@reprazent" ]
coaches: [ "@andrewn" ]
dris: [ "@reprazent", "@donnaalexandra" ]
owning-stage: "~devops::platforms"
participating-stages: []
toc_hide: true
---

<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

Application-level rate limiting in GitLab needs a single configuration model
that works across all implementations (RackAttack, ApplicationRateLimiter, and
future services). This document describes how we get there in three phases,
using [labkit](https://gitlab.com/gitlab-org/labkit) as the shared SDK:

1. Route existing rate limiting (RackAttack, ApplicationRateLimiter) through
   labkit without breaking changes. Configuration still comes from the database
   or is passed in by the application.
2. Add configuration that labkit loads: contract files for the defaults, and
   overrides that a host supplies from a database table or a file. Overrides replace the
   application defaults. The format follows the protobuf schema from
   [LabKit Configuration Management](../labkit_configuration/). Per-plan and
   per-namespace rules become possible here.
3. Add an external service that returns rules per-request, based on the
   identifier. This is what allows per-customer customization and rules that
   change without a deploy.

This builds on the [Next Rate Limiting Architecture](../rate_limiting/) blueprint and the [Simplifying Rate Limiting Configuration](../rate_limiting_simplification/) design document. Implementation is tracked in [Rate Limits: Platform & framework delivery](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/1534), with one child epic per phase ([Tracking](#tracking)).

## Motivation

Rate limiting in the GitLab application is spread across RackAttack,
ApplicationRateLimiter, and several smaller implementations. Each has its own
configuration mechanism, its own counting, and its own observability story. In
practice this means you can't configure all rate limits the same way, dry-run
and bypass behavior varies, new endpoints ship without limits, and during
incidents nobody can quickly tell what's throttled and why.

The [Simplifying Rate Limiting Configuration](../rate_limiting_simplification/)
document describes an earlier phased approach, in which the edge network was
Phase 1 and is complete. This document numbers its own phases: Phase 1 is
application-level unification, Phase 2 is externalized configuration, and
Phase 3 is the dynamic external service.

## Phase 1: Application-Level Unification

All application rate limiting goes through a single API in `labkit-ruby`. The
caller (rack middleware or application code) constructs an identifier, passes it
to labkit with a set of rules, and gets back a result. Existing configuration
(ApplicationSettings, env vars, hardcoded defaults) keeps working. The caller
resolves its own configuration and passes it in.

*Unlocks:* one consistent way to define and observe limits across the
application. Adding or changing a rule still takes a code change and a
deployment, but every limit now behaves and is instrumented in the same way.
Old limits are migrated, new limits automatically get the same benefit.

### 1.1 The labkit rate limiting API

`Labkit::RateLimit::Limiter` is the main entry point. Build one per rate
limiting checkpoint (at boot, not per-request) and reuse it. The internal
`Evaluator` is cached.

```ruby
limiter = Labkit::RateLimit::Limiter.new(
  name: "rack_request",
  rules: [...]
)

result = limiter.check(identifier)
```

Three operations make up the surface: `check` counts and returns a decision,
`peek` returns the same decision without counting, and `clear` discards a
limiter's state for one identifier (see [1.5](#15-action-semantics)).

The `name` is prepended to all Redis counter keys, so different limiters within
a service never share counters. Limiter names are static per-application
configuration, declared in that service's `available_limiters` (Phase 2), so two
limiters in the same service cannot accidentally collide.

Names can repeat across services: `rack_request` may exist in several, and that
is harmless. Each service counts in its own Redis storage (for GitLab Rails,
the dedicated rate-limiting Redis), so a shared name never means a shared
counter.

### 1.2 Language SDKs

The SDK is not Ruby-specific. Each supported language gets a native SDK with the
same model: build a limiter once, construct an identifier per request, call
`check`, then act on the result. The examples in this document use Ruby for
brevity, but the Go API should mirror them. Both SDKs read the same
configuration files (Phase 2) and talk to the same external service (Phase 3),
so a rule defined once does the same thing whichever language calls it.

<table>
<thead>
<tr><th width="50%">Ruby (<code>labkit-ruby</code>)</th><th width="50%">Go (<code>labkit/v2/ratelimit</code>)</th></tr>
</thead>
<tbody>
<tr>
<td>

```ruby
limiter = Labkit::RateLimit::Limiter.new(
  name: "rack_request",
  rules: [
    Labkit::RateLimit::Rule.new(
      name: "authenticated_api",
      characteristics: [:user],
      limit: 200,
      period_s: 60,
      action: :limit
    )
  ]
)

result = limiter.check(
  user: "user:123",
  request_type: "api"
)

case result.action
when :block then render_429
when :allow then # proceed
end
```

The Ruby SDKs also offer a `check!` convenience that raises for call sites that prefer to
let a middleware at the edge of the application render the `429`. For the first
Rails iteration we handle the result and the response codes ourselves at the
call site (see [1.6](#16-result-object)), and adopt `check!` where the call
sites allow it.

</td>
<td>

```go
limiter := ratelimit.New(ratelimit.Config{
    Name: "rack_request",
    Rules: []ratelimit.Rule{
        {
            Name:            "authenticated_api",
            Characteristics: []string{"user"},
            Limit:           200,
            Period:          60 * time.Second,
            Action:          ratelimit.ActionLimit,
        },
    },
})

result, err := limiter.Check(ctx, ratelimit.Identifier{
    "user":         "user:123",
    "request_type": "api",
})

switch result.Action {
case ratelimit.ActionBlock:
    renderTooManyRequests(w)
case ratelimit.ActionAllow:
    // proceed
}
```

</td>
</tr>
</tbody>
</table>

Defining rules programatically rather than through configuration should be the exception, not the rule. But we have to support this in order not to break self-managed configurations that might have config in the database for this.

### 1.3 Identifier

The identifier is a key-value hash built by the caller with whatever it knows
about the request. Different limiters have different shapes:

**Rack middleware:**

```ruby
{
  request_type: "api",
  user: "user:123",        # or "<anonymous>" for unauthenticated
  ip: "203.0.113.42",
  path: "/api/v4/projects/1/merge_requests",
  namespace: 345,
  namespace_plan: "premium",
  endpoint: "GET /api/v4/:id/merge_requests"
}
```

**ApplicationRateLimiter:**

```ruby
{
  user_id: 42,
  project_id: 789,
  namespace_id: 345
}
```

`<anonymous>` uses angle brackets so it can't collide with a real username.
Unauthenticated rules match on `user: "<anonymous>"` and count by `[:ip]`.
Authenticated rules don't match that value, so they act as a fallback and count
by `[:user]`.

### 1.4 Rules and matching

Each rule has:

- **`name`** — stable identifier used in Redis keys, logs, and metrics
- **`match`** — key-value pairs that must all be present in the identifier for
  the rule to apply. Supports equality matching and regex matching via a
  `Matcher` object
  ([#28855](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28855)).
  The Matcher design uses explicit operators (`{ eq: ... }`, `{ re: ... }`) to
  ensure YAML-round-trippability across languages ([2.3](#matching)).
- **`characteristics`** — identifier keys used to derive the Redis counter key.
  The limiter name is always prepended.
- **`limit`** — the threshold. Can be a static integer or a callable (resolved
  at check time) for database-backed values.
- **`period_s`** — the time window in seconds. Can also be a callable.
- **`action`** — what the rule does, `limit`, `log` or `skip` (see
  [1.5](#15-action-semantics)).
- **`ban_for_s`** — optional. On a counting rule, how long to keep blocking once
  the limit is crossed (see [1.5](#15-action-semantics)).

### 1.5 Action semantics

Each rule has an `action` that describes what it does. The result returned to
the caller describes the outcome: what the caller should do.

| Rule action | What it does | Exceeded? | Result action | Terminating? |
|---|---|---|---|---|
| `limit` | Count against the limit | No | `allow` | No — continue to next rule |
| `limit` | Count against the limit | Yes | `block` | Yes — stop evaluation |
| `log` | Count against the limit (observability only) | No | `allow` | No — continue |
| `log` | Count against the limit (observability only) | Yes | `allow` | No — continue |
| `skip` | Don't count (bypass) | N/A | `allow` | Yes — stop evaluation |

A terminating action stops rule evaluation. Non-terminating actions continue
to the next matching rule.

Multiple `:limit` rules in a single limiter means all of them must pass for the
request to go through (e.g., a per-org limit and a per-user limit). A `:log`
rule can shadow-test a lower threshold without affecting the `:limit` rules
after it. A `:skip` rule at the top of the list handles bypasses.

Rules are evaluated in order. Put more specific rules before less specific ones.

#### Bans: blocking for longer than the window

Some limits need to cost more than a window. Repeated failed authentication is
the motivating case: ten bad passwords in a minute should not buy a fresh
allowance the minute after.

A rule may carry `ban_for_s` alongside its `limit` and `period_s`. It is a
modifier on the counting actions rather than an action of its own, so it
composes with `limit` and `log` the way everything else does:

| Rule action | With `ban_for_s` | Exceeded? | Result action | Terminating? |
|---|---|---|---|---|
| `limit` | Count, unless a ban is already in force; on crossing the limit, start a ban | Yes, or a ban is in force | `block` | Yes — stop evaluation |
| `log` | Same accounting as `limit`, including writing the ban | Yes | `allow` | No — continue |

A ban is separate state from the counter, with its own lifetime. Once started,
the caller is blocked for `ban_for_s` seconds even after the counting window has
expired and the counter is gone. That is the point of it: the counter answers
"how many in the last minute", the ban answers "and you are out for the next
fifteen".

Three consequences worth stating:

- **A ban suppresses counting.** While a ban is in force the rule blocks without
  incrementing, so a caller cannot extend its own ban by continuing to retry and
  the ban lifts at a predictable time.
- **`reset_at` reports the ban expiry, not the window.** While banned, that is
  when the caller may usefully retry.
- **The count can sit below the limit while the ban holds.** Once the window
  expires the counter is gone but the ban is not, so `exceeded` follows the ban
  rather than the count.

Bans are the first state a limiter holds that a caller may need to end early: a
successful login should discard the failures before it. Counters otherwise only
disappear when their window expires, so the SDK exposes `clear(identifier)`,
which drops a limiter's counters and any ban for one identifier, shadow bans
included. It is scoped to the limiter and the identifier rather than to a
single rule, because a caller clearing state after a success knows who
succeeded, not which rules matched on the way in.

**A shadow does the real accounting.** A `log` rule with `ban_for_s` counts,
writes its own ban, and stops counting while that ban holds, exactly as the
`limit` version would. The only thing it skips is the blocking. So the numbers
it produces are what enforcement would have produced, rather than an
approximation of them.

One divergence is worth knowing when reading shadow data. A success calls
`clear`, which drops the shadow ban, where under enforcement that success could
not have happened because the caller would have been refused. Shadow bans
therefore end early whenever anyone behind that identifier authenticates
successfully, which matters most on shared addresses: enforcement would lock
out the legitimate user, and the shadow quietly clears itself instead. A shadow
understates impact rather than overstating it.

### 1.6 Result object

The result carries the outcome and the resolved values:

```ruby
result = limiter.check(identifier)

result.action               # :allow or :block — what the caller should do
result.exceeded?            # whether the count exceeded the limit
result.rule                 # the most constraining evaluated Rule
result.error?               # true if Redis was unavailable (fail-open)
result.info.resolved_limit  # the resolved limit as Integer
result.info.resolved_period # the resolved period in seconds as Integer
result.info.reset_at        # when the caller may retry
```

The resolved values hang off `info`, which is `nil` on a result that carries no
counters, such as a `skip` or an error.

`reset_at` is the end of the counting window, except while a ban is in force,
where it is the ban expiry. That is the time a caller should wait for, so it is
what a `Retry-After` header should be built from.

The caller is responsible for handling the result. For example:

```ruby
result = limiter.check(identifier)
case result.action
when :block then render_429
when :allow then # proceed
end
```

Eventually, labkit should ship default handlers for the common cases: a rack
middleware that returns 429 with `RateLimit-*` headers, a gRPC interceptor, and
a Sidekiq middleware. These are also natural places for generic resource-scoped
limits (e.g., db_duration_s per user, gitaly score per user) that guard against
runaway consumption without per-endpoint tuning. Until then, callers handle the
result themselves.

### 1.7 Configuration passthrough

We cannot break self-managed installations. So configuration is passed at the
call site: the caller resolves limits from existing sources (ApplicationSettings,
env vars, hardcoded defaults) and passes them to labkit as rules.

`limit` and `period_s` on a rule can be callables. This lets database-backed
settings resolve at check time without rebuilding rule objects:

```ruby
Rule.new(
  name: "authenticated_api",
  limit: -> { ApplicationSetting.current.throttle_authenticated_api_requests_per_period },
  period_s: -> { ApplicationSetting.current.throttle_authenticated_api_period_in_seconds },
  characteristics: [:user],
  action: :limit
)
```

Self-managed and GitLab.com keep working: the callables read from the same
settings they always did. No limits change unless someone explicitly
reconfigures them.

Callables are Phase 1 compatibility scaffolding, not the end state. They
require labkit to invoke host code on the hot path and to have a notion of
"callable" in each language it ships in, which does not port cleanly beyond
Ruby. [2.6](#26-dynamic-limits) describes what
replaces them and how the existing ones are retired.

The plan is to replace the current `rate_limits` hash in
`ApplicationRateLimiter` with static labkit `Limiter` objects as the single
source of truth
([#29054](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29054)).

The end state takes the database out of the rate-limiting hot path, but it does
not take away the admin web-UI. Admins who prefer click-ops keep it. What
changes is where the UI writes: instead of `ApplicationSettings` rows that the
limiter reads on every request, the UI writes rows into the overrides table, and
the rows reach labkit's Redis rule store through the publish API (see [2.4](#24-redis-backed-rules-web-ui-configuration)).
Every deployment type gets the overrides table ([2.7](#27-deployment)), and the
admin web-UI comes later as a form over that table. GitLab.com also leans on the
external service. Setting-driven values keep their columns and reach the store
through the publish API ([2.6](#26-dynamic-limits)).

The broader configuration evolution is tracked in
[#28853](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28853).

### 1.8 Migration: ApplicationRateLimiter (Stage 2a)

Behind a feature flag, `ApplicationRateLimiter.throttled?` delegates to a labkit
`Limiter` instead of its internal counting strategies. The public API doesn't
change. Controllers and services keep calling `.throttled?` as before.

We migrate in cohorts of 5-10 rate limit keys. Each key gets two feature flags:
`_use_labkit_<key>` (shadow mode) and `_<key>_enforce` (enforcement). Shadow
validation needs <0.5% decision divergence over 24 hours before we flip to
enforcement.

- [#28808](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28808) — overarching migration issue with repeatable process
- [#28803](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28803) — Cohort 1 (5 keys: `pipelines_create`, `notes_create`, `search_rate_limit`, `users_get_by_id`, `user_sign_in`)
- [#28809](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28809) — Cohort 2 (remaining IncrementPerAction keys)
- [#28810](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28810) — Cohort 3 (`.peek` callers, blocked on `Limiter#peek` in labkit)
- [#28811](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28811) — Cohort 4 (IncrementPerActionedResource, blocked on Set strategy)
- [#28812](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28812) — Cohort 5 (IncrementResourceUsagePerAction, blocked on float-cost strategy)
- [#28876](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28876) — Feature flag cleanup after rollout
- [#29054](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29054) — Replace `rate_limits` hash with static labkit Limiter objects

### 1.9 Migration: RackAttack (Stage 2b)

A new middleware runs alongside the existing RackAttack middleware. RackAttack
keeps enforcing. The new middleware runs in parallel, starting in log mode.

Two limiters:

1. **`rack_request`** — all general throttles (API, web, git, packages). Authenticated vs unauthenticated is handled within rules via the `<anonymous>` sentinel and different characteristics (`[:ip]` vs `[:user]`).
2. **`rack_request_protected_paths`** — protected-path throttles only. These overlap with general throttles (a POST to a protected API path fires both), so they need independent counters via a separate limiter.

Two limiters instead of four because:

- The auth/unauth distinction is a characteristic (what you count by), not a limiter boundary
- Git throttles are mutually exclusive with API/web throttles
- Fewer feature flags (4 instead of 8)
- Generic limiters with rich identifiers make it easy to inject external configuration later ([#28853](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28853))

Tracked in [#28852](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28852).

### 1.10 Observability

**Prometheus metrics** — counter metrics are split across two granularities to
cover non-terminating rule chains:

| Metric | Type | Labels | Purpose |
|---|---|---|---|
| `gitlab_labkit_rate_limiter_checks_total` | Counter | `rate_limiter`, `action`, `matched`, `error` | Exactly one increment per `check` call, including calls that fail open. `action` is the caller-facing decision (`allow`\|`block`); `matched` and `error` are boolean flags. Low cardinality; overall rate limiting health. |
| `gitlab_labkit_rate_limiter_rule_evaluations_total` | Counter | `rate_limiter`, `rule`, `action`, `result` | One increment per rule evaluated. Captures every rule in non-terminating chains. `action` is the configured rule action (`limit`\|`log`\|`skip`); `result` is what the evaluation decided (`allow`\|`block`\|`log`\|`skip`\|`banned` — an exceeded `log` rule reports `result="log"`, and a rule whose ban is in force reports `result="banned"` whatever action it carries, so no separate `exceeded` label is needed). |
| `gitlab_labkit_rate_limiter_peeks_total` | Counter | `rate_limiter`, `error` | Exactly one increment per `peek` call, including calls that fail open. `error` is a boolean flag. |
| `gitlab_labkit_rate_limiter_limit` | Gauge (`:max`) | `rate_limiter`, `rule` | Configured threshold. |
| `gitlab_labkit_rate_limiter_period_seconds` | Gauge (`:max`) | `rate_limiter`, `rule` | Configured period. |

> **Implementation note:** The metric split is implemented via
> [#29519](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29519),
> refining the proposal from
> [#29052](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29052):
> the per-check counter is a new metric (`checks_total`) rather than a
> reshaped `calls_total`, because prometheus-client-mmap allows only one
> label signature per metric name — the old and new shapes cannot be emitted
> side by side, so the new name keeps the rollout additive. The pre-split
> counters `calls_total` and `errors_total` (from
> [#28798](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28798))
> were emitted alongside the new ones for one release, then removed in a
> breaking labkit release once the runbooks migration (SLI, dashboards,
> alerts) had landed and was verified working.
> `peeks_total` was added in the same release: a `peek` emits no
> `checks_total`, so removing `errors_total` would have left `peek` with no
> error metric. `clear` remains logs-only.

**Additional observability work:**

- [#28799](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28799) — Include rate limit state in existing per-request log messages
- [#28831](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28831) — Update Rate Limiting Overview dashboard
- [#28832](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28832) — Register in metrics catalog for default SLI alerts
- [#28807](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28807) — Redis cluster headroom investigation for migration
- [#28827](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28827) — Consolidate Redis operations into a single Lua EVAL call

### 1.11 Cost-aware rate limiting

A `GET /api/v4/user` and a complex GraphQL query are not the same thing, but a
simple request counter treats them equally. The `cost:` parameter on `check`
lets you count by actual resource consumption instead:

```ruby
result = limiter.check(identifier)                         # default cost: 1
result = limiter.check(identifier, cost: db_duration_s)    # cost = actual DB time
```

A rack middleware could use this to limit database time per root namespace.
After each request completes, charge whatever it actually cost:

```ruby
limiter = RESOURCE_LIMITERS[:db_utilization]
result = limiter.check(
  { root_namespace: request.root_namespace, user: request.user },
  cost: request.db_duration_s
)
```

With rules like:

```ruby
Rule.new(
  name: "db_seconds_per_namespace",
  characteristics: [:root_namespace],
  limit: 300,      # 300 seconds of DB time per period
  period_s: 60,
  action: :limit
)
```

The characteristic picks the scope (per user, per project, per namespace). The
cost picks what you're measuring. The same pattern applies to gitaly call
duration, object storage bytes, or sidekiq job weight.

When the cost isn't known before doing the work, `peek` first:

```ruby
result = limiter.peek(identifier)
if result.action == :block
  return error("rate limited, retry after #{result.reset_at}")
end

cost = do_expensive_work

limiter.check(identifier, cost: cost)
```

This can let one extra operation through (peek said "ok", but the cost turned
out to be more than expected). The next request after that will be blocked.

Take care combining `cost:` with `ban_for_s`. A single expensive call can cross
the limit on its own, and with a ban attached that earns the caller the full ban
duration rather than one rejected request. The peek-then-check pattern above has
the same edge: the operation it deliberately lets through is enough to start a
ban. Bans suit counting discrete failures, such as bad credentials, better than
they suit variable-cost resource limits.

Under the hood, `cost:` uses `INCRBYFLOAT` in the Lua EVAL
([#28827](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28827)).
`INCRBYFLOAT` with `1` behaves the same as `INCR`, so there is no separate
counting strategy for integer vs float costs.

## Phase 2: Externalized Configuration

Labkit loads configuration that overrides the application-provided defaults.
The format follows the [LabKit Configuration Management](../labkit_configuration/) design document: a protobuf schema defines the structure, and YAML is the serialization format.
Because the schema is shared, the same files load the same way in `labkit-ruby`, `labkit-go`, `labkit-rs`, and the services that consume them.
A conformance corpus proves this for every SDK ([2.8.2](#282-validation)).

*Unlocks:* adding and changing rules through configuration.
A rule change is a YAML change, not a code change.
Per-plan and per-namespace thresholds become rules that match on identifier properties.

Phase 2 ships in this order.
[gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) tracks the work.

1. The schema ([2.2](#22-available-limiters), [2.3](#23-rate-limits)) and the conformance corpus ([2.8.2](#282-validation)).
1. A file loader in `labkit-ruby`, `labkit-go`, and `labkit-rs`. Each loader fills an in-process registry that holds the rules of each limiter.
1. The GitLab monolith moves its static default rules into its `available_limiters` files ([2.8](#28-gitlab-monolith-flow)).
1. The monolith stores overrides in a table and publishes them through the publish API ([2.4](#24-redis-backed-rules-web-ui-configuration), [2.8](#28-gitlab-monolith-flow)).
1. The Redis rule store carries the published rules to every process ([2.5](#25-rule-sources-and-precedence)).

The admin web-UI ([2.4](#24-redis-backed-rules-web-ui-configuration)) and the retirement of setting-driven limits through the publish API ([2.6](#26-dynamic-limits)) build on the rule store.
They are separate work that comes after these steps.

Step 4 can ship and be tested before step 5, but it takes effect only with step 5.
Until the store exists, a publish reaches the in-process registry of the process that ran the callback and no other.
So the admin API of step 4 stays behind a feature flag until the store carries rows to every process.

### 2.1 Two kinds of configuration

There are two configuration documents:

1. **Available limiters** is the contract. It lists the rate limiters that exist, the identifier properties that a rule can match and count on, and the default rules of each limiter. Application developers declare the limiters that their code exposes and propose the defaults. The team that owns a limiter owns its contract file. It ships with the application, and other tooling can read it.
1. **Rate limits** is the shape of an override: rules that replace or add to the defaults. Where overrides live depends on the host ([2.7](#27-deployment)). The GitLab monolith keeps them in a database table and publishes them to the rule store ([2.4](#24-redis-backed-rules-web-ui-configuration)). A service without a database ships a `rate_limits.yaml` next to its code.

The monolith ships several contract files, one per owning group, under `config/rate_limits/` and `ee/config/rate_limits/`.
Labkit merges them into one contract.
A limiter is declared, with its description, in exactly one file.
A later file may list the same limiter with `available_properties`, `default_rules` and `protected_rules` only, to append to it; a second description is rejected at the contract step.
A file protects only default rules it declares, which the schema checks, and the lists of all files merge as a union.
The schema does not require `description`, so a later file passes the schema step on its own.
A rule name is unique across all files.
An EE file may append rules to a CE limiter, but it may not redefine a rule.
CODEOWNERS has one section per file, so a team approves changes to its own limiters and to nothing else.
CI validates every contract file in strict mode ([2.8.2](#282-validation)).

Labkit validates an override against the contract.
A rule can only target a limiter that exists.
A rule can only match or count on properties that the limiter lists.

Overrides hold two kinds of rules.
Operators set global rules for limiters that applications share, such as Rack middlewares and gRPC interceptors.
Service owners tune the rules of the limiters in their own service.
Teams have the freedom to manage the limits for the service they are on-call for.
Infrastructure gives input when a change has cross-cutting impact, such as more load on shared Redis or on downstream services.
Within one source, the order of the document is the evaluation order ([2.5](#25-rule-sources-and-precedence)).

An override can raise or lower a limit for a whole limiter, because it can replace a default rule that has the same name.
A contract file can list rule names under `protected_rules`; no override replaces a protected rule, with or without `force`, and its limit changes only through the contract file.
The contract step enforces this in every SDK ([2.8.2](#282-validation)): a file rule or a published rule with a protected name fails in strict mode and is dropped with a warning in lenient mode.
A contract change that protects a name ships a migration that revokes existing rows with that name ([2.4](#24-redis-backed-rules-web-ui-configuration)).
The tier-aware plan rules are protected, because their limits are tied to the plans customers pay for.
To treat one namespace differently, an operator adds a rule under a new name with a `match` on that namespace and a lower `position`, then a `skip` for that namespace after it; both run before the defaults, so the namespace never reaches the protected rule.
A rule for only part of the traffic, such as one namespace, can only add a tighter limit, because every matching rule counts.
The only way to raise a limit for part of the traffic is a `skip` rule for that traffic after the new rule.
That `skip` also bypasses every other default for that traffic, so it gets the same review as any bypass.

Teams cannot bypass a limiter freely.
The framework allows a `skip` rule because Phase 1 must keep the existing bypasses working, but a bypass affects more than the team that adds it.
On the monolith, a `skip` is a loosening change under [2.8](#28-gitlab-monolith-flow), so it needs the `force` flag and the review that comes with it.
In a service repository, CODEOWNERS on the override file gives the same review.

The bypasses that the application itself needs, such as a bypass header or a user allowlist, are not in any configuration.
They are guard rules in code.
Guard rules run before every configured rule, so configuration cannot remove them or put a rule before them ([2.5](#25-rule-sources-and-precedence)).

### 2.2 Available limiters

This document declares what each limiter enforces, when it enforces it, and its default rules.
The limiters, properties, and values in this example are illustrative.

```yaml
# available_limiters.yaml: ships with the application
available_limiters:
  pipelines_create:
    description: "Rate limit enforced before a pipeline is allowed to be created"
    available_properties: # identifier keys that match, characteristics and count_distinct can use
      - project_path
      - username
      - root_namespace_path
      - root_namespace_plan
      - sha
    default_rules: # optional: the in-application defaults
      - name: limit_pipelines_created_by_project_user_sha
        action: ACTION_LIMIT
        characteristics: [username, project_path, sha]
        limit: 10
        period_s: 60
  user_sign_in:
    description: "Enforced before a session is created for a specific user"
    available_properties:
      - ip
      - username
    default_rules:
      - name: limit_user_sign_ins_by_username
        action: ACTION_LIMIT
        characteristics: [username]
        limit: 5
        period_s: 600
        ban_for_s: 900 # the shipped default is itself a ban
  rack_request:
    description: "Enforced in the Rack middleware, for every web, API and Git request"
    available_properties:
      - ip
      - path
      - request_type
    default_rules:
      - name: limit_sign_in_attempts_by_ip
        action: ACTION_LIMIT
        characteristics: [ip]
        limit: 20
        period_s: 60
        match:
          path: { eq: /users/sign_in }
      - name: limit_rack_requests_by_ip # no match: every request the middleware sees
        action: ACTION_LIMIT
        characteristics: [ip]
        limit: 1000
        period_s: 60
```

`default_rules` holds what the application enforces by default.
A default rule uses the same `Rule` message as a rate-limit rule ([2.3](#23-rate-limits)), `match` included.
A default rule with no `match` applies to every request that the limiter sees.
That is enough for a limiter that guards a single checkpoint, such as `user_sign_in`.
A generic limiter needs more.
`rack_request` sees every request that the service handles, so one blanket number is the wrong default for it.
Its defaults carry a `match` that scopes each rule to its traffic, for example a tighter limit on `/users/sign_in` than on all other requests.

`name` is required because it is the identity of the rule.
Labkit uses it as a segment of the Redis counter key, and a higher-precedence rule with the same name replaces this one ([2.5](#25-rule-sources-and-precedence)).
A rename abandons the counters of the rule, and the name is what an override targets.

An application can ship more than one contract file, for example a base file and an edition-specific file.
A later file can add limiters, add properties to a limiter, append default rules, and protect default rules.
A later file cannot redefine a rule name.

The defaults of generic limiters, such as those in a Rack middleware or a gRPC interceptor, can live in the copier template.
When we change them, we ship a [copier migration](https://copier.readthedocs.io) that updates every consuming service on its next `copier update`.
A new shared limiter gets its defaults from the template, and each service does not write its own.
The template also generates the `rate_limits` file.

The schema lives in [`gitlab-org/protos`](https://gitlab.com/gitlab-org/protos) as package `gitlab.ratelimit.config.v1`, next to `gitlab.infrastructure.v1`.
This is the package the first version of this design named, and the package that the Dynamic Rate Limits design already imports.
protos generates the Go and Ruby code and releases each module. `labkit-rs` generates its Rust code from the same proto ([2.8.1](#281-generation-and-publishing)).
Every name in the schema, a limiter, a rule, a property or a characteristic, is a segment of the Redis counter key.
The module declares that format once as a protovalidate predefined rule, so a violation reports `string.is_name` and a change to the format cannot miss a field:

```proto
// constraint.proto, next to config.proto in the same module
syntax = "proto2"; // proto3 cannot extend a message, and prost-build does not parse editions yet

package gitlab.ratelimit.config.v1;

import "buf/validate/validate.proto";

extend buf.validate.StringRules {
  optional bool is_name = 215001 [(buf.validate.predefined).cel = {
    id: "string.is_name"
    expression: "!rule || this.matches('^[a-z0-9_]{1,64}$')"
    message: "invalid name; must match ^[a-z0-9_]{1,64}$"
  }];
}
```

This is the contract part of the schema:

```proto
syntax = "proto3";

package gitlab.ratelimit.config.v1;

import "buf/validate/validate.proto";
import "gitlab/ratelimit/config/v1/constraint.proto";

message AvailableLimiters {
  map<string, LimiterSpec> available_limiters = 1 [
    (buf.validate.field).map.min_pairs = 1,
    (buf.validate.field).map.keys.string.(is_name) = true
  ];
}

message LimiterSpec {
  string description = 1 [(buf.validate.field).string.max_len = 1024]; // set in exactly one file per limiter; the contract step enforces it
  repeated string available_properties = 2 [
    (buf.validate.field).repeated.unique = true,
    (buf.validate.field).repeated.max_items = 100,
    (buf.validate.field).repeated.items.string.(is_name) = true
  ];
  repeated Rule default_rules = 3 [(buf.validate.field).repeated.max_items = 200]; // the same Rule message as in RateLimits (2.3)
  // Names of default rules of this file that no override may replace (2.8).
  repeated string protected_rules = 4 [
    (buf.validate.field).repeated.unique = true,
    (buf.validate.field).repeated.max_items = 200,
    (buf.validate.field).repeated.items.string.(is_name) = true
  ];

  option (buf.validate.message).cel = {
    id: "limiter_spec.protected_rules_declared"
    message: "every protected rule must be a default rule of this limiter"
    expression: "this.protected_rules.all(n, this.default_rules.exists(r, r.name == n))"
  };

  option (buf.validate.message).cel = {
    id: "limiter_spec.unique_default_names"
    message: "default rule names must be unique within a limiter"
    expression: "this.default_rules.map(r, r.name).unique()"
  };

  // Default rules keep document order, so a position has no meaning there.
  option (buf.validate.message).cel = {
    id: "limiter_spec.no_position_in_defaults"
    message: "position is not allowed on a default rule"
    expression: "this.default_rules.all(r, !has(r.position))"
  };
}
```

### 2.3 Rate limits

Operators and service owners configure the rules in this document.
Each rule names the limiter it applies to, a `match` that selects the requests it covers, and the action to take.
The example shows the file shape with monolith limiters.
On the monolith the same rules are rows in the overrides table ([2.8](#28-gitlab-monolith-flow)); a service writes the file.

```yaml
# rate_limits.yaml: global rules from operators, service-scoped rules from service owners
rate_limits:
  pipelines_create:
    rules:
      - name: pipelines_create_free_plan
        description: "pipelines per project per 10 minutes for free users"
        action: ACTION_LIMIT
        characteristics: [project_path]
        limit: 100
        period_s: 600
        match:
          root_namespace_plan: { eq: free }
      - name: pipelines_create_ultimate_plan
        description: "pipelines per project per 10 minutes for ultimate users"
        action: ACTION_LIMIT
        characteristics: [project_path]
        limit: 1000
        period_s: 600
        match:
          root_namespace_plan: { eq: ultimate }
      - name: pipelines_create_per_user_hourly
        description: "limit pipelines a single user can create per hour"
        action: ACTION_LIMIT
        characteristics: [username]
        limit: 60
        period_s: 3600
      - name: pipelines_create_skip_app_defaults
        description: "skip any application-defined rules"
        action: ACTION_SKIP
  user_sign_in:
    rules:
      - name: user_sign_in_distinct_users_per_ip
        description: "distinct users attempting to sign in from a single IP"
        action: ACTION_LIMIT
        characteristics: [ip]
        count_distinct: username
        limit: 10
        period_s: 3600
      - name: user_sign_in_ban_ip_after_failures
        description: "ban an IP for 15 minutes after 10 failed sign-ins in a minute"
        action: ACTION_LIMIT
        characteristics: [ip]
        limit: 10
        period_s: 60
        ban_for_s: 900
```

The rules in the file run **after** the guard rules of the application and **before** its default rules ([2.5](#25-rule-sources-and-precedence)).
A trailing `skip` rule with no `match` matches every request.
With it, the file becomes the single source of truth for a limiter: a request that reaches the `skip` never reaches the application defaults.
Where the Phase 3 service rules sit in this order is defined in [3.1](#31-service-design).

`name` must be unique in a limiter.
A rule with the same name as an application default *replaces* that default.
A rule with a new name is *added*.
Only the name you choose decides which of the two happens ([2.5](#25-rule-sources-and-precedence)).
The rules above all use new names, so they add to the rules that the application ships.

An override replaces the whole default rule, not only the fields that it sets.
If the default has a `match` key that the override does not restate, the override applies to more requests than the default did.
Labkit logs a warning when an override drops a `match` key of the default.

The `action` decides which fields are required.
A `limit` or `log` rule needs `limit` and `period_s`.
A `skip` rule must carry none of `limit`, `period_s`, `characteristics` and `count_distinct`: it has no counter, so a threshold on it would read as a limit that never applies.
`ban_for_s` is optional on `limit` and `log` rules and not allowed on `skip` rules.
CEL constraints in the proto enforce this:

```proto
message RateLimits {
  map<string, RuleList> rate_limits = 1 [(buf.validate.field).map.keys.string.(is_name) = true];
}

// A protobuf map cannot hold a repeated value, so each limiter wraps its rules.
// In YAML this is the `rules:` key under each limiter.
message RuleList {
  repeated Rule rules = 1 [(buf.validate.field).repeated.max_items = 200];

  // The name is the rule's identity and a segment of the counter key.
  option (buf.validate.message).cel = {
    id: "rule_list.unique_names"
    message: "rule names must be unique within a limiter"
    expression: "this.rules.map(r, r.name).unique()"
  };
}

message Rule {
  // Rule identity: part of the Redis counter key, and what an override targets.
  string name = 1 [(buf.validate.field).string.(is_name) = true];
  string description = 2 [(buf.validate.field).string.max_len = 1024];
  Action action = 3 [
    (buf.validate.field).required = true,
    (buf.validate.field).enum.defined_only = true
  ];
  repeated string characteristics = 4 [
    (buf.validate.field).repeated.unique = true,
    (buf.validate.field).repeated.max_items = 10,
    (buf.validate.field).repeated.items.string.(is_name) = true
  ];
  map<string, Matcher> match = 5 [       // every entry must match; empty matches every request
    (buf.validate.field).map.max_pairs = 20,
    (buf.validate.field).map.keys.string.(is_name) = true
  ];
  optional uint32 limit = 6 [(buf.validate.field).uint32 = { gte: 1, lte: 1000000 }];
  optional uint32 period_s = 7 [(buf.validate.field).uint32 = { in: [1, 15, 30, 60, 180, 300, 600, 900, 1800, 3600, 28800, 86400] }];
  string count_distinct = 8 [          // count unique values of this property
    (buf.validate.field).string.(is_name) = true,
    (buf.validate.field).ignore = IGNORE_IF_ZERO_VALUE
  ];
  optional uint32 ban_for_s = 9 [(buf.validate.field).uint32 = { gte: 1, lte: 86400 }];
  // Order within the published tier: lower runs first, ties break on name; a
  // rule without a position sorts after every rule that has one, then by name (2.5).
  // In a file and in default_rules document order applies: LimiterSpec rejects
  // it on a default rule at the schema step in both modes; a file rule fails the
  // contract step in strict mode and lenient mode ignores it (2.8.2).
  optional uint32 position = 10;

  // limit and period_s are required unless the rule only skips (ACTION_SKIP = 3).
  option (buf.validate.message).cel = {
    id: "rule.limit_requires_threshold"
    message: "limit and period_s are required unless action is skip"
    expression: "this.action == 3 || (has(this.limit) && has(this.period_s))"
  };

  // Banning on a distinct-value counter is not defined, so the two do not mix.
  option (buf.validate.message).cel = {
    id: "rule.ban_excludes_count_distinct"
    message: "ban_for_s cannot be combined with count_distinct"
    expression: "!has(this.ban_for_s) || this.count_distinct == ''"
  };

  // A skip rule has no limit to cross.
  option (buf.validate.message).cel = {
    id: "rule.ban_not_on_skip"
    message: "ban_for_s is not allowed on a skip rule"
    expression: "!has(this.ban_for_s) || this.action != 3"
  };
  option (buf.validate.message).cel = {
    id: "rule.no_counter_on_skip"
    message: "limit, period_s, characteristics and count_distinct are not allowed on a skip rule"
    expression: "this.action != 3 || (!has(this.limit) && !has(this.period_s) && size(this.characteristics) == 0 && this.count_distinct == '')"
  };
  option (buf.validate.message).cel = {
    id: "rule.count_distinct_not_characteristic"
    message: "count_distinct cannot also be a characteristic"
    expression: "this.count_distinct == '' || !(this.count_distinct in this.characteristics)"
  };
}

enum Action {
  ACTION_UNSPECIFIED = 0;
  ACTION_LIMIT = 1;
  ACTION_LOG = 2;
  ACTION_SKIP = 3;
}

// The labkit matcher vocabulary. Exactly one operator is set.
message Matcher {
  oneof op {
    option (buf.validate.oneof).required = true;
    string eq = 1 [(buf.validate.field).string.max_len = 1024];
    string ne = 2 [(buf.validate.field).string.max_len = 1024];
    string re = 3 [(buf.validate.field).string.max_len = 1024];
    string nre = 4 [(buf.validate.field).string.max_len = 1024];
    StringList one_of = 5;
    StringList none_of = 6;
    MatcherList all = 7;
  }
}

message StringList {
  repeated string values = 1 [(buf.validate.field).repeated = { min_items: 1, max_items: 100, unique: true, items: { string: { max_len: 1024 } } }];
}

message MatcherList {
  repeated Matcher matchers = 1 [(buf.validate.field).repeated = { min_items: 1, max_items: 20 }];
  option (buf.validate.message).cel = {
    id: "matcher_list.no_nested_all"
    message: "all cannot contain another all"
    expression: "this.matchers.all(m, !has(m.all))"
  };
}
```

**Guard rails.** The schema bounds every value an operator can type.
`period_s` must be one of 1, 15, 30, 60, 180, 300, 600, 900, 1800, 3600, 28800 or 86400 seconds.
These are every period the monolith's code uses today.
`limit` is at most 1,000,000, `ban_for_s` is at most 86,400, and one `RuleList` holds at most 200 rules.
Every list is capped: 200 default rules, protected rules and names to remove, 100 properties and `one_of` values, 20 `match` keys and matchers per level, and 10 characteristics.
Every free string is capped at 1,024 characters: descriptions, matcher values and patterns, and the values of `one_of` and `none_of`, which must also be unique.
Every SDK enforces these at the schema step, so a typo cannot ban an address for a year or load thousands of rules on one limiter.
Adding a period to the list is a protos release.
Admin settings such as `throttle_authenticated_api_period_in_seconds` accept any positive integer today, so an instance may hold a value outside the list.
Those settings stay in Ruby until their lambda retires through [2.6](#26-dynamic-limits), and that retirement ships a data migration that rounds existing values to the nearest preset and adds the list to the setting's validation.

#### Matching

`match` uses the operators of the labkit `Matcher`, which `labkit-ruby`, `labkit-go`, and `labkit-rs` all have.
Every operator is explicit:

| YAML | Matches when the identifier value |
|---|---|
| `{ eq: free }` | is equal to the string |
| `{ ne: free }` | is not equal to the string |
| `{ re: "^/api/" }` | matches the RE2 pattern |
| `{ nre: "^/api/" }` | does not match the RE2 pattern |
| `{ one_of: { values: [premium, ultimate] } }` | is one of the strings |
| `{ none_of: { values: [premium, ultimate] } }` | is none of the strings |
| `{ all: { matchers: [{ re: "^/api/" }, { nre: "/usage_data/" }] } }` | passes every matcher in the list |

- Every entry in `match` must pass. An empty or absent `match` matches every request.
- YAML anchors and aliases are supported for whole nodes, so a `match` shared by two rules is written once and aliased. Every SDK resolves aliases before the schema step, and the corpus case `aliased_match` covers it. Merge keys (`<<:`) are rejected at the parse step in every SDK, because they change key precedence and no SDK needs them. Psych resolves a merge key by default and the `yaml.v3` node tree keeps it as a literal `<<` key, so each SDK checks for it explicitly, and the corpus case `merge_key` covers it.
- `all` does not nest. There is no `any`, so an `all` inside an `all` is the same as one flat list, and the schema rejects it (`matcher_list.no_nested_all`). The corpus has a case for it.
- A document with a duplicate mapping key is rejected at the parse step in every SDK. `labkit-ruby` and `labkit-go` check this explicitly, because Psych and the `yaml.v3` node tree both keep the repeated key. `serde-saphyr` rejects it by default. The corpus case `duplicate_yaml_key` covers all three.
- Field names are snake_case, the names in the proto, such as `period_s` and `one_of`. Protojson also loads the camelCase form, such as `periodS` and `oneOf`. Files must use snake_case.
- A plain value, such as `root_namespace_plan: free`, is not accepted, because protojson needs the explicit form. For an action, use the enum name, such as `ACTION_LIMIT`. A lowercase name such as `limit` does not load. Protojson also accepts the enum number, such as `1`. It loads, but it is not the canonical form.
- Labkit compares identifier values as strings. A boolean fact matches `{ eq: "true" }` or `{ eq: "false" }`. A key that the identifier does not carry reads as the empty string.
- Regex syntax is RE2 in every SDK. `labkit-go` already compiles with RE2. `labkit-rs` uses the `regex` crate, which follows RE2 semantics, and also rejects syntax that other SDKs do not support. `labkit-ruby` compiles and matches the patterns of file rules with RE2, through the `re2` gem, and not with Ruby `Regexp`. Ruby `Regexp` has different semantics even for patterns that both engines accept: in Ruby, `^` and `$` match at every line break, but in RE2 they match only at the start and end of the text.

RE2 has no lookahead and no lookbehind.
When a path class needs them, the application computes the path class as a boolean fact and adds it to the identifier, for example `git_operation_continuation`.
The rule matches the fact, not the path:

```yaml
match:
  requester_plan: { eq: free }
  git_operation_continuation: { eq: "false" }
```

The regex stays in one place in the application, and the rule stays easy to read.

When the `rate_limits.yaml` above is loaded, the per-plan `pipelines_create` rules run before the default rule of the application.
Free-plan projects get 100 pipelines in 10 minutes, and Ultimate-plan projects get 1000.
The trailing `skip` makes sure that the application default never applies while the file is present.

### 2.4 Redis-backed rules (web-UI configuration)

Some self-managed admins want to keep editing rate limits from the admin
web-UI, and operators want a rule change that takes effect without a deploy.
Both are writers into the same store. We support that without putting the
database back on the hot path: store the runtime-managed rules in Redis, using the
same rule schema from [2.3](#23-rate-limits).

**The overrides table.** The GitLab monolith keeps operator overrides in a database table, modelled on feature flags: the definition ships in the repository, the state lives in the database, and one mechanism changes it on every deployment type.
A row holds the limiter, the rule as protojson, a position, the author, the reason, a created-at and a revoked-at timestamp.
The position orders the row among the published rules of its limiter ([2.5](#25-rule-sources-and-precedence)).
The table holds operator overrides only; setting-driven values take the register and publish path in [2.6](#26-dynamic-limits).
A row whose name a registered setting publishes is rejected, so the two writers never share a name; to tighten a setting-driven limit, an operator adds a rule under a new name.
That check runs when the row is written, so the MR that retires a lambda and registers its name ships a data migration that revokes any active row with that name ([2.8](#28-gitlab-monolith-flow)).

**Writers.** The writers are an admin API, a Rails console helper, and a chatops command on GitLab.com.
SREs run them from a change request, because teams have no production access.
Chatops fans out to every cell, as it does for feature flags.
None of them talks to Redis: a model callback publishes the row through the publish API below.
The rule name is supplied by the caller and is the fleet-wide identity of the override.
A row id cannot serve, because row ids differ per cell and the same change would get a different name, counter and header on each cell.
When the operator gives no name, chatops generates one once and passes the same name to every cell.
Names carry no customer identifier, so the `RateLimit-Name` header leaks nothing.
An override that replaces a default keeps the default's name.

**Revocation.** Revocation is by limiter and name, never by row id.
Setting a name that already has an active row revokes the old row and inserts the new one in one transaction.
Revoked rows are kept, so the table is the record of the names it owns.
A contract change that removes a limiter or a property, or protects a name, ships a data migration that revokes the rows that use it, the same as a lambda retirement ([2.8](#28-gitlab-monolith-flow)).

**The reconcile job.** A periodic job republishes the table, which also repairs a flushed store.
It republishes every active row, and publishes a removal for every name revoked in the last 24 hours that has no active row, in chunks of at most 200 names, in requests separate from the active rows.
The window is enough because the revoke callback already publishes the removal, and a name revoked longer ago has no published rule left to remove, not even after a flush.
It publishes one request per limiter and validates each row against the current contract first.
A row that fails, for example because a contract change removed a property it uses, is skipped with an error log and an alert, so one stale row cannot keep the other overrides off after a flush.
As a second guard, the job and the revoke path never publish a removal for a name that the publisher registry owns.
The callbacks and the job hold one exclusive lease that spans the read of the table and the publish.
A callback that cannot take the lease enqueues a retry that waits for the lease and then publishes, so a revoke that lands during a reconcile read reaches the store within seconds, not at the next run.
The job also re-reads `revoked_at` for every row under the lease just before it publishes, so a run never republishes a row revoked during its read.
The job runs every 5 minutes, and a chatops command runs it on demand during an incident.
After a flush, an override is off until the next run, so the interval bounds how long an incident tightening can stay off.
The 5 minute value is a starting point. Implementation revisits it with a pros and cons analysis.

In the monolith, the admin web-UI is a form over the overrides table: a save writes a row, and the row's callback publishes.
The UI is not a second writer of the published tier, so a UI save and a table row cannot hold the same name.
Neither talks to Redis. The publish protobuf defined in [2.6](#26-dynamic-limits) goes through labkit,
which serializes it into
the per-limiter key in the rule store ([2.5](#25-rule-sources-and-precedence)),
the same Redis instance labkit already uses for counters.

Labkit does not read those keys on every check. Rules change on a human timescale
(an admin saves a row, a service deploys a file), so a read per request
spends a round-trip re-learning what last changed hours ago. Each process holds
the deserialized documents in memory. On a short interval it reads one version
key, global to the store, and reads every document in one batched round trip
only when the version changed ([2.5](#25-rule-sources-and-precedence)). One
change makes every process read every document once, which is cheap at that
cadence.

Every writer goes through the same labkit publish API, and only labkit touches
the Redis keys. The publish API is new in this phase; labkit has no runtime
rule store today ([2.6](#26-dynamic-limits)). A host with one binary version per store seeds its file and
default tiers at init; the monolith keeps those in process
([2.5](#25-rule-sources-and-precedence)):

```mermaid
flowchart LR
    subgraph writers["Runtime rule writers (host code)"]
        tbl["Overrides table<br/>admin API, console, chatops"]
        ui["Admin web-UI save"]
        app["Application publishing<br/>database-backed values (2.6)"]
        feature["Modular feature<br/>without an admin web-UI"]
    end

    subgraph labkit["labkit (in-process)"]
        pub["publish API<br/>PublishRulesRequest (protobuf)"]
        boot["initialization"]
        chk["check()"]
    end

    yaml["rate_limits.yaml<br/>(operator-deployed)"]
    defaults["application default rules"]
    redis[("Redis rule store<br/>one LimiterRules document<br/>per limiter (2.5)")]

    tbl --> pub
    ui -- "writes a row" --> tbl
    app --> pub
    feature --> pub
    yaml --> boot
    defaults --> boot
    pub -- "upserts the<br/>published_rules tier" --> redis
    boot -- "services only: seeds the<br/>file_rules and default_rules tiers" --> redis
    redis -- "read on refresh,<br/>held in process memory" --> chk
```

A new modular feature that has no admin web-UI uses this the same way the UI
does: it calls the publish API from wherever its configuration changes — a
settings model callback, a background job, a migration.
[2.6](#26-dynamic-limits) defines the `register`/`publish_all!` pattern that
packages this up for the host. A feature with no runtime configuration at all
publishes nothing: it ships its defaults, and operators can still override
them through an override ([2.3](#23-rate-limits)).

These rules take the place of the application defaults rather than stacking on
top of them. A published  rule sharing a name with an application default overrides it, and a limiter
nobody has published rules for keeps its defaults, both through the tier
ordering in [2.5](#25-rule-sources-and-precedence). Every limiter stays
configurable from the app, and the defaults are the fallback when nothing is
configured.

To disable a rate-limiter entirely, a skip rule can be added at a level taking higher precedence than the defaults.

Labkit validates a published rule with the same schema and contract steps as a file ([2.8.2](#282-validation)), in strict mode, and rejects the publish on any failure.
The store is optional.
A host with no runtime writer seeds its rules in process and skips Redis.

This is a local version of the Phase 3 external service: the same "return the
rules for this request" idea, backed by a Redis key instead of a remote service.
We want to offer it to self-managed, but it does not block Phase 3 and the two
can ship independently.

**Migrating off the database.** Operators should not have to re-enter limits
they have already configured. The rollout backfill is the first run of the
idempotent `publish_all!` reconcile job ([2.6](#26-dynamic-limits)), not a
schema migration: it reads every registered `ApplicationSetting`-backed value,
converts each into a `Rule`, and publishes it through the same contract. A
migration writing to Redis would put Redis in the upgrade path, where a failure
is neither transactional with Postgres nor rollback-able. Once a limiter's
values are in the store, the call-site callables from
[1.7](#17-configuration-passthrough) can be retired for that limiter, and the
store keeps the values current ([2.6](#26-dynamic-limits)).

### 2.5 Rule sources and precedence

Rules come from five places:

- The application builds guard rules in code.
- The application ships default rules.
- An operator writes an override: a row in the monolith's table, or a config file in a service.
- An admin UI saves changes.
- In Phase 3, a remote service supplies rules, as defined in [3.1](#31-service-design).

Guard rules and the Phase 3 service stay separate at check time ([3.1](#31-service-design)).
A rule built in code is a `Rule` object and does not pass the schema step, which checks documents: the contract, the rate limit file and a publish request.
A `skip` built in code is not checked against `rule.no_counter_on_skip`, so it can still carry `limit`, `period_s` or `characteristics`. They do nothing on a skip.
Everything else converges on one runtime store: labkit reads rules from Redis, and every other mechanism is a *writer* into that store.

- **At initialization**, a host with one binary version per store may seed its config file and application defaults into the store. The monolith does not: canary and main share one Redis, so it keeps its contract and code defaults in process and reads only `published_rules` from the store.
- **At runtime**, the host calls the labkit publish API. The admin UI ([2.4](#24-redis-backed-rules-web-ui-configuration)) and the application that publishes database-backed values ([2.6](#26-dynamic-limits)) make the same call.

The publish contract is a protobuf message, defined in [2.6](#26-dynamic-limits).
Redis itself is never the API: the key layout is a private detail of labkit, and only labkit writes the keys.
Labkit also keeps an index of the limiters that have documents.
With it, labkit can enumerate the store and garbage-collect limiters that the application removed ([2.6](#26-dynamic-limits)).

Precedence comes from where a rule sits in the stored document, not from the code path that loaded it.
The document of each limiter keeps one slot per tier, and a writer replaces only its own tier:

```proto
// The per-limiter document labkit keeps in the rule store.
message LimiterRules {
  RuleList file_rules = 1;       // init: from rate_limits.yaml
  RuleList published_rules = 2;  // runtime: via the publish API
  RuleList default_rules = 3;    // init: from the application defaults
}
```

```plaintext
┌─────────────────────────────────┐
│ guard rules (always first)      │  ← Built in code by the application, never stored
├─────────────────────────────────┤
│ file_rules                      │  ← Written at init from a config file (services)
├─────────────────────────────────┤
│ published_rules                 │  ← Overrides table, admin web-UI, or the app (2.6)
├─────────────────────────────────┤
│ default_rules (fallback)        │  ← Written at init from the application
└─────────────────────────────────┘
```

Guard rules are the `skip` rules that the application must always keep, such as a bypass header or a user allowlist.
The application builds them in code, and they are not a stored tier.
They always run first, so configuration cannot remove them or put a rule before them.

One limiter can have default rules from two places: the contract and code.
After Phase 2, the monolith's `rack_request` has both: its plan rules move to the contract, and its setting-driven throttles stay in Ruby.
The host assembles the default list in the order it needs, and labkit imposes no order between contract rules and code rules.
The order matters, because some code defaults end with a terminating `skip` rule that claims the request for its throttle.
The monolith's protected-path and incident-management throttles claim their requests this way, so the host places them before the plan rules from the contract, as the code does today.

At check time, labkit takes the document of the limiter from its in-process copy ([2.4](#24-redis-backed-rules-web-ui-configuration)).
Labkit refreshes that copy on a short interval and does not read Redis for each request.
On each interval it reads one version key, and it reads the documents, in one batched round trip, only when the version changed.
A refresh loads the stored document in lenient mode, the same as a file ([2.8.2](#282-validation)): a rule for a limiter, a property or a matcher operator that this binary does not know, or whose name the contract protects, is dropped with a warning, and the rest of the document loads.
A refresh also drops, with a warning, a rule that fails the schema step, for example one with a `period_s` preset or an `Action` value that a newer binary published and this binary does not know.
A refresh never rejects a whole document; a file in CI stays strict ([2.8.2](#282-validation)).
The publisher validated it in strict mode against its own contract version, and canary and main read one store, so a reader must tolerate a rule written for a newer binary.
Labkit puts the guard rules first, then joins the tiers in order, so the rules of a higher tier run first.

Within the published tier, labkit orders rules by `position`, then by `name`.
Several rules can share a position, for example to group the rules of one change; ties sort by `name`.
A rule without `position` sorts after every rule that has one, ties by `name`, so the rules that `register` publishes ([2.6](#26-dynamic-limits)) behave like defaults and an operator places an override before them without touching them.
The conformance corpus covers the order.
The position travels in the `Rule` with each publish, so the order is the same on every cell and after a store flush, whatever order the writers published in.
The monolith stores the position on the override row, and chatops passes the same position to every cell.
In a file and in `default_rules`, document order applies.
A `position` on a default rule fails the schema step in both modes, because a contract file is the application's own and a schema failure is not a lenient drop case.
A `position` on a file rule fails the contract step in strict mode and is ignored in lenient mode.
A position does not enter the classification in [2.8](#28-gitlab-monolith-flow): order changes the outcome only when a `skip` rule is involved, and a `skip` rule always needs `force`.

When two tiers contain a rule with the same `name`, the rule of the higher tier wins and labkit drops the other.
The name is part of the Redis counter key, so an override inherits that counter.
A lower limit does not reset the window that requests already count against.
A rule with a different name is added next to the rules of the lower tier and does not replace them.

The file tier is above the published tier.
In a service, a file rule with the same name as a published rule replaces it.
The monolith writes no `file_rules`, so its overrides are the published tier.
A host fills the tiers it has: a service fills `file_rules` from its file and `published_rules` only when it has a runtime writer ([2.6](#26-dynamic-limits)), and the monolith fills `published_rules` only. An empty tier changes nothing, so the order is the same in every SDK.
When a file rule, a published rule and a default share one name, the file rule wins, then the published rule, then the default, and the winner runs in its own tier.

Each writer owns its names within its tier, so writes cannot overwrite each other: the table rejects a name that a registered setting publishes, and a publish is one atomic script that bumps the version key only when the stored bytes changed.
A boot that seeds the file and default tiers does not touch what the UI or the application published.
A UI save cannot displace a file rule of an operator.
In the published tier, a publish inserts or updates by rule `name`, and an update replaces the rule and its position.
To remove a rule, a writer must remove it explicitly. A later publish that omits the rule does not remove it.

If a refresh fails, labkit keeps the copy it already has, past its refresh deadline.
Serving nothing would drop every configured rule, and a short Redis problem would become a silent limit change across the fleet.
A process that never managed to read the store uses the application defaults compiled into the process.
This happens when the process starts while Redis is down.
It also happens for a limiter with no document, for example after the store is flushed and before the reconcile job in [2.6](#26-dynamic-limits) fills it again.
An override is then off for at most the reconcile interval plus labkit's refresh period.

Until the rule store exists, labkit keeps the same tiers in process.
At boot, the loader fills the file and default tiers of an in-process registry from the files.
The published tier stays empty until the publish API exists.
The evaluation order is the same as with the store, so the store can replace the registry without a change in behavior.

This means:

- GitLab.com has platform-level rules in the overrides table that override application defaults, and a service has them in its config file.
- After the web-UI lands, self-managed admins can manage rules from it. Those rules replace the application defaults for the limiters they cover.
- Self-managed installations that ship no file and publish nothing keep the application defaults, so behavior does not change.
- A platform rule that matches on the plan or the namespace adds a tighter limit for that part of the traffic, with no code change.
- Service-owner rules and global rules from operators share one override source. The order in that document decides which runs first ([2.1](#21-two-kinds-of-configuration)).
- A `skip` rule lets a higher tier bypass the lower tiers, so adding one is guardrailed ([2.1](#21-two-kinds-of-configuration)). A `skip` rule cannot bypass guard rules.

### 2.6 Dynamic limits

A static YAML file can hold a number. It cannot hold "300, unless an admin
changed it", and a large share of the monolith's limits are exactly that: of
the 242 rules in the CE and EE `ApplicationRateLimiter` registries on 2026-10-29,
104 have a callable limit, and 70 of those read an `ApplicationSetting` column, in a
uniform shape:

```ruby
limit: -> { Gitlab::CurrentSettings.current_application_settings.autocomplete_users_limit }
```

Labkit supports this today by accepting a callable and invoking it on every
check ([1.7](#17-configuration-passthrough)). That works, but it does not scale to other labkit implementations and 
non-monolith shaped applications.

1. **It is Ruby-shaped.** `labkit-ruby` resolves these by duck-typing: it asks
   whether the value responds to `call`. Go has no arity introspection, so the
   equivalent feature is a different API in every language.
2. **It assumes the host's shape.** The monolith is the first consumer of this,
   not the only one. Anything that carves out `CurrentSettings`, or a named
   registry of database columns, is a mechanism the next consumer cannot use.

When the configuration changes, the application resolves the number and
publishes a rule. Labkit reads plain integers out of the store it already has,
and learns nothing about where they came from. What the host sends is defined
entirely in protobuf, labkit stores it and the same bytes mean the
same thing to every SDK:

```proto
message PublishRulesRequest {
  map<string, RuleList> rate_limits = 1 [
    (buf.validate.field).map.keys.string.(is_name) = true
  ];
  // Rule names to remove from the published tier, per limiter.
  map<string, RuleNames> remove = 2 [
    (buf.validate.field).map.keys.string.(is_name) = true
  ];

  // One request cannot both publish and remove a name.
  option (buf.validate.message).cel = {
    id: "publish.name_in_both"
    message: "a rule name cannot be in both rate_limits and remove for one limiter"
    expression: "this.rate_limits.all(k, !(k in this.remove) || this.rate_limits[k].rules.all(r, !(r.name in this.remove[k].names)))"
  };
}

message RuleNames {
  repeated string names = 1 [
    (buf.validate.field).repeated.min_items = 1,
    (buf.validate.field).repeated.max_items = 200,
    (buf.validate.field).repeated.unique = true,
    (buf.validate.field).repeated.items.string.(is_name) = true
  ];
}
```

Removal is explicit.
A publish that omits a rule leaves it in place; a publish that names it in `remove` takes it out of the published tier.
Revoking a row in the overrides table publishes a removal.

Keeping the payload a map of limiter to rules means a single change and a
whole-fleet `publish_all!` are the same message with one entry or seventy.
A limiter *absent* from a batch is untouched, not cleared:
the [2.5](#25-rule-sources-and-precedence) rule that removal is explicit rather
than an omission applies at the limiter level too. Otherwise a boot-time
`publish_all!` would wipe every rule the admin UI
([2.4](#24-redis-backed-rules-web-ui-configuration)) published for limiters the
application does not register. Labkit applies a batch as one operation; the
per-limiter key layout behind it stays labkit's private detail.

In Ruby, `Labkit::RateLimit::Rule` and the request are the generated proto
classes, so building the message looks like ordinary host code:

```ruby
class ApplicationSetting < ApplicationRecord
  after_commit :publish_rate_limits

  def publish_rate_limits
    Labkit::RateLimit.rule_store.publish(
      Labkit::RateLimit::PublishRulesRequest.new(
        rate_limits: {
          "autocomplete_users" => Labkit::RateLimit::RuleList.new(rules: [
            Labkit::RateLimit::Rule.new(
              name: "limit_user_autocompletes_by_user",
              characteristics: ["user"],
              limit: autocomplete_users_limit,
              period_s: 60,
              action: :ACTION_LIMIT
            )
          ])
        }
      )
    )
  end
end
```

Because the published rule reuses the application default's rule name, it takes
that default's place through the override behaviour in
[2.5](#25-rule-sources-and-precedence), and the callable becomes unreachable.
That is the retirement path for the 70 setting-backed callables: publish, verify, then delete
the lambda.

**What gets written.** One Redis key per limiter, holding the `LimiterRules`
document from [2.5](#25-rule-sources-and-precedence) and nothing else. The
limiter name is the key. The publish above upserts into the document's
published tier:

```yaml
# key:  labkit:ratelimit:rules:autocomplete_users <= this is the limiter name
# the stored LimiterRules document, shown as YAML for readability
published_rules:                                 # written by the publish above
  rules:
    - name: limit_user_autocompletes_by_user     # same name as the default (limit 300) it shadows
      action: ACTION_LIMIT
      characteristics: [user]
      limit: 25
      period_s: 60
```

A monolith document holds only the `published_rules` tier.
The default with the same name, limit 300, stays in the process that loaded the contract and never reaches Redis ([2.5](#25-rule-sources-and-precedence)).
A service document also carries `file_rules` and `default_rules`, seeded at init.

Stored as protojson, because it is machine-written and machine-read:

```json
{"publishedRules":{"rules":[{"name":"limit_user_autocompletes_by_user","action":"ACTION_LIMIT","characteristics":["user"],"limit":25,"periodS":60}]}}
```

The config file, the publish payload, and the stored document are
serializations of the single schema. The file and a `PublishRulesRequest` are
both a map of limiter to rules, and each tier of a `LimiterRules` is exactly a
`RuleList`. The only new message is that stored envelope; the `Rule` itself is
shared. That is what lets a rule
written by the admin UI, a rule published by the application, and a rule
deployed in a file all deserialize through one code path in every SDK.

**Retiring limiters.** Rules keys carry no expiry, so a limiter deleted from
the application leaves its document behind forever. Labkit therefore keeps an
index of the limiter names it has documents for, written in the same operation
as the document itself.

At boot labkit diffs that index against the merged contract
([2.2](#22-available-limiters)) — the authoritative list of what the
application has, and the only correct basis for the comparison. What a service
seeded at init is not: `default_rules` is optional there, so a limiter that
ships no defaults and has no file rules gets no seed while still having a
document that a writer published. The monolith seeds nothing, so for it the
index holds only limiters with published rules.

Deleting a document destroys configuration that cannot be recovered, so the
sweep is deliberately timid:

- If the limiter list is missing or unreadable, GC does not run at all.
- Orphans are marked with a first-seen timestamp and swept only after a window
  longer than a deploy plus a rollback.

**Labkit owns the publishing, not each consumer.** What a
host cannot delegate is the mapping. Labkit has no way to know that
`autocomplete_users_limit` is the limit for a particular rule. So the host
declares that once, and labkit does the rest:

```ruby
Labkit::RateLimit.publisher.register(
  limiter: "autocomplete_users",
  name: "limit_user_autocompletes_by_user",
  characteristics: ["user"],
  period_s: 60,
  action: :ACTION_LIMIT,
  limit: -> { ApplicationSetting.current.autocomplete_users_limit }
)

Labkit::RateLimit.publisher.publish_all!
```

`publish_all!` should be implemented idempotently.

`register` also takes a `match`, for a rule that applies to part of the traffic of a limiter with several rules.
The example has none, because its limiter has one rule.

A setting that resolves to 0 disables its limit today: `ApplicationRateLimiter` reports not throttled when the threshold or the interval is 0.
`limit` has a lower bound of 1, so for such a setting `publish_all!` publishes an `ACTION_SKIP` rule under the registered name.
That skip rule keeps the name and the `match` of the registration and carries none of `limit`, `period_s`, `characteristics` or `count_distinct`: a skip has no counter, and the schema rejects those fields on it (`rule.no_counter_on_skip`).
The `match` must stay, because a skip with no `match` matches every request and ends the evaluation ([2.3](#23-rate-limits)): on a limiter with several rules it would disable every rule after it, not only its own.
A removal would restore the contract default, which is not what a disabled setting means.
Overrides run before this skip when they have a `position`, because a rule without one sorts after them ([2.5](#25-rule-sources-and-precedence)). An override without a `position` is skipped when its name sorts after the registered name.

**What this costs:**

- **The host has to remember to trigger a publish.** A model callback is easy
  to miss on bulk updates or direct SQL, so a periodic reconcile job that calls
  `publish_all!` belongs alongside the write hook, not instead of it. Its first
  run is also the rollout backfill described in
  [2.4](#24-redis-backed-rules-web-ui-configuration): operators keep the limits
  they already configured without re-entering them.
- **The application settings and the overrides table stay the durable records.** The reconcile job
  resolves the registered callables and republishes the table on every run, even though labkit never
  calls them at check time. That is what repopulates a flushed store, and why
  this phase takes Postgres off the hot path rather than out of the system
  ([2.4](#24-redis-backed-rules-web-ui-configuration)).
- **The Redis key holds configuration, so it carries no expiry.** An expiring
  rules key would silently revert a limiter to its application defaults with
  nothing in the logs to say a limit had changed. This works because the
  rate-limiting Redis is operated as a persistent store, not a cache. The
  process-local copy of the document does expire
  ([2.4](#24-redis-backed-rules-web-ui-configuration)), but expiring there only
  triggers a re-read; the stored document is the thing that must not vanish.

### 2.7 Deployment

| Deployment | Contract | Overrides |
|---|---|---|
| GitLab.com and Cells | Contract files in the image | Overrides table, changed through chatops by Production Engineering. The same change reaches every cell |
| Dedicated | Contract files in the image | Overrides table, changed through the admin API or the console by the Dedicated operator |
| Self-managed | Contract files shipped with the application | Overrides table, changed through the admin API or the console by the admin |
| Services built from the copier template, such as Theseus services on Runway | Contract files in the service repository | A `rate_limits.yaml` next to the service, reviewed through CODEOWNERS and applied by deploy |

A service loads its override file at init into the `file_rules` tier, which sits above `published_rules` ([2.5](#25-rule-sources-and-precedence)); a service with a store seeds that tier into it, and a service without a runtime writer keeps it in process. A service has no database, console or admin UI to hold a durable record for a runtime writer, so the file reviewed through CODEOWNERS is that record. A service that gains a runtime writer later, such as an admin page or a registered setting, writes the published tier through the publish API; the tiers stay separate, so a file rule with the same name still wins, and the store and the loader do not change. The Phase 3 service is not such a writer: labkit consults it at check time and it writes no tier ([3.1](#31-service-design)).
Contract files are part of the application release on every deployment type.
Editing one on a source install changes the application, not an override, so the classification and `force` do not apply to it.
A monolith override takes effect within one refresh interval on every deployment type, with no deploy.
A service override ships with the service, because the service has no database and no console.
Its dynamic path is the Phase 3 service, one per cell.
This difference is deliberate: labkit has one interface, the host supplies the override rules, and does not know whether they came from a table or a file.

### 2.8 GitLab Monolith Flow

The GitLab Rails monolith is the first consumer of Phase 2, through `labkit-ruby`.

- **Contract files.** CE ships one file per owning group under `config/rate_limits/`, and EE adds its own under `ee/config/rate_limits/`. Labkit merges them. A limiter is declared in exactly one file, a rule name is unique across files, and an EE file may append rules to a CE limiter but not redefine one. CODEOWNERS has one section per file. Together the files list every limiter that the monolith builds, with the identifier properties that each limiter sends.
- **Static defaults move to the contract.** Rules with a fixed limit and period move from Ruby into `default_rules`. These are the plan rules on `rack_request` and the static `ApplicationRateLimiter` keys. A feature flag guards the move, and a spec checks that the old and the new rules match the same requests in the same order.
- **Path classes become facts.** The plan rules exclude Git operations with a regex that uses lookahead. The application computes that path class as a fact, and the rules in the contract match the fact ([2.3](#matching)).
- **Setting-driven rules stay in code.** A rule whose limit reads an `ApplicationSetting`, `PlanLimits`, or a call-site `threshold:` stays a Ruby callable until it retires through the publish API ([2.6](#26-dynamic-limits)). While the lambda is in Ruby, the contract lists its limiter with no `default_rules`, so an override can still target it. The MR that retires a lambda adds the shipped default to the contract and ships a data migration that rounds the existing setting to the preset periods and caps ([2.3](#23-rate-limits)) and revokes any active override row that holds the name it registers ([2.4](#24-redis-backed-rules-web-ui-configuration)).
- **Overrides.** The monolith keeps overrides in the overrides table ([2.4](#24-redis-backed-rules-web-ui-configuration)) and never reads an override file. An admin API, a console helper and, on GitLab.com, a chatops command write rows. The API rejects a row that replaces a name listed in `protected_rules` of the contract, with or without `force`; the plan rules on `rack_request` are listed there. For every other row, the API classifies the change against the effective default rule with the same name, from the contract or from code. Replacing a default is tightening only when all of these hold: the action is limit; the `match` is identical to the default's; `characteristics` and `count_distinct` are identical to the default's; `limit` is lower than or equal to the default's and the rate `limit / period_s` is lower than or equal to the default's; and `ban_for_s` is absent when the default has none, and present and at least the default's when the default has one. Both the limit and the rate must hold, because a longer window at the same rate allows a larger burst: 3600 per hour against 60 per minute is the same rate and 60 times the burst. `characteristics` and `count_distinct` are slots of the counter key, so a change to either splits the counter and can only loosen; the API rejects such a row outright. This check does not apply when the row or the default that it replaces is a `skip`: a skip has no counter to split, and the schema requires its `characteristics` and `count_distinct` to be empty. Such a row is loosening, as listed below. A rule under a new name with action log is tightening, because it only adds a log line. A rule under a new name with action limit is tightening when its `match` has at least one `eq` or `one_of` entry on a property that the limiter lists and it sets no `ban_for_s`. A `match` that only uses `ne`, `nre`, `re` or `none_of` can cover every request, such as `path: { re: ".*" }`, so it does not count as a bound. A new limit rule without such an entry, or with a ban, has no bound on its blast radius, so it needs `force`; the path without `force` is to add it as a log rule first. Everything else is loosening: a higher limit or rate, any change to `match`, an action of log or skip on a default's name, a ban added to a default that has none, a removed or shorter ban, a new `skip` rule, or replacing a default that is itself a `skip`. Tightening applies on one approval. Loosening needs the `force` flag; on GitLab.com chatops passes it only for members of the SRE group, and on Dedicated and self-managed the admin is the operator. Revoking a row is always allowed, because it returns to the default. Every default that a row can replace has an RE2 `match`, because the static defaults live in the contract after this phase and the code defaults that remain are either guard rules, whose names a row cannot take, or setting-driven rules whose `match` is a plain property comparison. The same validation enforces header concealment: the two anonymous per-IP rules of `rack_request` share one `RateLimit-Name` so that the response headers do not reveal whether an anonymous request reached a paid namespace (see `concealed_rules` in `ee/lib/ee/gitlab/rate_limit/plan_rules.rb`), so they keep equal periods. Both are protected, so no override replaces them, and no override row combines an anonymous match with a `target_namespace_plan` match. The runbook states who approves what.
- **Every Rails process loads the contract at boot** and refreshes its overrides from the rule store. This includes webservice and Sidekiq, because `ApplicationRateLimiter` runs in both.

#### 2.8.1 Generation and publishing

```text
gitlab-org/protos  (single source of truth)
|
+-- proto/ratelimit/gitlab/ratelimit/config/v1/config.proto
+-- proto/ratelimit/gitlab/ratelimit/config/v1/constraint.proto   (the string.is_name rule; every generator reads both files)
|
|   task generate  ->  generated code committed in protos, released per module
|
+-- gen/go/gitlab/ratelimit/config ---->  gitlab-org/labkit (Go)   go.mod dependency
|
+-- gen/ruby/gitlab/ratelimit/config/v1 ->  labkit-ruby              vendored copy, checked in CI
|
+-- proto source at a pinned tag   ---->  labkit-rs                prost code generated in labkit-rs, checked in CI
```

`labkit-go` depends on the released Go module.
`labkit-ruby` keeps a copy of the generated Ruby file, because a published gem cannot depend on a gem from a Git repository.
A CI job in `labkit-ruby` generates the file again from the pinned protos tag and fails if the copy differs.
protos does not generate Rust code yet.
`labkit-rs` generates prost code from the proto at the pinned protos tag, in the same way that `labkit-config` generates its own protos today, and commits it.
A CI job in `labkit-rs` fails if the generated code is not current.
When protos adds a Rust generator, `labkit-rs` can depend on it instead.

#### 2.8.2 Validation

Every SDK validates a file by itself.
It runs the same 4 steps in the same order and reports the step that rejected the file.
Every check that one message can express is in the schema, so the SDKs that run protovalidate agree by construction and `labkit-ruby` mirrors it in code; a check that needs another document, such as the contract, is in the contract step.
The corpus has one case per schema constraint, so a drift in the hand-written Ruby checks fails CI.

1. **Parse.** YAML into the proto message. `labkit-go` uses protoyaml through `labkit/v2/config`, and `labkit-rs` uses the YAML parsing of `labkit-config`. `labkit-ruby` converts each YAML scalar by the type of the field it fills, as protoyaml does: a string field gets the scalar text, so `off`, `True`, and `9970` stay strings, and an integer or enum field gets an integer. A YAML null means the field is absent, as in the protojson mapping. protoyaml rejects null, so `labkit-go` removes null entries before it decodes.
1. **Schema.** The proto constraints. `labkit-go` uses protovalidate, and `labkit-rs` uses `prost-protovalidate` with CEL. `labkit-ruby` has no protovalidate, so it checks the same constraints in code.
1. **Contract.** The rate-limits document names only limiters in the contract. Every `match` key, characteristic, and `count_distinct` is in the `available_properties` of the limiter. Across the contract files, each limiter has a `description` in exactly one file, and a default rule name is unique in each limiter across files; the schema already rejects a duplicate within one file. A name may repeat across tiers, because that is how an override replaces a default. No rule in a file or in the published tier has a name listed in `protected_rules`, and a file rule carries no `position`.
1. **Rule.** The SDK's own rule validation, such as the regex check of each pattern. `labkit-ruby` checks rule names in every environment.

Why every SDK validates fully: a first proof of concept loaded the same files in Go and in Ruby.
Both SDKs built the same rules, but 5 of 23 invalid files got different results.
The causes were RE2 against Onigmo regex, YAML 1.1 values in Ruby, and Ruby rule-name checks that ran only in development and test.
A check in CI alone cannot make a file load the same way in every SDK.

A second proof of concept implemented the 4 steps and lenient mode, as this section describes them, in `labkit-go`, `labkit-ruby`, and `labkit-rs`.
It ran 43 cases: valid files with probe identifiers, invalid files for each step, lenient mode, YAML edge values, and regex edge cases.
All three SDKs returned the same result for every case: the same step for a rejection, and the same rules, probe matches, and warnings for a file that loads.
Two rules in this section come from that run.
Ruby converts scalars by field type, because a string for every scalar turned `action: 1` into an invalid enum name.
A YAML null means absent, because protoyaml rejected null while Ruby and Rust treated it as absent.

A conformance corpus in [labkit-spec](https://gitlab.com/gitlab-org/quality/tooling/labkit-spec/) holds valid and invalid files with the expected result of each.
For a valid file, the result is the effective rules of each limiter.
For an invalid file, the result is the step that rejects it.
Every SDK runs the corpus in CI, so drift between SDKs fails CI.

CI validates in strict mode, and production loads in lenient mode:

- In strict mode, any failure rejects the file. Unknown fields are failures. A `position` on a default rule fails the schema step, and a `position` on a file rule fails the contract step.
- In lenient mode, unknown fields are ignored, so a rollback to an older binary still loads a newer file. These rules are dropped with a warning, and the rest of the file loads:
  - A rule for a limiter that the binary does not know.
  - A rule that uses a property that the limiter does not list.
  - A rule with a matcher that has no operator the binary knows. An older binary ignores a new operator as an unknown field, which leaves the matcher empty. The pruning also applies inside `all.matchers`, so a nested unknown operator drops the rule too.
  - A rule whose name is listed in `protected_rules`, for example a row written before a contract change protected the name.

  Lenient mode removes these rules after the parse step and before the schema step. Otherwise the schema step would see the empty matcher, which the required `oneof` rejects. Any other failure rejects the whole file. A stored document is the exception: a rule that fails the schema step is dropped with a warning and the document loads ([2.5](#25-rule-sources-and-precedence)).
  The config loaders of `labkit-go` and `labkit-rs` validate as part of loading, with no step in between. The rate limit loaders therefore call the parser and protovalidate themselves, with the pruning between them.
  In strict mode, an unknown operator is an unknown field, so the parse step rejects the file.

  One contract failure does not drop the rule: a `position` on a file rule. Lenient mode loads the rule and ignores the position, because the position has no effect in a file and dropping the rule would remove a limit over a field that does nothing. The corpus has a case for it.

When labkit rejects a file, it logs the rejection and uses the defaults compiled into the application.
It never raises an error into request handling.

A new field must be safe for an older binary to ignore.
A change that narrows which requests a rule matches cannot be a new optional field, because an older binary ignores the field and applies the rule to more traffic.
Such a change needs a new package version, `gitlab.ratelimit.config.v2`.
A new `period_s` preset or a new `Action` value is allowed in `v1`: an older binary drops the rule that uses it when it reads the store, and CI rejects it in a file until the binary is upgraded.
A new matcher operator or a new property is allowed in `v1`, because an older binary drops the whole rule.
That drop removes the rule, which restores the lower-tier rule of the same name, if any, or removes the limit.
A restored default can be stricter than the dropped override: an override that raised a limit and used a new operator is dropped on a rollback, and that traffic is limited at the lower default until every binary knows the operator.
If the rule is a `skip` rule, the drop removes a bypass, so do not use a new operator or a new property in a `skip` rule until every binary knows it.
The same rule applies to a stored document: a reader loads it in lenient mode and drops what it does not know ([2.5](#25-rule-sources-and-precedence)).

The monolith's CI runs the Rake task `gitlab:rate_limits:validate` through `labkit-ruby`, in strict mode, on every contract file on every change.
Services run the `labkit-go` command `ratelimit-validate`, which runs the same 4 steps in strict mode on their contract and override files.
A published override is validated the same way at publish time ([2.4](#24-redis-backed-rules-web-ui-configuration)).

```mermaid
flowchart LR
    subgraph repo["Application repository"]
        al["Contract files<br/>available_limiters"]
        rl["rate_limits.yaml<br/>services only"]
    end
    tbl["Overrides table<br/>monolith"]
    ci["Application CI<br/>Rake task or validator command<br/>strict mode"]
    subgraph runtime["Runtime, in-process"]
        go["labkit-go<br/>parse, schema,<br/>contract, rule"]
        rb["labkit-ruby<br/>parse, schema,<br/>contract, rule"]
        rs["labkit-rs<br/>parse, schema,<br/>contract, rule"]
    end
    reg["Rule registry,<br/>then the Redis rule store (2.5)"]
    corpus["labkit-spec<br/>conformance corpus"]

    al --> ci
    rl --> ci
    al --> go
    rl --> go
    al --> rb
    tbl --> rb
    al --> rs
    rl --> rs
    go -- "lenient mode" --> reg
    rb -- "lenient mode" --> reg
    rs -- "lenient mode" --> reg
    corpus -. "runs in the CI of every SDK" .-> go
    corpus -.-> rb
    corpus -.-> rs
```

## Phase 3: Dynamic External Service

An external service provides rate limit rules dynamically, based on the request
identifier. This is how we get per-customer, per-tier, and per-namespace
customization without maintaining static configuration files for each case.

*Unlocks:* different rules for different customers, and near-instant rollout of
a change without a deployment.

### 3.1 Service design

The service receives the identifier from Phase 1 and returns rules for that
request. These are evaluated ahead of every tier in the local rule store
([2.5](#25-rule-sources-and-precedence)):

```plaintext
┌─────────────────────────────────────┐
│ Guard rules (always first)          │  ← Built in code by the application
├─────────────────────────────────────┤
│ External service rules              │  ← Dynamic, per-request
├─────────────────────────────────────┤
│ Redis rule store (one doc/limiter)  │
│   file_rules                        │  ← Written at init from the config file
│   published_rules                   │  ← Overrides table / published by the app
│   default_rules (fallback)          │  ← Written at init from the application
└─────────────────────────────────────┘
```

The service receives the rate limiter name and the identifier. Between them,
these carry everything the service needs to make a decision: the rate limiting
checkpoint, request type, user, namespace, plan, endpoint.

Because the service keys on the limiter name, it has to account for the same
name meaning different things in different services. This matters most for the
generic limiters (Rack middleware, gRPC interceptors), where `rack_request` is
reused everywhere on purpose. The service scopes rules by the calling service as
well as the limiter name, so a dynamic rule meant for one service does not leak
into another that happens to share the name.

### 3.2 Capabilities

Per-namespace and per-plan thresholds are already possible in Phase 2 through
the config file. A rule matches on the plan and namespace properties that the
limiter lists in its contract, for example `requester_plan` or
`target_root_namespace_id` on the monolith's `rack_request` limiter. The
external service adds capabilities that static configuration can't provide:

- Dynamic adjustment based on current load or abuse patterns
- Per-customer limits tied to contracts or entitlements managed outside GitLab
- Rules that change without redeploying the config file
- Configurable through terraform, keeping application rate limits in the same repository as Cloudflare and other edge rules

### 3.3 Fail-open and caching

If the service is unreachable, labkit falls back to the local rule store: the
file tier, then the published tier, then the application defaults (fail-open).
Caching (per-identifier, per-namespace, per-plan) reduces the per-request
overhead.

Because responses from the service are cached in memory, a change propagates
within the cache duration rather than the moment it is made. That duration is
the practical limit on how fast a new rule rolls out: minutes, not hours. The
exact value is a tuning decision for implementation time.

The local rule store is cached in memory too
([2.4](#24-redis-backed-rules-web-ui-configuration)); what differs is
granularity. The service cache is keyed by request shape — per identifier, per
namespace, per plan — so it holds an entry for every shape a process has seen.
The local store is one document per limiter, a handful of entries per process
refreshed on a timer. Neither is instant, but the local interval is the shorter
and the fixed one, so an urgent change still belongs in the file or a publish
rather than in the service.

### 3.4 Relationship to GATE

The identifier is extensible. [GATE](../new_auth_stack/) introduces `workload_identity` and
`ambient_credential` identity types, which are just new keys in the identifier.
The external service can use them without changes to labkit itself.

## Key Design Decisions

| Decision | Rationale | Reference |
|---|---|---|
| Rule evaluation with non-terminating `:log` | Shadow-testing new thresholds without disrupting enforcement | [#28890](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28890) |
| Action model: `limit`/`log`/`skip` | Clean separation of enforcement, observability, and bypass semantics | [#29052](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29052) |
| Result `action` is the outcome; caller handles it | Labkit is a library, not a framework — callers decide how to respond | — |
| `<anonymous>` sentinel for unauthenticated requests | Avoid angle-bracket-free sentinel colliding with real usernames; enables rule-level auth/unauth distinction | [#28852](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28852) |
| TTL-based fixed windows (vs. divmod clock-aligned) | Pending decision — TTL is simpler and avoids boundary-burst, divmod matches current ApplicationRateLimiter | [#28830](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28830) |
| Redis pool `.with` interface | Proper connection pool usage under Puma multi-threaded workers | — |
| 2 limiters for RackAttack (not 4) | Auth/unauth is a characteristic, not a limiter boundary; fewer flags; future-proof for external config | [#28852](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28852) |
| Lua EVAL for Redis operations | Single round-trip for INCR + EXPIRE + TTL; atomic; less Ruby overhead | [#28827](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28827) |
| Matcher object for pattern matching | YAML-compatible through explicit operators (`eq`, `ne`, `re`, `nre`, `one_of`, `none_of`, `all`); cross-language | [#28855](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28855) |
| Static Limiter objects replacing `rate_limits` hash | Single source of truth; no per-request allocation. Callables carry DB-backed values through Phase 1 only (see below) | [#29054](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29054) |
| Redis is the single runtime rule store; every other source writes into it | One read path per SDK instead of one per source: a service seeds its file and application defaults at init, the monolith keeps them in process, and the table and the host publish at runtime; only the Phase 3 service is consulted separately at check time | — |
| The publish contract is a protobuf message, not a language API | The host sends a `PublishRulesRequest`; labkit owns the Redis layout, so Redis never becomes the API. Per-tier slots in the stored `LimiterRules` keep writers from clobbering each other | — |
| Higher-precedence rules override by rule name | Reuses the rule's Redis counter key, so changing a limit does not reset the in-flight window; adding under a new name layers instead. Removes the need for replace-vs-append loader semantics | — |
| `name` is a required, stable field on every rule | It is the rule's identity: a segment of the Redis counter key and the thing an override targets. Renaming abandons in-flight counters, so it cannot be derived from position or description | — |
| One rule schema for the contract, the file, the publish payload, and the store | `LimiterSpec.default_rules` and `RuleList` hold the same `Rule` message. The file is a `RateLimits` (limiter → rules); a publish carries a `RuleList`; each tier of the stored `LimiterRules` is a `RuleList`. Rules from a file, the admin UI, and the application deserialize through one code path per SDK | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Every SDK validates a file fully; a shared conformance corpus proves they agree | A first proof of concept built the same rules in Go and Ruby from one schema, but 5 of 23 invalid files got different results. A check in CI alone would let a file pass CI and then fail in one SDK. A second proof of concept of this design in Go, Ruby and Rust agreed on all 43 cases | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Regex is RE2 in every SDK, and Ruby matches file rules with the `re2` gem; path classes that need lookaround become application facts | Go and Rust already follow RE2. Ruby `Regexp` accepts patterns that RE2 rejects, and its `^` and `$` match at line breaks, so the same pattern could load in one SDK and fail in the other. A fact keeps the regex in one place in the application and the rule easy to read | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Guard rules built in code run before every configured tier | Bypasses the application must keep, such as a bypass header or a user allowlist, cannot be removed or preceded by configuration | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| An override replaces the whole rule | One rule's meaning comes from one place. Labkit warns when an override drops a `match` key of the default it replaces | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Production loads leniently and drops only the rules it cannot apply: unknown limiters, properties or matcher operators, protected names, and in a stored document a rule that fails the schema | A config file written for another version does not drop every override. CI validates in strict mode | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Monolith overrides live in a database table and reach labkit through the publish API | One mechanism on GitLab.com, Cells, Dedicated and self-managed, the same shape as feature flags. A change takes effect within a refresh interval with no deploy. The table is the durable record that the Redis store needs, and the audit trail that a ConfigMap or a console publish lacks | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Period, limit and ban values are bounded in the schema | `period_s` comes from a preset list, `limit` and `ban_for_s` have caps, and a `RuleList` has at most 200 rules. Every SDK enforces them, so a typo cannot ban an address for a year. Settings outside the bounds are migrated when their lambda retires | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| The host assembles the default list | The monolith's protected-path and incident-management throttles claim their requests with a terminating `skip` and stay in Ruby, so they must run before the plan rules from the contract. A fixed contract-then-code order could not express that | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| Override names are caller-supplied and fleet-wide | A row id differs per cell, so the same change would get a different name, counter and `RateLimit-Name` header on each cell. Chatops generates one name and passes it to every cell | [gl-infra&2113](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113) |
| DB-backed limits are pushed by the host, not pulled by labkit | Labkit cannot assume any consumer's configuration shape, and callable resolution does not port beyond Ruby. The host resolves on write and publishes inert rules; labkit reads integers | — |
| Per-request values arrive via `rule_context`, not a rule source | Values that differ per request (PlanLimits-derived webhook limits) have no single value to configure; a plain map at the call site is language-neutral where a callback is not | — |
| Prometheus gauge multiprocess mode `:max` | Avoids N duplicate copies under Puma workers; all workers set the same configured value | [#28798](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28798) |
| Configuration evolution: callables → config file → external service | Backwards-compatible migration path; no breaking changes for self-managed at any phase | [#28853](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28853) |
| Rules held in process memory on a short refresh interval | Rules change on a human timescale, so a Redis read per check buys nothing: one version-key read per process per interval, and a batched document read only when the version changed, propagation bounded by that interval. Counters are untouched and still hit Redis on every check | — |
| The admin web-UI is a form over the overrides table, not a second writer | Keeps click-ops for self-managed while taking the database off the hot path: a save writes a row, the row publishes through the same contract as every other runtime change, and one writer owns every name in the published tier | — |
| The owning team owns its contract file; operators own the shared limiters, the unowned file and every override | Teams get autonomy to manage limits for the services they are on-call for, with infrastructure input on cross-cutting changes; bypasses stay guardrailed | — |
| Flat `Rule` entries, one per window, and no per-period block | A block fits 3 of the 7 sustained and burst pairs in `plan_rules.rb`; identity is per window (counter key, override target, header); the publish request and the store stay flat. YAML anchors remove the repeated `match` in a file. File-only block sugar is a follow-up after the MVP, and a moved rule keeps its name | — |

## References

### Design documents

- [Next Rate Limiting Architecture](../rate_limiting/) — the original 2022 blueprint for a framework to define and enforce limits
- [Simplifying Rate Limiting Configuration](../rate_limiting_simplification/) — the phased roadmap (Phase 1: edge network, Phase 2: application, Phase 3: interface)
- [LabKit Configuration Management](../labkit_configuration/) — protobuf-first configuration schema for labkit services

### External references

- [Cloudflare rate limiting rules — supported actions](https://developers.cloudflare.com/ruleset-engine/rules-language/actions/#supported-actions) — inspiration for the action semantics model

### Tracking

- [Rate Limits: Platform & framework delivery](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/1534): the parent epic for all implementation work
- [Phase 1: Application unification](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2021)
- [Phase 2: Externalised configuration](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2113)
- [Phase 3: Dynamic external service](https://gitlab.com/groups/gitlab-com/gl-infra/-/work_items/2212)
- [Configuration evolution](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/28853) — design discussion for callables, precedence, and static config

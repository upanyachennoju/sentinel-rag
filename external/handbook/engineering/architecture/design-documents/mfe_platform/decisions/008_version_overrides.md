---
title: "MFE Platform ADR 008: Version selection and per-instance overrides"
description: "How an instance decides which version of a micro-frontend it serves, how an administrator pins or resets a version without a deploy, and how the catalog stays warm and honest about problems."
creation-date: "2026-11-12"
authors: ["@xanf"]
toc_hide: true
---

## Context

ADR 003 gives an instance a catalog pulled from its configured sources, and ADR 007 gives
GitLab.com one shared source that lists several versions per application with a default.
Two questions remain on the instance side:

- **Which version is served**, when a source lists more than one, a developer runs a local
  dev server, or an administrator wants a version other than the source's default.
- **How a bad release is stopped** on one instance in minutes, without a deploy of the
  monolith and without waiting for the source to change its default.

The resolution rules and the administrative control over them are the part of the
platform that an on-call engineer touches during an incident, so they have to be few,
predictable, and reachable with a token and `curl`.

### Constraints

- The catalog is read on many requests (the admin sidebar resolves every application on
  every admin page); resolution must be cheap and must not call a source inline on the
  request path. The one exception is the cold-cache build of decision 3, which happens
  once per process under a lease and a budget, not on every request.
- A version an instance serves must be one the source lists, with the digest the source
  published; an administrator can choose among listed versions, not invent one.
- GitLab.com is deployed as cells; "the instance" is a cell until a cluster-wide setting
  exists.
- Problems with an application must be visible to the administrator and must decide
  rendering the same way on every surface that renders micro-frontends.

## Decisions

### 1. Resolution order: dev server, override, default

For an application `name`, the served version is the first of:

1. **A local dev server**, in development only, discovered as ADR 003 §6 describes.
2. **The instance override**, if one exists for `name` **and** the override's version is
   still listed by the source **and** the listing's manifest digest equals the digest
   stored with the override.
3. **The source's default version.**

A request for a version that the source does not list returns 404. An override whose
version has disappeared from the listing serves the default with reason
`override_unavailable`; one whose listing digest changed serves the default with
`override_digest_mismatch`. Both log a warning and increment
`gitlab_mfe_override_unavailable_total{app,reason}`, so a stale pin is noisy rather than
silently ignored. Against the marketplace, whose objects are immutable (ADR 007), a digest
mismatch should never happen; when it does, either a source that does not enforce
immutability republished a version in place, or something between the source and the
instance changed the bytes. That is why the instance falls back to the default instead of
trusting the new digest, and why the event is logged and counted rather than absorbed.

### 2. Overrides live in a table and change only through the admin API

An override is an administrator's standing choice of version for the instance, not a
temporary measure that implies an incident: an organisation that prefers fixed versions
over a rolling release pins, one that prefers rolling takes the default, and a rollback is
one use of the same mechanism. The table records the selection and its provenance, and
nothing in the model expires it. Overrides are rows of `mfe_version_overrides`: one per
application name, with the pinned version, the manifest digest at the time of pinning, who
set it and when. The table's
schema is `gitlab_main_cell_setting`, so on GitLab.com an override applies to the cell
that holds it, like other instance settings, until a cluster-wide mechanism exists.

Rows change only through the administrator REST API:

- `GET /api/v4/admin/mfe/apps` lists every application with its source health, default
  version, the version currently served and why (`dev`, `override`, `default`, plus a
  reason when the override did not win), the override if any, the listed versions, the
  declared placement, requirements and clients, whether it is renderable, and its
  problems.
- `PUT /api/v4/admin/mfe/apps/:name/override` with `{ "version": "…" }` pins a version.
  The server re-verifies it against the current listing and refuses, with 422, a version
  that is not listed, whose manifest is invalid, or whose application has an error
  problem. EE records the instance audit event `mfe_version_override_set`.
- `DELETE /api/v4/admin/mfe/apps/:name/override` resets to the default. EE records
  `mfe_version_override_reset`.
- `POST /api/v4/admin/mfe/catalog/refresh` asks for an immediate catalog refresh.

Every endpoint requires an administrator and answers 404 while the platform is disabled.
The API is REST so that recovery works with a personal access token and `curl` during an
incident; the administrative UI (an application of the platform itself) is one client of
this API, never a second write path.

### 3. The catalog is refreshed by a Sidekiq cron, not on the request path

A cron worker refreshes the catalog from every configured source every minute. For each
source it keeps the last good listing when a fetch fails (marking the source unhealthy),
warms the manifests of every default and every overridden version, and records
`gitlab_mfe_catalog_last_success_timestamp_seconds`. It is a no-op while the platform is
disabled or no source is configured.

Page rendering uses only manifests the cron has warmed. A cold cache is built inline at
most once, under an exclusive lease with a 5-second budget; on timeout the application is
not rendered and carries the problem `manifest_unavailable`. The budget is generous for a
request because it is paid once per source and process, not per request, and because an
instance on a high-latency link is better served by one slow first page than by an
application that never appears until the next cron run. A source is never called
inline otherwise.

### 4. Problems have severities and are host-independent

The cached catalog records, per application, problems of the form
`{ code, severity, message }`. They depend only on the manifest, the host vocabulary and
the source, never on a feature flag or a user, so the cache is valid for every request.

- Severity `error`, no mount element is rendered: `unknown_requirement`,
  `requirement_not_granted`, `unknown_client`, `manifest_invalid`, `manifest_unavailable`.
- Severity `warning`, the application is still served: `unknown_placement` (that entry is
  dropped), `unknown_feature` (a declared feature flag the host does not define; it reads
  as `false`, ADR 006 §3), `version_mutated` (for 24 hours after a listed version's digest
  changed), `override_unavailable`, `override_digest_mismatch`, `source_unhealthy`.

### 5. One request-time predicate decides rendering everywhere

`Renderable.can_render?(app, placement:, user:)` is the single check used by the
navigation menu, the admin page, page slots, feature panels and the admin API's
`renderable` field. It is false when the application has an `error` problem, when the
placement's permission words are not met for the user, or when the application declares a
client the host does not offer on this request (for example `module_api` while its flag
is off; reported per request as `client_unavailable`, never cached). There is no second
place where "should this render" is decided.

### 6. Compatibility in v1: lockstep with GitLab.com

v1 assumes that a version a source lists is compatible with the instance that serves it,
which holds while the only consuming instance is GitLab.com and producers release against
it. A compatibility range in the manifest, and disqualifying versions that an instance
downgrade would leave incompatible, come back with the self-managed rollout.

## Alternatives considered

- **Overrides in `ApplicationSetting` as JSON.** Rejected: no per-row audit, no uniqueness
  per application, and a schema change for every field.
- **Overrides in Redis.** Rejected: not durable, not auditable, and invisible to the
  database review that protects every other instance setting.
- **Browser-supplied digests** (the page tells the server which digest it expects).
  Rejected: the server already knows the digest it verified; letting the client supply
  one adds a path that can only disagree.
- **Calling the override a rollback, with an enforced expiry and a required reason.**
  Rejected: an override is not an incident-only escape hatch but the record of an
  administrator's selection, which may stand for as long as the organisation wants fixed
  versions; forward pins (a version newer than the default) are as valid as backward ones.
  A free-text reason or a link to a work item can be added to the row later without
  changing the model.
- **Resolving inline on every request.** Rejected: a source call on the admin sidebar's
  request path, multiplied by every application.
- **GraphQL for the admin API.** Not chosen for v1: REST matches the existing admin
  settings endpoints and keeps incident recovery to a token and `curl`; a GraphQL facade
  can be added for the UI later.

## Consequences

- An administrator can pin or reset a version on an instance in one API call, and see
  why the instance serves what it serves. This is the platform's fastest rollback lever,
  independent of the source and of a deploy.
- A pin never outlives the facts it was based on: when the source changes or drops the
  pinned version, the instance falls back to the default and says so in metrics and logs.
- On GitLab.com an override has to be applied per cell until a cluster-wide setting
  exists; the API acts on the cell that serves it.
- The cron is a hard dependency for freshness: with Sidekiq down, instances keep serving
  the last good catalog and the staleness gauge shows it.
- Every surface that renders micro-frontends shares one predicate, so a new surface
  cannot accidentally render an application with an error problem or an unmet permission.
- Compatibility across instance versions is deferred, which is acceptable only while
  GitLab.com is the sole consumer; it is a blocker for self-managed and is tracked as such.
- Lockstep also bounds what is tested. With overrides, an instance can combine any listed
  version of any application, and the product of those combinations cannot be smoke-tested.
  What is tested is the current defaults together, and, per application, its previous
  listed version against the current defaults of the others, since that is where an
  override most likely points. Every other combination is untested by design.

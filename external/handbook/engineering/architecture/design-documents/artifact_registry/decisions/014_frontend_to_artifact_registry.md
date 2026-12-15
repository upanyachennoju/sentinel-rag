---
title: "Artifact Registry ADR 014: Frontend to Artifact Registry Interaction"
owning-stage: "~devops::package"
description: "Interaction model between the GitLab Rails frontend and the Artifact Registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Proposed.**

## Context

The Artifact Registry runs on its own domain, apart from the GitLab monolith.
This ADR decides how the browser frontend reaches it: the Vue UI that lists namespaces, browses repositories, shows artifact metadata and exposes management actions.

The registry stores GitLab identifiers, not the data they point to.
It records the ID of the user who creates, updates or publishes something, and keeps projects and commits as references too.
Names, avatars, profile links, project metadata and commit details live in the Rails database.
Most user-facing registry views need at least one of them, so every user-facing read joins the registry's identifiers to Rails records.
That holds however the registry ships or is deployed, because it follows from keeping identifiers rather than copying user, project and commit data into the registry.

The registry is centralized today, with self-managed deployments planned, and it releases faster than the Rails monolith.

[ADR-009](009_api_design.md) defines the registry's management API, [ADR-020](020_authentication_flow.md) how Rails issues the token that authenticates a user to it, [ADR-021](021_authorization.md) what that user may do, and [ADR-022](022_namespace_decoupling.md) how namespaces are identified apart from Rails.
This ADR consumes those decisions.

## Decision

**Adopt the Rails GraphQL resolver pattern: the browser talks only to Rails GraphQL, and Rails resolvers call the Artifact Registry's REST API directly, through a Ruby client in the monolith.**

The Container Registry UI works the same way, and its Rails client is the model: one Ruby method for each registry REST endpoint.
Each registry resource the frontend renders has its own Rails GraphQL type, for example a repository or a version.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **The browser reaches the registry only through Rails GraphQL.** Every registry read and mutation a GitLab view makes is a same-origin GraphQL call to the monolith, authenticated by the session cookie and CSRF token. | Yes: a registry view's data requests go to the monolith's GraphQL endpoint, and none goes to the registry's origin |
| 2 | **The registry credential stays on the server.** The Ruby client gets it for the signed-in user, as [ADR-020](020_authentication_flow.md) issues it, and attaches it to each registry call, which the registry authenticates and authorizes itself. No GraphQL response or page carries it. | Yes: no response the browser receives carries a registry credential |
| 3 | **Rails joins the registry's GitLab identifiers.** Resolvers load the users, projects and commits a page references in batches, through the existing Rails GraphQL types. The join adds one Rails query per referenced type and no registry call, however many rows a page shows. | Yes: a view's Rails query count does not grow with its row count |
| 4 | **A list view's registry calls do not grow with its rows.** A list endpoint returns what its list view renders, so no row needs a follow-up call. A child field that fans out per parent is batched too, collapsing N parent resolutions into one Artifact Registry call per child field. A field the registry offers no bulk read for is for views of one parent, for example an organization's registry state, because across a list it would cost one call per row. | Yes: a list view's registry call count does not grow with its row count |
| 5 | **Resolvers turn every registry failure into a GraphQL outcome.** They map failures as the Container Registry resolvers do, and keep [ADR-021](021_authorization.md)'s existence hiding. For example, a denied mutation renders as not-available, a denied read resolves to null rather than an error, and a transport failure renders as service-unavailable. | Yes: each registry failure renders as its GraphQL outcome, and a denied read resolves to null |
| 6 | **Rails resolves a namespace from its own mapping and cache.** Rails keeps the namespace UUID and caches the slug and status it resolves from the registry ([ADR-022](022_namespace_decoupling.md#slug-discovery)). Navigation gating and the client read those instead of calling the registry on every page load. | Yes: with a warm cache, rendering a page's navigation makes no registry call |

## Consequences

### Positive

1. **Reuses the frontend's infrastructure.** Session cookies, CSRF, the Apollo client, feature flags and the existing error handling work as they are.
   The Container Registry and Orbit UIs use the same pattern.
1. **Cross-service joins are cheap.** Rails batches the user, project and commit lookups inside one request with its existing GraphQL types, so the frontend needs no extra round trip and no merge code.
1. **Authentication stays on the server.** The Ruby client gets the registry credential from the identity of the Rails session.

### Negative

1. **The resolver surface grows with the registry's API.** Every registry endpoint the frontend uses needs a Rails resolver.
1. **The domain model is written twice**, in the registry's own contract and in the Rails GraphQL types, so the two can drift.
   Contract testing can mitigate this.
1. **The registry's API design is constrained.** Constraint 4 holds only if the registry offers bulk reads at every collection boundary the frontend renders.
1. **Each request makes two network hops:** browser to Rails, then Rails to the registry.
1. **The frontend ships with Rails.** New registry UI reaches users only when their installation takes the matching Rails release.
   For example, Dedicated runs two milestones behind GitLab.com, so its users see new registry UI about two milestones later.

## Alternatives

### Do nothing: the browser calls the registry with its own credential

With no Rails tier, the frontend would call the registry cross-origin and carry its own registry credential.
Two variants were weighed: an identity token the frontend holds in memory and sends as a bearer token, and an encrypted session cookie that Rails scopes to the registry's domain, as the KAS integration does.
It would need no per-resolver Rails work.

Rejected:

- The cross-service join falls to the frontend: an extra Rails round trip and merge code in every view that shows a user, project or commit.
- The registry has to serve CORS to the monolith's origin: a preflight for every bearer request, or credentialed CORS with an explicit origin allowlist and `SameSite=None; Secure` cookies.
- Either variant puts a credential in the browser and adds an authentication path to the registry.
  The identity token moves its lifecycle into JavaScript: acquisition, storage, expiry and refresh, and a cache miss costs a double exchange, slower than one call through Rails.
  The cookie suits a long-lived connection, as in KAS, not many short REST calls that each re-validate it.
  It needs a cookie domain that covers both the monolith and the registry, on self-managed instances too, and Rails cookie encryption and key rotation reproduced in the registry, against the JWT-based direction of the [auth agreement](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/).

### Thin pass-through proxy

Rails would forward raw GraphQL bodies to the registry over one proxy route and attach a Rails-signed JWT, as the CustomersDot proxy does.
It needs less Rails code, and new registry fields reach the frontend without a Rails change.

Rejected:

- The cross-service join moves to the frontend: two sequential round trips for every view that shows a user, project or commit, and merge code repeated across Vue components, which scales poorly as the UI grows.
- The frontend depends on the registry's schema directly, with no Rails layer to absorb its errors, and it gains a second GraphQL endpoint.
- The registry would have to build and run a GraphQL API besides REST.

### GraphQL schema stitching

A stitching gateway inside Rails would compose the monolith's schema with a registry GraphQL schema into one supergraph at the same endpoint.
The frontend keeps one endpoint, Rails needs no resolver for each registry field, and cross-service references, such as a repository's creator, resolve declaratively, with the gateway planning the batched fetch.

Rejected:

- The registry would have to build and run a GraphQL API besides REST.
- It adds a gateway and a schema composition pipeline to the monolith with no clear advantage over resolvers.
- Rails would either sync the registry's schema into the monolith repository on every change, or introspect the registry at boot and tie its startup and public schema to the registry's deploys.
- Every Rails type the registry references needs a boundary resolver in Rails and a key declaration in the registry.

### Iframe embed with credentials sent by `postMessage`

The registry would serve its own UI in an iframe and receive a credential from the parent page by `postMessage`, as GitLab Observability does.
The registry would own its whole UI, and a new feature would reach GitLab.com, Dedicated and self-managed as soon as the registry ships, without waiting for a Rails release.

Rejected:

- The iframe runs on the registry's origin with no path to Rails.
  The cross-service join then needs either `postMessage` requests back to the parent, with the costs of calling the registry directly, or user, project and commit data copied into the registry, which duplicates personal data, needs sync infrastructure and complicates removal under GDPR.
- An iframe breaks deep links, shell navigation and the accessibility patterns GitLab expects of views inside its shell.

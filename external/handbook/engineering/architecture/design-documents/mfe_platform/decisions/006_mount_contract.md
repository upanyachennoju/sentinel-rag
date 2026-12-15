---
title: "MFE Platform ADR 006: Mount contract v1 and its extensibility"
description: "Fixes what the host passes to a micro-frontend at mount time, how an application declares what it needs, and how the contract grows without breaking consumers. Amended 2026-12-07: an application may add Apollo type policies at mount."
creation-date: "2026-11-12"
authors: ["@xanf"]
toc_hide: true
---

## Amendments

- **2026-12-07.** Decision 2 is amended to state that an application may add Apollo
  type policies to the host cache at mount. Adding a policy does not depend on what the
  cache holds, so the cache stays opaque. The question came up while preparing
  Security Policies for extraction
  ([gitlab-org&25068](https://gitlab.com/groups/gitlab-org/-/work_items/25068)). The
  amended text is marked *Amended* below; the original wording is in this file's
  history.

## Context

ADR 003 §7 left the mount contract open: each expose exports `mount(el, props)` and
`unmount(el)`, one Module Federation runtime serves every application on a page, and
GitLab builds the injected clients, but *what* the host injects and whether an
application declares its needs was deferred until a second consumer existed.

That point is reached. Writing the contract down now is driven by three requirements
that any non-trivial application brings:

- **A GraphQL client that belongs to the page.** An application that queries GitLab must
  share the page's Apollo cache and its single ActionCable consumer; a second client per
  application doubles subscriptions and splits the cache.
- **Knowledge of the page's scope.** Most features act on a project or a group. The host
  knows which resources the page is about; the application does not, and must not scrape
  the DOM or `gon` to find out.
- **A bounded surface.** The prototype passed a bare `axios` instance bound to the
  application's API proxy. The concern on record (gitlab-org/gitlab#634099) is that "the
  shell gives everything, the application takes what it needs" repeats the uncontrolled
  growth of HAML data attributes. Every page fact an application can read is a contract
  the host has to keep forever.
- **Feature flags without a side channel.** Application code branches on GitLab feature
  flags the way monolith code does. Forwarding flags one by one as slot props, or letting
  the application read `gon.features`, is the same unbounded surface as page facts: the
  host cannot tell which flags an application depends on, and a flag that is renamed or
  cleaned up changes the application's behaviour silently.

### Constraints

- The manifest (ADR 003) is already the application's declaration surface; a second
  declaration mechanism must not appear.
- The host is the GitLab monolith today and may be a standalone development page
  tomorrow. The contract must not leak monolith internals.
- An application is served to every GitLab user; the host must be able to refuse a
  mount before any application code runs.
- Vue 2 and Vue 3 pages host the same runtime; the contract is framework-neutral.

## Decisions

### 1. The shape of `MountProps`

Each expose exports `mount(el: HTMLElement, props: MountProps): void | Promise<void>` and
`unmount(el: HTMLElement): void`. `MountProps` has exactly six keys, all frozen by the
host before the call:

| Key | Content | Who fills it |
| --- | --- | --- |
| `context` | `resources`: the page's resources as `{ id, fullPath }` GIDs, outermost first (group, then project); `basePath`: the URL prefix the application is mounted under | the host, from the page |
| `clients` | only the clients the manifest declares **and** the host offers, built lazily; `http`, `graphql` (stable), `moduleApi` (experimental) | the host |
| `props` | the manifest's `placement[].props` for this placement, overridden by the slot's own props | manifest, then the host |
| `features` | one boolean per feature flag the manifest declares, evaluated by the host for this request (decision 3) | the host |
| `preferences` | `locale` (the `Gitlab::I18n` code) and `theme` (`light` or `dark`) | the host |
| `services` | `reportError(error, context?)` and `track(event, data?)` | the host |

Nothing else is passed. An application that needs a page fact the contract does not
carry proposes a contract minor (decision 5); it does not read the DOM or `gon`.

### 2. Clients are declared, not discovered

The manifest's `clients` array names what the application needs. The host instantiates
a client the first time the application reads it, from the host's own instances:

- `http`: the host's authenticated HTTP client for the GitLab API (an axios instance in
  the monolith; CSRF and credentials come from the host).
- `graphql`: the host's **Apollo client instance**, ready to use, sharing the page's
  cache and ActionCable link. The application calls `query`, `mutate`, `watchQuery` and
  `subscribe` on it and treats `cache` as opaque. *Amended:* opaque means the
  application does not depend on what the cache holds. It may call
  `cache.policies.addTypePolicies(...)` at mount for the types it queries. These are
  usually the application's own domain types, which the host does not define, so its
  policies rarely overlap with the host's or another application's. Apollo itself
  overwrites an existing `keyFields`, `read` or `merge` without warning, so the host
  wraps `addTypePolicies` and records which application added each policy. A repeat
  call from the same application, on remount or for another placement, is a no-op. The
  host compares `keyFields` per type and field policies (`read`, `merge`) per field, so
  an application may add a policy for a new field on a type that already has policies.
  A `keyFields` for a type that already has one, or a field policy for a field that
  already has one, from the host or another application, is not applied: the first one
  registered wins, so the host's own policies always win, and the host reports the clash
  through `services.reportError`. A clash with the host means the application uses the host's
  policy or changes it in the host. A clash between two applications means one of them
  is defining policies for a type it does not own, and it drops them; or the policy is
  shared, and it moves to the host under a CODEOWNERS path for the owning team, so that
  team still reviews changes to it. When an application adds a policy, its author
  confirms the page mounts with no such error.
  It does not call the cache's read, write or evict methods. It must not construct its own
  `ApolloClient`, must not wrap the instance in its own links, and must not depend on a
  version-specific cache API. The alternative, a link factory the application assembles
  into its own client, was rejected because it reintroduces a second cache and a second
  cable consumer per application.
- `moduleApi` (`module_api` in the manifest): an HTTP client bound to the application's
  own module API, proxied through the GitLab origin. It is **experimental**: the monolith
  offers it only behind the `mfe_module_api_proxy` flag, which stays off on GitLab.com,
  because the proxy forwards no user identity. It graduates to stable with the identity
  work tracked under AUTH-021.

A declared client the host does not offer refuses the mount with `client_unavailable`.
An undeclared client is simply absent from `clients`.

### 3. Feature flags are declared, not read from the page

The manifest's `features` array names the GitLab feature flags whose value the
application's code branches on, by the flag's definition name (`duo_chat_redesign`, as in
its YAML definition; the host converts no case). For each declared flag the host
evaluates, on the server and for every request that renders the application, whether the
flag is enabled for the current user or for any of the page's resources, and passes the
result in `features`. The record is frozen and holds exactly the declared names: a flag
the application did not declare is absent, and the application reads neither
`gon.features` nor `glFeatures` nor the DOM for it.

A declared flag the host has no definition for evaluates to `false`, and the catalog
records the warning problem `unknown_feature` (ADR 008) so that an administrator sees a
declaration that outlived its flag. It is not a refusal: flags are removed on a schedule,
and a cleaned-up flag must not take an application down. The producer drops the
declaration in the release that follows the flag's removal.

Flags that decide whether a surface renders an application at all (the platform's own
flags and a feature's rollout flag) are the host's business and are not declared;
`features` carries only what the application itself branches on. The standalone
development host sets them from its configuration.

### 4. Capabilities and vocabulary are separate namespaces

- `requires` in the manifest lists **capability ids**, namespaced by their owner
  (`shell.history` is the only one in 1.0; it is granted to `navigation` and `route`
  placements, not to slots). The shell refuses `unknown_requirement` and
  `requirement_not_granted` before loading the remote.
- Placement vocabulary (panels, slots with their props and events, permission words) is
  owned by the host, as ADR 003 §4 decided. Permission words such as `admin` are not
  capabilities; they decide whether a placement renders at all.

### 5. Versioning and extensibility

- The contract **major** is the manifest `schema` number. 1.0 is this document.
- A **minor** may add a client, a capability id, a vocabulary entry, or a `services`
  method, and may promote an experimental id to stable. It never removes or renames.
- The host carries the registry of ids it knows (`capabilities.v1.json`,
  `vocabulary.v1.json`, shipped in `@gitlab/mfe-shell/contract`); `mfe-scripts validate`
  checks a manifest against the same files, so a producer learns about an unknown id in
  CI, not in production.
- Refusal codes are part of the contract: `unknown_requirement`,
  `requirement_not_granted`, `unknown_client`, `client_unavailable`, `duplicate_version`
  (two versions of one application on a page). The host renders them into the mount
  element (`data-mfe-state="refused"`) and reports them through `reportError`.

### 6. One runtime, one scope per application

One Module Federation runtime serves every application on the page (ADR 003 §7). The host
adds the class `.mfe-<name>` and `data-mfe-app`, `-version`, `-source` and `-state` to the
mount element; the application's CSS is prefixed with that class at build time (ADR 003
§8). `unmount` must leave the element empty; a second `mount` on an element that is still
mounted throws.

## Alternatives considered

- **"The shell gives everything."** A single context object with every page fact. Rejected:
  it recreates the data-attribute sprawl of the HAML era and makes every addition a
  silent contract change (gitlab-org/gitlab#634099).
- **Per-application Apollo client built from a host-provided link factory.** Rejected:
  two caches per page, and subscriptions doubled over ActionCable, for no gain over the
  host instance.
- **No cache access at all.** Rejected: an application whose queries need a `merge`
  function or custom `keyFields`, such as paginated lists, would have no way to get them
  short of a second cache.
- **Feature flags as slot props or from `gon.features`.** Rejected: the host cannot see
  which flags an application depends on, every new flag is an ad-hoc prop, and a renamed
  or cleaned-up flag disappears without anyone noticing.
- **Capabilities as free-form strings.** Rejected: without an owner namespace and a
  registry, a typo ships to production and fails at runtime instead of in CI.

## Consequences

- An application that mounts through the contract carries no GraphQL client, no HTTP
  client and no context plumbing of its own; the host passes the project or group in
  `context.resources`.
- An application's feature-flag dependencies are visible in its manifest; the host
  evaluates them once per request, and a declaration that outlives its flag is reported
  rather than silently `false`.
- Every new page fact or client is a visible contract minor with a registry entry, a
  validator rule and a changelog line, not an ad-hoc prop.
- A standalone development host can mount any conforming application by providing the
  six keys from its own configuration.
- The `module_api` client ships experimental; features that need it cannot be enabled on
  GitLab.com until the identity-forwarding work lands.

## Open for a later minor

- A WebSocket or ActionCable client for applications that need raw channels rather than
  GraphQL subscriptions.
- Subresource integrity for remote entries, once the serving path (ADR 003 §3) exposes the
  digests it already verifies.
- Richer `preferences` (time zone, first day of week) when a consumer needs them.

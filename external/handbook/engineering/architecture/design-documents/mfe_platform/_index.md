---
title: "Microfrontend Platform"
status: proposed
creation-date: "2026-10-07"
authors: ["@ntepluhina"]
coaches: []
dris: ["@xanf", "@fredericcaplette", "@ntepluhina"]
owning-stage: "Plan"
participating-stages: []
toc_hide: true
---

<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

GitLab ships as a monolith behind a single domain (`gitlab.company.com`).
Product surfaces such as Duo Chat or Work Items
are tightly coupled to the monolith build and release cycle. This design
document proposes a micro-frontend (MFE) platform that lets product surfaces
be developed, built, versioned, and deployed independently while remaining
invisible to the end user: everything stays behind one domain and one
login.

## Motivation

### Problems

- **Monolith coupling.** Every frontend change, no matter how small,
  requires a full monolith release. A one-line fix to Duo Chat waits for
  the same pipeline as a database migration.
- **Team coupling.** All teams share one Webpack config, one dependency
  tree, and one CI pipeline. A broken lint check in one area blocks
  every deployment.
- **No independent versioning.** There is no mechanism to upgrade or
  downgrade a single product surface. Rollback means rolling back the
  entire monolith.
- **External modules have no UI path.** LabBench modules (separately
  deployed services) have no standard way to inject UI into the GitLab
  shell. Each module invents its own integration.

### Goals

1. Product teams can deploy a UI change to their surface without a
   monolith release.
2. Multiple versions of an MFE can coexist. Upgrade and downgrade are
   version picks.
3. Self-managed and air-gapped installs receive MFEs through the same
   release channel they already use.

### Non-Goals

- **Single-domain routing (GATE).** The routing layer that puts modules
  behind one domain is owned by the GATE project and has its own timeline.
  Until GATE is available, the monolith is configured with the marketplace
  URL and that origin is added to the CSP.
- **Module discovery.** The monolith cannot yet discover which LabBench
  modules are deployed. The marketplace location is monolith configuration
  for now.
- **Migrating specific product surfaces.** Each surface remains a consumer
  of the platform and is tracked with its owning team. This document
  covers the platform, not the migrations.

### Constraints today

- **No single domain yet.** Until GATE delivers routing for all deployment
  types (Omnibus through Kubernetes), the monolith is configured with the
  marketplace URL and that origin is added to the CSP so MFEs can be
  embedded from it.
- **No module discovery.** The monolith cannot discover which modules are
  deployed. The marketplace location is monolith configuration, and the
  manifest must work without discovery.

## Decisions

- [ADR 001: Tooling repository strategy](decisions/001_tooling_repository_strategy.md) -
  Monorepo for tightly coupled tooling, polyrepo for standalone utilities.
  Also captures the open question of where MFE application code lives.
- [ADR 002: Reusable testing approach](decisions/002_reusable_testing_approach.md) -
  One `@gitlab/frontend-tests` package with unit, integration and
  browser-driven layers shared by the monolith, MFEs and LabBench modules.
  Amended 2026-11-18: tests mount through `@gitlab/mfe-shell`, the host side
  follows the marketplace index, and `mfe-scripts create` scaffolds the setup.
- [ADR 003: Module-carried packaging and serving](decisions/003_module_carried_packaging_and_serving.md) -
  A LabBench module ships its MFE behind one source protocol; the monolith
  pulls a catalog, serves it from its own origin, and the module declares its
  placement within a monolith-owned vocabulary. Amended 2026-11-12: several
  versions per application with a default, source-relative paths, declared
  clients and capabilities; decision 7 closed by ADR 006.
- [ADR 004: Package lifecycle](decisions/004_packages_group_and_shared_setup.md) -
  Reusable packages live in `gitlab-org/frontend/toolkit`, share their
  setup through `@gitlab/frontend-config`, and follow one process for
  publishing, maintainership and retirement. Amends ADR 001's tooling
  monorepo to a single package.
- [ADR 005: MFE inter-app communication](decisions/005_mfe_inter_app_communication.md) -
  Communication between MFE applications is deferred. The platform covers shell-to-MFE
  communication only. Raise new needs in `#g-ui_platform` before adding a channel or
  shared state solution.
- [ADR 006: Mount contract v1 and its extensibility](decisions/006_mount_contract.md) -
  Fixes ADR 003's open mount contract: six `MountProps` keys, clients and feature flags
  the manifest declares and the host provides, namespaced capability ids, and a major/minor
  rule for growing the contract without breaking consumers. Amended 2026-12-07: an
  application may add Apollo type policies at mount.
- [ADR 007: Marketplace as a static pull-model source in object storage](decisions/007_marketplace.md) -
  One GitLab-operated source for micro-frontends without a module of their own (a module
  that carries its UI serves it itself, ADR 003): reviewed, append-only lock
  files pin every version by digest; a single publisher writes immutable per-version
  objects that instances pull. Object storage is the target, GitLab Pages the
  transitional backend. Names the twelve controls that write access to the source requires.
- [ADR 008: Version selection and per-instance overrides](decisions/008_version_overrides.md) -
  Resolution order dev server, instance override, source default; overrides in
  `mfe_version_overrides`, changed only through the admin REST API with server-side
  re-verification and audit events; a Sidekiq cron keeps the catalog warm; one
  `Renderable.can_render?` predicate decides rendering on every surface.
- [ADR 009: Host runtime ownership](decisions/009_host_runtime.md) -
  `@gitlab/mfe-shell` is the only host runtime on every surface (monolith, development
  host, tests); the monolith keeps an adapter with no application names; a
  `runtimeFactory` seam keeps a build-time host reachable without a contract change.
- [ADR 010: Scaffolding responsibilities](decisions/010_scaffolding.md) -
  `@gitlab/mfe-scripts create --into` owns the frontend scaffold in every layout and
  `mfe-scripts source` lays out the source any module serves; repository generators and
  LabBench delegate to a pinned version instead of carrying templates; one validator and
  one CI template. Refines ADR 004's "How do we create new
  packages?" for applications; ADR 004 links back.
- [ADR 011: Internationalization](decisions/011_internationalization.md) -
  Each MFE owns vue-i18n catalogues keyed by their English, round-tripped by CI through
  one shared Crowdin project separate from `gitlab-ee`; ported strings keep the monolith's
  translations, and control over who can change translations tightens in steps. Who
  translates new strings is open with the localization team.
- [ADR 012: Accessibility testing](decisions/012_accessibility_testing.md) -
  Draft. Which accessibility checks each test layer of `@gitlab/frontend-tests`
  owns, so that micro-frontends neither repeat nor miss them.
- [ADR 013: Shared AI instructions](decisions/013_shared_ai_instructions.md) -
  Draft. Shared agent rules live in `@gitlab/frontend-config` and are committed into each
  repository's `AGENTS.md` by a sync merge request when they change; repositories skip
  rules by ID, freeze them or opt out. Answers ADR 004's open question 9.

## Preparing your application for MFE extraction

Teams that own a frontend surface in the monolith can reduce future
migration cost by moving toward MFE-compatible patterns today. None of
these steps require the MFE platform to be ready; each one improves the
codebase independently.

### Extract shared utilities

Move pure, reusable functions out of the monolith and into
[`@gitlab/frontend-utils`](https://gitlab.com/gitlab-org/frontend/utils).
The fewer monolith-internal imports an application carries, the smaller
the surface to untangle when extracting it. Examples already migrated
include `parseBoolean` and `normalizeHeaders`.

### Shift test coverage to integration tests

Unit tests that mount a component and mock every dependency couple the
test suite to internal implementation. Integration tests that exercise
user-visible behavior through rendered output are portable: they work
the same whether the application runs inside the monolith or standalone.
Use [`@gitlab/frontend-tests`](https://gitlab.com/gitlab-org/frontend/tests)
for shared test plumbing (fixtures, MSW request handlers, Jest
configuration) so the same test infrastructure works in both contexts.

### Minimize HAML data injection

Every `data-*` attribute passed from HAML to a Vue mount point is a
coupling point to the Rails rendering layer. Keep mount-time inputs
minimal and rely on API calls instead. The mount contract is fixed in
[ADR 006](decisions/006_mount_contract.md): the host passes the page's
resources, the declared clients, the placement props, the declared feature flags,
preferences and services, and nothing else. The less an application depends on
server-rendered HTML attributes for things like project paths, feature
flags, and user permissions, the easier it is to extract.

### Move away from resource kind checks

Many applications today receive a flag like `isGroup` or `isProject` from HAML and branch
on it: one query for groups and another for projects, one URL shape here and another
there. This works in the monolith because the page always knows what it is rendering.
Once an application is extracted, that is no longer the case. The host passes
`context.resources`, which tells the application **where** it is mounted (the path of the
group or project) but not **what kind** of resource it is.

[ADR 006](decisions/006_mount_contract.md)
explains why the kind is not a first-class part of the contract. If the contract carried
it, every `isGroup` branch we have today would get an official source, and a contract
field is hard to remove once applications read it. With organizations and more namespace
kinds ahead, each kind an application branches on is also coupling it has to revisit
later.

This means every kind check is code that needs a new input after extraction. The good news
is that most of these checks are not really asking "is this a group?". They use the kind
as a shortcut to answer a different question, and the API can usually answer that
question directly. If we move those branches onto the API now, there is nothing left to
untangle when the application moves out.

The `namespace(fullPath)` query is what makes this possible: it accepts a group path or a
project path alike, so the application can ask one query without knowing which one it got.

#### Permissions

A common pattern is picking a permission based on the kind, like
`isGroup ? canAdminGroup : canAdminProject`. What the code actually wants to know is
whether the current user can perform an action. `namespace.userPermissions` answers that
for the action itself, so the component asks for the exact ability it needs and the kind
never comes into it.

#### Links

Another common pattern is building URLs by hand, because group routes live under
`/groups/` and project routes don't. The API already returns `webPath` and `webUrl` for
any namespace, so we let the API own the URL shape. That way, if routing changes, the
application doesn't have to.

#### Queries

Some components hold a `groupFooQuery` and a `projectFooQuery` and pick one based on the
kind. When the same data exists as a field on `namespace(fullPath)`, we use that instead
and the pair collapses into a single query.

Putting the first two together:

```graphql
query namespaceContext($fullPath: ID!) {
  namespace(fullPath: $fullPath) {
    webPath
    userPermissions {
      adminLabel
    }
  }
}
```

```javascript
// Before
const homePath = isGroup ? `/groups/${fullPath}` : `/${fullPath}`;
const canManageLabels = isGroup ? canAdminGroup : canAdminProject;

// After
const homePath = namespace.webPath;
const canManageLabels = namespace.userPermissions.adminLabel;
```

#### When the API has no answer yet

Some branches cannot move yet, for example lookups that only exist as separate group and
project queries. That is an API gap, not something your application should work around on
its own. If you find one, raise it with your team so you can start addressing it. In the
meantime, keep the branch inside the component that needs it rather than in shared state
or mount inputs, so it stays easy to find and delete once the API catches up.

If a kind check is a hard blocker for you today, you can technically pass the flag from
the host through your own placement props. We don't recommend it: the flag sits outside
the contract, so the platform does not test or support it, and your application owns that
coupling. Treat it as a temporary bridge while you close the API gap, not as a pattern to
copy.

## Prior art and existing work

- [Architecture RFC](https://gitlab.com/gitlab-org/frontend/gitlab-mfe/-/blob/main/docs/architecture-rfc.md)
  (Rafa Frederico, 2026-04-23): validates Module Federation 2.0 runtime
  integration with the Webpack 4 host, the `mount`/`unmount` ABI, and
  same-origin serving.
- [Architecture counter-RFC](https://gitlab.com/gitlab-org/frontend/gitlab-mfe/-/blob/main/docs/architecture-counter-rfc.md)
  (Illya Klymov, 2026-07-12): proposes versioned and integrity-verified
  delivery, layered contract ownership, rspack as the build tool, and
  registry-first phasing. Accompanied by a working implementation
  (!245014).
- [Frontend Decomposition design document](../modular_monolith/frontend/_index.md):
  covers the monolith-side modularization that MFEs consume from outside.
- [MFE registry](https://gitlab.com/gitlab-org/frontend/gitlab-mfe-registry):
  existing prototype for publishing MFE assets to GCS with SHA256 checksums
  and version manifests.

## Alternative solutions

### Do nothing

Product surfaces remain coupled to the monolith release cycle. Teams
cannot deploy independently. External modules have no standard UI path.
Vue 3 adoption is blocked on a monolith-wide migration.

**Pros:** No new infrastructure to build or operate.

**Cons:** Coupling cost grows
with the number of teams and surfaces.

### iframes

Each surface is loaded in an iframe pointed at the module's own domain.

**Pros:** Strong isolation. No shared JavaScript scope.
**Cons:** Poor UX (no shared navigation, double scrollbars, no
shared authentication without postMessage). Accessibility and
performance penalties. Does not meet the "one domain" requirement.

### Build-time integration (npm packages)

Each surface is published as an npm package and compiled into the monolith
Webpack build.

**Pros:** No runtime federation overhead. Single build graph.
**Cons:** Does not solve independent deployment or rollback. Every surface change
still requires a monolith release. Does not help external modules.

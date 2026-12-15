---
title: "MFE Platform ADR 003: Module-carried packaging and serving"
description: "Decides how a LabBench module ships a micro-frontend, how the monolith discovers it, serves it from its own origin, and lets the module declare its placement. Amended 2026-11-12: several versions per application, source-relative paths, declared clients and capabilities."
creation-date: "2026-10-20"
authors: ["@xanf"]
toc_hide: true
---

## Amendments

- **2026-11-12.** Decisions 1, 2 and 3 are amended so that a source lists several
  versions of an application with a default, every path in the index is relative to
  the source, the manifest declares the clients and capabilities an application needs,
  and the monolith serves any listed version. Decision 7 is closed by
  [ADR 006](006_mount_contract.md), the catalog refresh of decision 2 is settled by
  [ADR 008](008_version_overrides.md), and the trust model of decision 9 is extended
  for a shared source by [ADR 007](007_marketplace.md). The amended text is marked
  *Amended* below; the original wording is in this file's history.

## Context

The [design document](../_index.md) lists one goal the first two ADRs do not
touch: a LabBench module, a separately deployed service, needs a standard way
to put UI into the GitLab shell. Today each module would invent its own
integration. The marketplace that will later distribute standalone MFEs is
itself such a module, so whatever we decide has to work before any marketplace
or registry exists.

This ADR records the decisions validated by the first end-to-end
module-carried MFE on a Caproni rig. A module built with `bench` contains a
Vue application and an API. GitLab finds the application, puts it in the
Admin sidebar and in a page slot, serves it through its own origin, and in
development reloads it from the module's dev server. GitLab did not change
for the application.

Implementation and discussion:

- Validation issue with the demo video and the known problems:
  [work item 634099](https://gitlab.com/gitlab-org/gitlab/-/work_items/634099)
- GitLab side: [merge request 262539](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/262539)
- Module side (`bench`): [merge request 192](https://gitlab.com/gitlab-org/lab-bench/bench/-/merge_requests/192)
- Reference module: [bench-mfe-demo](https://gitlab.com/gitlab-org/frontend/playground/bench-mfe-demo)

### Constraints

- **No module discovery.** The monolith cannot discover deployed modules.
  The list of sources is monolith configuration, and the design must work
  with nothing but that list.
- **No single domain yet.** Until GATE delivers routing, the browser may
  only reach what the monolith can serve or proxy. Sources may be
  cluster-internal.
- **No registry.** The marketplace is a module that has not shipped. The
  protocol must let a module appear without a prior registration step,
  otherwise the marketplace cannot bootstrap itself.
- **Module-owned release cycle.** A module and its UI release together,
  from the module's repository. ADR 001 already treats this as polyrepo by
  construction.

## Decisions

### 1. One source protocol for every surface

Every MFE source, whether a LabBench module, the future marketplace, or a
static directory, serves the same three things:

- `/-/mfe/index.json`: the applications the source carries. *Amended:* each
  application lists every version it serves (`versions[]`, each with its
  manifest path and manifest SHA-256) and names one of them as `default`. The
  top-level `version`, `manifest` and `manifest_sha256` fields stay and mirror
  the default, so a consumer of the original shape keeps working.
- `/-/mfe/<app>/<version>/gitlab-mfe-manifest.json`: the sidecar manifest
  (schema 1) with the entry file, the files with their digests, and the
  placement block. *Amended:* the manifest also declares `clients[]` (the
  host-provided clients the application uses) and top-level `requires[]`
  (namespaced capability ids), and each placement entry may carry `props`.
  [ADR 006](006_mount_contract.md) defines their meaning.
- `/-/mfe/<app>/<version>/*`: the files. A version's files never change.
  *Amended:* emitted files are content-addressed (an 8-hex content hash in the
  name), so a new version never reuses a file name with different bytes, and
  the manifest URL a page receives carries a `?d=` digest query parameter that
  keys browser caching to the manifest's content.

*Amended:* every `manifest` path in the index is **relative to the source**
and starts with `/-/mfe/<app>/<version>/`. A consumer joins it to the source
URL by string concatenation, never by URL resolution, so a source served
under a path prefix (a preview deployment, a mounted site) works unchanged.

The protocol is the integration surface. Anything that serves these paths is
a source, so a pure static source works for everything except an API proxy.
This is also what lets the monolith test the mechanism against a fixture
source instead of a running module (decision 5).

**Alternative not taken:** a registry that must know an application before
GitLab shows it. It adds a service between a module and its UI, and it
cannot host the marketplace, which has to appear first.

**Deliberately open:** the exact manifest fields beyond what the JSON schema
in the monolith requires today. The LabBench `Assembly.ui` field is recorded
separately as an LB-D in LabBench.

### 2. Catalog in the monolith, pull model

`mfe.sources` in `gitlab.yml` lists the sources. The catalog reads each
source's index, validates each manifest against the JSON schema, verifies the
manifest's digest, and caches manifests by digest. *Amended:* the catalog
keeps every listed version of an application, not only one, and resolves the
version to serve as [ADR 008](008_version_overrides.md) decides: a local dev
server in development, then an instance override, then the source's default.

**Alternative not taken:** modules push their registration into GitLab, or a
sources table in the database. Both need a registration step that does not
exist yet. Either may replace the pull model once module discovery lands in
the monolith; that is outside this platform's scope, and the manifest
protocol does not change when it does.

**Known shortcut, resolved:** the first implementation refreshed the catalog
inside a web request. *Amended:* refresh is a Sidekiq cron that keeps the last
good listing per source and warms the served manifests. The request path calls
a source only to build a cold cache, at most once per process under a lease
with a 5-second budget, and never otherwise
([ADR 008](008_version_overrides.md), decision 3).

### 3. Delivery through the GitLab origin

Workhorse serves `/-/mfe/<app>/<version>/*` and `/-/mfe/<app>/api/*` with
`send_url` from the source the catalog resolved. The browser speaks only to
GitLab. A module can stay inside the cluster network, and the CSP does not
grow per module. *Amended:* any version the source lists is served, not only
the one the page resolved, so a page that was rendered before a default
changed still loads the files it asked for; a request for an unlisted version
is 404. The `?d=` query parameter is a cache key for the browser and is not
forwarded to the source.

**Alternative not taken:** the browser loads files from the module with
CORS, or delivery through GitLab Pages. Both expose the module's origin to
the browser and need per-module CSP and network reachability.

GATE may later provide the same property at the routing layer. If it does,
this decision is replaced at the edge and nothing above Workhorse changes.

### 4. The module declares its placement; the monolith owns the vocabulary

The `gitlabMfe.placement` block in the UI's `package.json` has `navigation`,
`routes`, and `slots`. The build copies it into the manifest. GitLab reads it
from the manifest and contains no application name in its code.

The split of responsibility is:

- **The monolith owns the vocabulary.** Which panels exist (`admin` today),
  which slots exist (`dashboard_top` today), which permissions an entry may
  require (`admin` today). A page reserves a slot with `= mfe_slot('name')`.
  A manifest can only name spots the monolith has published.
- **The module declares its claim.** Which panel entries it adds, which
  slots it fills, and which expose mounts where.
- **The monolith arbitrates.** A reserved list in the monolith names the
  spots that first-party surfaces own (a route, a slot, a sidebar
  `item_id`). A manifest entry that lands on a reserved spot is dropped with
  a warning, and the registered application renders. On open spots, source
  order in `mfe.sources` wins, and every collision is logged and counted.
  Silent precedence is not acceptable.

The reserved list and the collision metric are not in the demo. They are the
first follow-up on the monolith side; see Consequences.

**Why the module declares.** When someone installs a module they expect it to
appear at a predictable place without a monolith release. Jira extension
modules, VS Code `contributes.menus`, and Backstage plugins all have the
extension name the host's public contribution points, and the host owns the
set of points and arbitrates. Without this, the marketplace cannot add its
own Admin entry, and each new module waits on a monolith MR to be visible.

**Alternative not taken:** placement configuration in GitLab for each
application. It gives the consumer a central map of what mounts where, which
is easier to read and to test, and it is the right model for first-party
surfaces that must never be displaced. That is what the reserved list keeps.
As the only model it breaks the marketplace bootstrap and reintroduces a
monolith MR per module.

### 5. Testing ownership follows the protocol

Monolith specs never depend on a live module. The monolith tests the
mechanism against a fixture source that serves a static index and manifest:
an application that declares slot X mounts in slot X, a reserved spot is
protected, a collision is logged. A module tests its manifest against the
published JSON schema as a contract test in its own pipeline. A first-party
application that must be present is listed in the monolith's reserved list,
and its absence fails loudly there.

This keeps a change in a module repository from breaking the monolith's
`master`, which was the main objection to module-declared placement. It is
consistent with ADR 002, which already has each side test against the
other's published contract rather than a checkout.

### 6. One application, several exposes

An application exposes `./App`, `./DashboardWidget`, and other entry points.
The manifest places each expose. A navigation entry can name its expose; the
default is `./App`. Rule: one application per thing that is operated and
versioned independently.

**Alternative not taken:** one application per placement. It multiplies
versions and manifests for things that always ship together.

### 7. Mount contract and shared runtime

Each expose exports `mount(el, props)` and `unmount(el)`. One Module
Federation runtime serves all applications on a page. GitLab builds the
injected clients from its own instances, so an application neither imports
GitLab internals nor builds its own HTTP client.

**Closed by [ADR 006](006_mount_contract.md)**, which fixes the six keys the
host passes, the clients an application declares in its manifest, and the
capability ids and refusal codes. For the record, the original open question
was what the host injects, and whether an application declares what it needs.
The demo passed an `axios` instance bound to the application's API proxy as a
placeholder. The concern on record was that "the shell gives everything, the
application takes what it needs" repeats the growth of HAML data attributes.
The preferred direction was that the manifest, which is already the
declaration surface, lists the clients an application requires, and the host
instantiates lazily. The original text deferred the first contract to a later
ADR once a second consumer existed; ADR 006 is that ADR, and the contract it
fixes follows the preferred direction.

### 8. CSS isolation with a selector prefix

The build prefixes each selector with `.mfe-<app>`. `:root`, `html`, and
`body` become that class. The host adds the class to the mount element.
`@keyframes` names stay global. Styles an application adds at run time are
not isolated.

Monolith styles still reach into an application. The mitigation is to keep
reducing global selectors at the monolith level, which the Frontend
Decomposition work already pursues, rather than build a second mechanism at
the MFE level. A reset at the `.mfe-<app>` boundary is a possible partial
mitigation and is not adopted here.

**Alternative not taken:** `@scope`, which is not Baseline before mid-2028
on the browsers GitLab supports. Shadow DOM was not examined; it isolates
styles fully but cuts off `@gitlab/ui` global styles and complicates focus
and portal behaviour.

### 9. Trust model

A module-carried application has the trust of its module. It is first-party
JavaScript on the GitLab origin. Each user who can reach the proxy can call
the module's API, so authorization is the module's responsibility behind
that proxy.

The digests in the manifest are verified for the manifest itself and are
used as cache keys for files. GitLab does not compare the bytes Workhorse
streams with the digests listed in the manifest. This is a deliberate
scoping, not an oversight: a source is instance-operator configuration, and
integrity checking of module bytes against a module-published digest adds no
trust. Readers should not assume subresource integrity exists on this path.

*Amended:* this model assumes that a source is configuration of the instance
operator. A shared, GitLab-operated source serving many instances changes
that premise; [ADR 007](007_marketplace.md) records the trust statement and
the controls that such a source requires.

## Consequences

- A LabBench module gains a UI unit through `bench ui create`, and
  `bench build` writes the sidecar manifest and embeds `dist/` into the
  binary, which serves the source protocol. Only Go assemblies serve files
  today.
- The monolith gains the catalog, the Workhorse routes, the host runtime,
  `mfe_slot`, and a per-panel menu that reads the catalog. All behind the
  existing `mfe_enabled` kill switch.
- Follow-ups on the monolith side, in order: ~~catalog refresh in a Sidekiq
  cron~~ (done, ADR 008); the reserved list and collision metric from decision
  4; the fixture source and the specs from decision 5; application names
  prefixed by module name to remove cross-source name collisions;
  ~~a short overlap where a module keeps serving its previous version so a
  release does not 404 for one catalog TTL~~ (solved by listing several
  versions and serving any listed one, amendment of decisions 1 and 3).
- Follow-ups on the module side: `bench build` rebuilds the UI on content
  change rather than on a version bump, ~~and writes the one version into the
  manifest, the index, and the binary~~ (superseded: a source lists several
  versions with a default, amendment of decisions 1 and 3).
- Development reload depends on an external tool (portless) and its route
  file. GitLab reads it only in development, and when it is absent GitLab
  loads the deployed application. This dependency is accepted until a
  replacement needs no per-developer configuration either.
- The LabBench `Assembly.ui` schema field is recorded as an LB-D with GitLab
  as the named consumer.
- ~~A later ADR fixes the mount contract (decision 7)~~ (done, ADR 006); the
  shared-module strategy is still open, and the demo ships a Vue 3 per
  application on purpose.

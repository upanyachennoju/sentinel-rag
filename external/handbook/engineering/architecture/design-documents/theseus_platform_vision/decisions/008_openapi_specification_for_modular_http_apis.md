---
title: "Theseus ADR 008: Modular HTTP APIs ship an OpenAPI specification that meets a platform quality bar"
owning-stage: ""
description: "Decision that every modular feature exposing a GitLab-designed HTTP JSON API ships an OpenAPI 3.1 specification meeting an API Platform quality bar, with the production method left to the team and Lab Bench scaffolding and enforcing the bar."
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Accepted.**

## Context

### Goals

This ADR gives modular features one shared way to describe their HTTP APIs:

1. **Guardrails.** Every modular HTTP API has a specification that is linted, complete against its declared routes and checked for breaking changes before it reaches consumers.
1. **Consistency.** API consumers and platform tooling get the same kind of contract from every modular feature, whatever its runtime, instead of a different approach per team.
1. **Less toil.** Lab Bench scaffolds the specification and CI enforces the bar, so a team building a new modular feature starts from a working specification rather than designing its own API process.

### Background

Theseus modular features are HTTP services in several runtimes. Lab Bench supports Rust and Go today and names Ruby and Python in its handler schema for later (decision [LB-D5](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D5-assembly-runtime.md)). Ruby features inside the monolith are a separate case.

Two models for producing a specification already exist at GitLab, with no house model to choose between them. [Artifact Registry](https://gitlab.com/gitlab-org/ops/artifact-registry/-/tree/main/api/openapi), the first modular feature to ship, hand-authors OpenAPI 3.1 in `api/openapi/`, lints it with Redocly in CI and verifies handlers against it with `kin-openapi` in tests, per its [API style guide](https://gitlab.com/gitlab-org/ops/artifact-registry/-/blob/main/docs/dev/api-style.md). The monolith generates its [specification](https://gitlab.com/gitlab-org/gitlab/-/blob/master/doc/api/openapi/openapi_v3.yaml) from Grape endpoint definitions with the [`gitlab-grape-openapi`](https://gitlab.com/gitlab-org/ruby/gems/gitlab-grape-openapi) gem.

A generated specification is only as complete as the generator's view of the code. Anything the generator cannot introspect is absent from the document, and nothing reports the gap.

[ADR 001](001_protobuf_as_preferred_schema_language.md) says that where a contract crosses an HTTP boundary, OpenAPI is generated from the proto definitions. That path needs a proto definition of the HTTP contract. Lab Bench's `HTTPEndpoint` message in [`config/gitlab/bench/v1/inbound.proto`](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/config/gitlab/bench/v1/inbound.proto) carries only `methods`, `route` and `handler`, no request or response types, while `GRPCEndpoint` beside it is schema-complete. So no Lab Bench HTTP endpoint has a proto to derive from, and `HTTPEndpoint` will not gain request or response types (point 6).

The choice matters beyond style. It decides whether contract testing is load-bearing or tautological, what a breaking-change check has to compare, and whether tooling investment compounds across runtimes or forks per language. Three downstream epics wait on it: [epic 429](https://gitlab.com/groups/gitlab-org/quality/-/work_items/429) (ship a spec with every modular feature), [epic 432](https://gitlab.com/groups/gitlab-org/quality/-/work_items/432) (block breaking API changes in CI), and [epic 434](https://gitlab.com/groups/gitlab-org/quality/-/work_items/434) (contract testing framework). The parent epic is [epic 465](https://gitlab.com/groups/gitlab-org/quality/-/work_items/465).

The API Platform team enumerated seven models along the axis of what stops code and specification drifting: code-first generated; spec-first verified by tests; spec-first enforced by generated server code; spec-first enforced by the Lab Bench chassis; proto-first through `HTTPEndpoint` schemas; proto-first through gRPC transcoding; and an outcome standard that mandates the artifact and a quality bar, but not the method. The full table is in [`gitlab-org/gitlab#624041`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624041#note_3896261398).

The API Platform team then tested a proposed lint ruleset (a configuration file of named lint rules, each set to `error`, `warn` or `off`) and a skeleton generated from `bench.yaml` against Artifact Registry's two specifications and the monolith's specification in [`gitlab-org/gitlab#624043`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624043#note_3928667883). Points 3 and 7 and the consequences below cite those results.

## Decision

**Every modular feature that exposes a GitLab-designed HTTP JSON API ships an OpenAPI 3.1 specification that meets the API Platform quality bar; how the specification is produced is not mandated, beyond the route authority set out in point 5.**

1. **Scope.** Applies to GitLab-designed HTTP JSON APIs, external and internal. Internal endpoints are specified rather than exempted, and are hidden from the rendered API reference by marking each operation with `x-internal: true` (point 2).
1. **Location and version.** Each assembly with HTTP inbound endpoints ships one OpenAPI 3.1 document, at `openapi/<assembly>-v1.yaml` in the component repository, and no document spans assemblies. A team that wants some operations left out of the rendered API reference marks them `x-internal: true` in the assembly's document. The API reference UI hides those operations, but they stay in the document, so they are still linted and still compared with `bench.yaml`: `x-internal` hides operations in the UI only, and the published document still contains them. The assembly is the deployable unit with its own listeners ([LB-D20](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D20-scaffold-layout.md), [LB-D21](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D21-template-split.md)), so one document per component would merge independently deployed surfaces into one file. To give a component an additional API surface, such as an internal API, the team scaffolds an additional assembly in the same component repository, and that assembly gets its own document at `openapi/<assembly>-v1.yaml`. The assemblies share the repository's code and can use the same backing resources, but each deploys as its own service with its own listener. An internal assembly's document is the internal document that point 3 leaves out of the public API reference: it is not registered, so the reference never fetches it. Multiple documents per assembly may come later, but are not part of this decision.
1. **Quality bar, owned by the API Platform team:** a standard GitLab lint ruleset; completeness with respect to the declared inbound HTTP routes, so that the assembly's document contains every declared route; breaking-change detection between versions; registration in the [public API reference](https://gitlab.com/groups/gitlab-org/quality/-/work_items/428), unless the component opts out or the document is internal. The ruleset is the bar, and the tool that runs it is an implementation detail. Today that tool is Redocly, which Artifact Registry already uses.
   - **Ruleset.** The [proposed ruleset](https://gitlab.com/gitlab-org/gitlab/-/work_items/624043#note_3928667883) extends `minimal`, one of the named presets Redocly ships, and sets every other rule explicitly, so the one file is the whole platform bar. A rule is an error when a violation misleads or blocks an API consumer or a generator, such as an unresolved reference, an undeclared path parameter, a missing `operationId` or a missing description. A rule is a warning when it points at a real defect that does not break a client. Pure style rules are off. The ruleset is a floor: a service may add its own rules, as Artifact Registry does for `x-gitlab-lifecycle`.
   - **Calibration.** The ruleset is set for new modular features. It is not relaxed to accommodate the monolith's generated specification (point 7).
   - **Versioning.** Each service pins the ruleset to one specific release in its own lint configuration, separately from the version of the CI component it includes, and the pin is never a tag that moves. A rule change reaches a service only when that service moves its pin, not when it upgrades its CI components, and local lint runs use the same configuration so they match CI. The ruleset does not ship inside the CI component because component version tags move to the latest patch release and services upgrade their shared components together, so a routine upgrade would carry rule changes to every service at once. With Redocly, for example, the pin is an `extends` entry that points at the ruleset's URL at a full release tag.
   - **Tier metadata.** `x-gitlab-tier`, which the monolith's generator defaults to `free`, is not part of the bar for now. Tiers may well still apply to modular features, but consumption pricing may change how they are expressed, so this decision records the gap rather than designing for it.
   - **Registration.** A document is registered by listing it in `src/config/registrations.json` in `gitlab-org/api-docs`. The team adds the entry, and an API Platform code owner approves it. An internal document, or one whose component opts out, is not listed. The public API reference hides operations marked `x-internal: true` in its UI, but they stay in the published document (point 2). A listed document is published whole to a public repository, so a document in a private repository is never listed. The steps are in the [publishing guide](/handbook/engineering/architecture/design-documents/theseus_platform_vision/openapi_publishing/).
1. **Method is the team's choice:** code-first generation (the monolith's Grape path, or a runtime-specific generator), spec-first hand authoring (Artifact Registry's path), or proto-derived, where a proto definition of the HTTP contract exists. Each must produce documents that pass the bar. For Lab Bench services, the method governs everything except the route set, which comes from `bench.yaml` (point 5).
1. **Lab Bench scaffolds and enforces the bar** (this is the part that needs Lab Bench agreement).
   - **Authority.** Where `bench.yaml` is present, it is authoritative for the route set, and the specification is authoritative for everything else: request and response schemas, descriptions and examples. Where `bench.yaml` is absent, the specification is authoritative for everything.
   - **Scaffold and build.** Each assembly with HTTP inbound endpoints has one OpenAPI document, at `openapi/<assembly>-v1.yaml` (point 2). `bench scaffold` generates it from the assembly's declared routes: the path, one empty operation per method, and the path parameters. It adds nothing `bench.yaml` doesn't declare, so there is no `operationId`, grouping or placeholder schema: invented names stick in generated clients, and placeholders pass the ruleset while hiding unfinished work. `bench build` writes the document when it's missing. Like handler skeletons ([Lab Bench MR 140](https://gitlab.com/gitlab-org/lab-bench/bench/-/merge_requests/140)), neither command ever writes inside an existing document. `bench check`, `bench build` and `bench scaffold` compare the document with the declared routes, and print a warning for each route missing from the document and each operation in the document that `bench.yaml` doesn't declare, such as a removed route. The warnings don't fail a command; `bench check --strict` fails on them. A missing document isn't reported, because `bench check` runs before the first scaffold and scaffold or build creates it. No CI job enforces route agreement or a committed document today; that may be added later. Bench does not print a stanza to add. A seeded document is a starting point, not a passing one: the team still writes the `operationId`, summary, description, responses and security that the ruleset requires.
   - **Lint.** The ruleset lint runs in merge request pipelines and release pipelines through a CI component that the API Platform team owns, and a release fails without a passing specification. It does not run inside the `bench` binary (see the Redocly consequence below).
   - **Existing services.** For a service that already has a specification but no `bench.yaml`, a one-time import may seed `bench.yaml` route stanzas from the assembly's document with `handler: TODO`, for a human to review once. Ongoing two-way synchronisation is not supported: it would leave neither file authoritative, and the transformation loses information in both directions.
1. **Relationship to ADR 001.** This ADR does not reopen ADR 001. ADR 001's proto-derived OpenAPI remains preferred where an HTTP contract is defined in proto, such as a gRPC service with HTTP annotations. This ADR fills the gap that ADR 001's fourth step leaves when there is no proto to derive from, which is every Lab Bench HTTP endpoint. `HTTPEndpoint` will not grow request or response schemas ([`gitlab-org/gitlab#624042`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624042)): it does not reference message types the way `GRPCEndpoint` does, and it does not declare query parameters or response content types. Those stay in the adapter contract, as fields on the handler's typed `Request` and `Response`. So proto-derived applies to a Lab Bench service only where it defines its HTTP contract in proto, as a gRPC service with HTTP annotations.
1. **Positions of existing specifications.** Both Artifact Registry documents pass the proposed ruleset today with no errors. The internal GitLab API document has 9 `operation-tag-defined` warnings, because its operations use tags that are not listed at the top level. Artifact Registry conforms once the standard ruleset replaces its local Redocly configuration. Artifact Registry keeps its existing documents (`api/openapi/v1.yaml` and `gitlab-v1.yaml`) and is not required to adopt bench's one-document layout. The monolith's generated specification is outside this decision. It fails the proposed ruleset with 89 errors, 83 of them missing operation descriptions, and those results do not set the bar for modular features. Whether and when the monolith adopts the ruleset is a separate decision.

## Consequences

### Positive

1. **Language and framework neutral.** No method is mandated, so no runtime waits on a GitLab-owned generator, and Rust, Go and later runtimes are on equal footing from day one.
1. **Every component has a specification from the first scaffold,** and a route declared in `bench.yaml` cannot go missing from the assembly's document without a warning from `bench check`, `bench build` and `bench scaffold`.
1. **One ruleset gives every specification the same baseline.** API consumers can rely on every modular feature's reference meeting the same bar: every operation has an `operationId`, a summary and a description, and every parameter is described. Engineers who move between modules or teams work to one standard rather than learning each team's own.
1. **Tooling investment compounds.** The ruleset, the diff tool and the reference renderer serve every method.
1. **Downstream epics gain a definite scope.** Breaking-change detection is a specification diff; contract testing is the verification floor for payload fidelity.
1. **Preserves team autonomy over workflow** while enforcing one contract for API consumers.

### Negative

1. **Payload fidelity is not guaranteed.** Request and response schemas are hand-authored under most methods, and nothing in this decision checks them against the handler. Contract testing ([epic 434](https://gitlab.com/groups/gitlab-org/quality/-/work_items/434)) becomes load-bearing rather than optional. The payload contract already exists in code: the generated Lab Bench entrypoint binds each route to its handler package's `Request` and `Response` types, and the chassis deserialises into them. Deriving specification schemas from those types is a possible later step, but it would be per language, because `HTTPEndpoint` does not declare them (point 6).
1. **`bench.yaml` completeness becomes load-bearing.** A representative subset of routes, as in the current Artifact Registry example in the Lab Bench repository, would yield an incomplete specification. That example declares 8 of the roughly 96 method-and-route pairs that Artifact Registry's Go handlers serve, and a skeleton generated from it matches only 2 of the 59 method-and-path pairs in Artifact Registry's two documents. The other 6 skeleton routes are protocol-defined.
1. **Route comparison needs translation.** Route syntax differs (`:id` in `bench.yaml`, `{id}` in OpenAPI), and `HTTPMethod` does not yet cover `OPTIONS`, so those routes cannot be seeded or compared until the enum is extended ([tracked gaps](https://gitlab.com/gitlab-org/lab-bench/bench/-/tree/main/examples/artifact-registry?ref_type=heads#gaps-found)).
1. **Redocly is a Node tool,** and the `bench` CLI is Rust with no Node dependency, so the lint runs through a CI component rather than inside the CLI binary. `bench check`, `bench build` and `bench scaffold` report route agreement locally, but not the ruleset.
1. **Bench supports one document per assembly.** It cannot split an assembly's routes across documents, so an additional API surface means an additional assembly, and so an additional deployed service. It also cannot leave protocol-defined routes (npm, Maven, OCI) out of the comparison, so those routes show as missing.
1. **Renaming the document is not supported.** If it is renamed, `bench build` writes a new `openapi/<assembly>-v1.yaml`.
1. **Nothing in CI enforces route agreement or a committed document yet,** so a document can merge missing or out of step with `bench.yaml`. Enforcement may come later.
1. **The cost lands on the Lab Bench team** while the benefit lands on API consumers and the API Platform team.
1. **The public reference carries two specification versions for a period:** 3.0 from the monolith and 3.1 from modular components. The renderer ([epic 433](https://gitlab.com/groups/gitlab-org/quality/-/work_items/433)) must accept both.

## Alternatives Considered

### Alternative: Mandate code-first generation

#### Approach

Every runtime adopts or builds a generator that emits OpenAPI from handler code, as the monolith does with `gitlab-grape-openapi`.

#### Why Not Chosen

1. GitLab owns exactly one generator, and it serves only Ruby applications that use Grape. Lab Bench fixes one HTTP framework per runtime (`axum` for Rust, LabKit httpserver for Go), and third-party generators exist for some of them, but each would need adapting to GitLab's conventions and the ruleset, and GitLab would own one integration per runtime. We could consider providing generators in the future, as we do today for Grape, but mandating them now would block every runtime on that work.
1. A generated specification is only as complete as the generator's view of the code, and omissions are not reported.
1. Contract testing becomes tautological, since a specification cannot disagree with the code it was derived from.

### Alternative: Mandate spec-first authoring with contract tests or generated server code

#### Approach

The hand-authored document is the source of truth. Drift is caught by per-language contract tests (Artifact Registry today) or prevented by generating server interfaces from the document (`oapi-codegen` in Go).

#### Why Not Chosen

1. Verification is per language, mature in Go, weaker in Rust, absent for Ruby.
1. It forbids the monolith's working generated path, forcing migrations with no consumer benefit.
1. The same quality bar can be met by this method voluntarily, so mandating it adds constraint without adding assurance.

### Alternative: Spec-first enforced by the Lab Bench chassis

#### Approach

Lab Bench reads the OpenAPI document to derive the route table, the "OpenAPI escape hatch" the Lab Bench maintainers floated in [Lab Bench issue 46](https://gitlab.com/gitlab-org/lab-bench/bench/-/issues/46#note_3695983088), and the inbound layer validates requests against the document at runtime, making the specification load-bearing with no service-side code generation.

#### Why Not Chosen

1. It is the strongest drift guarantee, but it inverts the relationship between `bench.yaml` and the specification, requires runtime validation in each chassis runtime, and asks more of Lab Bench than the decision above, while the inbound layer is still being built.
1. It remains the natural next step if payload drift proves costly, and nothing in this decision precludes it.

### Alternative: Proto-derived, through `HTTPEndpoint` schemas or gRPC transcoding

#### Approach

Either `HTTPEndpoint` grows request and response types and a buf plugin emits OpenAPI, or HTTP JSON APIs are declared as gRPC services with `google.api.http` annotations, and the chassis transcodes.

#### Why Not Chosen

1. The `HTTPEndpoint` branch is ruled out. `HTTPEndpoint` will not grow request or response types ([`gitlab-org/gitlab#624042`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624042)), in line with the Lab Bench maintainers' [stated direction](https://gitlab.com/gitlab-org/lab-bench/bench/-/issues/46#note_3695983088).
1. Transcoding is language-neutral by construction and fully aligned with ADR 001, but unavailable today: `config/buf.yaml` has no code generation configured.
1. The declaration is only load-bearing if the inbound layer deserialises into it; otherwise it drifts like any hand-authored document.
1. Transcoding constrains REST idioms, fixes the error shape to `google.rpc.Status`, and cannot describe protocol-defined surfaces.
1. Transcoding is kept open as an acceptable method under the bar (point 4), should a service define its HTTP contract in proto.

## References

- [ADR 001](001_protobuf_as_preferred_schema_language.md) — the proto-derived OpenAPI step this ADR refines for the no-proto case.
- [Section 2.3 — What is an interface?](../#23-what-is-an-interface) — the interface this decision governs the HTTP shape of.
- [Section 2.3.2 — Preferred technology: Protobuf](../#232-preferred-technology-protobuf) — the proto-first position this ADR sits alongside.
- [Epic 465](https://gitlab.com/groups/gitlab-org/quality/-/work_items/465) — the parent epic.
- [`gitlab-org/gitlab#624041`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624041) — the option table and the decision discussion.
- [`gitlab-org/gitlab#624042`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624042) — the decision that `HTTPEndpoint` does not grow request or response schemas.
- [`gitlab-org/gitlab#624043`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624043) — the evaluation of the proposed ruleset and the `bench.yaml` skeleton against Artifact Registry and the monolith.
- [`gitlab-org/gitlab#624045`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624045) — conformance positions for existing specifications.
- [`gitlab-org/gitlab#624046`](https://gitlab.com/gitlab-org/gitlab/-/work_items/624046) — re-scoping the breaking-change and contract-testing epics.
- [Epic 429](https://gitlab.com/groups/gitlab-org/quality/-/work_items/429) — ship a specification with every modular feature.
- [Epic 432](https://gitlab.com/groups/gitlab-org/quality/-/work_items/432) — block breaking API changes in CI.
- [Epic 433](https://gitlab.com/groups/gitlab-org/quality/-/work_items/433) — the public API reference renderer.
- [Epic 434](https://gitlab.com/groups/gitlab-org/quality/-/work_items/434) — contract testing framework.
- [Epic 428](https://gitlab.com/groups/gitlab-org/quality/-/work_items/428) — registration in the public API reference.
- [Lab Bench `inbound.proto`](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/config/gitlab/bench/v1/inbound.proto) — the `HTTPEndpoint` and `GRPCEndpoint` messages this ADR compares.
- [Lab Bench issue 46](https://gitlab.com/gitlab-org/lab-bench/bench/-/issues/46) — route enumeration burden and the OpenAPI escape hatch.
- [Lab Bench MR 140](https://gitlab.com/gitlab-org/lab-bench/bench/-/merge_requests/140) — `bench build` scaffolds missing files and never writes inside authored ones.
- [Lab Bench issue 113](https://gitlab.com/gitlab-org/lab-bench/bench/-/work_items/113) — OpenAPI drift warnings.
- [Lab Bench decision LB-D5](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D5-assembly-runtime.md) — supported runtimes.
- [Lab Bench decisions LB-D20](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D20-scaffold-layout.md) and [LB-D21](https://gitlab.com/gitlab-org/lab-bench/bench/-/blob/main/docs/decisions/LB-D21-template-split.md) — assemblies as the deployable unit.
- [Artifact Registry API style guide](https://gitlab.com/gitlab-org/ops/artifact-registry/-/blob/main/docs/dev/api-style.md) — the spec-first path this ADR draws on.
- [Artifact Registry `api/openapi/`](https://gitlab.com/gitlab-org/ops/artifact-registry/-/tree/main/api/openapi) — the hand-authored specification directory.
- [Monolith OpenAPI document](https://gitlab.com/gitlab-org/gitlab/-/blob/master/doc/api/openapi/openapi_v3.yaml) — the monolith's generated specification.
- [`gitlab-grape-openapi` gem](https://gitlab.com/gitlab-org/ruby/gems/gitlab-grape-openapi) — the generator that produces it.
- [LabKit Configuration design doc](/handbook/engineering/architecture/design-documents/labkit_configuration/) — the protobuf-first configuration precedent.
- [Publishing a modular feature's OpenAPI specification](/handbook/engineering/architecture/design-documents/theseus_platform_vision/openapi_publishing/) — the steps to register a specification in the public API reference.

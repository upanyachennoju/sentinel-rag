---
title: "Artifact Registry ADR 023: Code Structure and Enforcement"
owning-stage: "~devops::package"
description: "Go cmd/ + internal/ layout with package-per-feature organization and compiler-enforced boundaries for the Artifact Registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Proposed.**

## Context

The Artifact Registry will support 15+ package formats (OCI, Maven, npm, PyPI, NuGet, and others)
developed by 20+ engineers. AI agents will write the format implementations, with engineers
writing specs, steering architecture, and reviewing output. The codebase needs a structure that
scales with format count, onboards new contributors quickly, and lets engineers find the relevant
code during incidents without tooling. It must enforce architectural boundaries mechanically
rather than through code review alone.

[ADR-006](006_technology_stack.md) sets Go as the implementation language. The format
extensibility mechanism (Module Pattern with Service Provider Interface and Capability Interfaces)
is out of scope. This ADR decides the project layout and the tooling that enforces it.

## Decision

We use a `cmd/` + `internal/` project layout with package-per-feature organization. These
conventions are widely adopted in production Go projects, the container registry included, and are
rooted in Go's own toolchain: `internal/` has
[compiler-enforced visibility](https://go.dev/doc/go1.4#internalpackages) and `cmd/` is the
conventional entry-point directory.

- A single entry point lives under `cmd/`. It is the composition root: it wires format packages,
  shared infrastructure, and the router.
- All application code lives under `internal/`.
- Each package format lives in its own package under `internal/format/<name>/`.
- Cross-cutting infrastructure (storage, auth, namespace resolution, data access, background jobs,
  and similar) lives in shared packages directly under `internal/`.

### Boundaries

Four rules hold the structure in place. Each is checked by a machine, not by review:

1. **No code outside the module imports its `internal/` packages**, and packages cannot import each
   other in a cycle. The Go compiler enforces both.
1. **A format package never imports another format package.** Behavior that spans formats is wired
   at the composition root. depguard's `format-isolation` rule enforces this in CI.
1. **A format package never uses the SQL driver directly.** SQL lives in `internal/datastore/`, and a
   format reaches it through the datastore's interfaces. depguard's `no-direct-db` rule enforces
   this in CI.
1. **Shared infrastructure never imports a format package.** A shared package defines the interface
   it needs, each format implements it, and the composition root injects the implementations. The
   dependency flows `cmd` → format → infrastructure and never back, so shared code stays
   format-agnostic and does not grow its imports with format count. depguard's
   `no-reverse-dependency` rule enforces this in CI. The one exception is `internal/authz`, which
   imports each format's route-grammar leaf (`internal/format/<name>/<name>route`) under its own
   depguard rule; each leaf imports nothing from `internal/format`.

The depguard rules match paths generically (every file under `internal/format/`), so adding a format
adds only two depguard entries for its route-grammar leaf: one that lets `internal/authz` import it, and
one that keeps it a leaf. Background processing for one format follows the same rules: its logic
lives in the format package, and shared scheduling infrastructure is built only once real formats
show which patterns they need.

### Locked paths

This ADR locks the enforcement rules and the paths they reference: `cmd/`, `internal/`,
`internal/format/<name>/`, `internal/datastore/`, and the shared packages the reverse-dependency
rule names. Renaming a locked path requires a paired update to the depguard configuration.

Everything else is a starting point: the files inside a format package and how they are named, the
organization of files within shared packages, and the names of other shared packages. A format
package is flat by default. Because the isolation rule matches by path prefix, a format that
imports its own sub-package needs an allow entry in that rule, and the entry opens the sub-package to
every format.

**The layout is a starting point, not a contract.** When it creates friction (for example, tests
pushing on package boundaries, or a format whose shape resists the default file split), the
expected response is to propose a layout change, not to work around it. AI agents in particular
should surface better organizations rather than force code into packages that are not its natural
home. Layout changes land in their own MRs, not bundled with feature or bug-fix work, so the
trade-off is reviewed on its merits. Revising the layout inside these paths does not require
revising this ADR.

### Comparative analysis

We built a demo of each pattern with five formats (see References). Three results decided the
choice:

- **Per-format cost follows format complexity.** Go Native pays 2-6 files per format; the
  alternatives impose 10-13 files on every format, simple ones included. Creating fewer files in
  one flat package is also cheaper for an AI agent adding a format: the DDD demo recorded
  the most agent backtracks, correlating with its file count and directory-spanning creation.
- **Enforcement barely grows with formats.** A new format adds only its route-grammar leaf's two
  depguard entries. A missing allow entry fails lint, but a missing leaf rule does not, so review
  has to catch that one. Both alternatives need a human to update the go-arch-lint configuration
  for each format, and a format added without that update is silently unchecked.
- **The contract surface held.** In all three demos, adding a format never changed a shared
  interface, so the choice of architecture does not trade away a stable contract.

Handler size varied with format complexity, not architecture. Go Native co-locates a format's
handler logic, so its handler files are the largest (797 lines for OCI and 916 for npm in the demo,
projecting to 1,200 to over 1,800 lines in production).

## Alternatives

### Clean Architecture (layer-first)

Clean Architecture organizes code into concentric layers (domain, usecase, adapter), and
go-arch-lint enforces the import direction between them. Each demo format needed 10-13 files, and
the composition root grows by ~30 lines per format.

The demo exposed an enforcement gap: in every format, management API endpoints bypassed the usecase
layer by reaching through service structs directly. go-arch-lint checks import graphs, not call
graphs, and no Go linter in production use catches a call to the wrong method on a correctly
imported package. At scale the usecase layer degrades into a mix of real logic and pass-through
stubs. Cross-cutting changes also touch two files per format (usecase and adapter) instead of one.

**Why rejected:** the usecase layer adds overhead without the isolation it promises, and current Go
tooling cannot close the gap.

### DDD + Hexagonal Architecture (bounded-context-first)

DDD + Hexagonal organizes code into one bounded context per format, each with domain entities,
application services, ports, and adapters, and go-arch-lint enforces boundaries between contexts and
layers. Every demo format needed exactly 13 files regardless of complexity.

The demo exposed forced duplication: every format adapter reimplemented the same credential
extraction, because the architecture prevents format adapters from importing shared adapters, and
no fix exists within it. DDD tactical patterns (aggregates, value objects, repositories) also map
poorly to Go's type system, so aggregate invariants depend on discipline, and the learning curve is
the steepest of the three.

**Why rejected:** the fixed 13-file structure taxes simple formats as much as complex ones, and it
forces duplication the architecture cannot resolve.

## Consequences

### Positive

- **Compiler-enforced isolation:** `internal/` visibility needs no configuration and has no false
  negatives.
- **Proportional per-format cost:** simple formats pay less than complex ones.
- **Minimal enforcement configuration:** a new format adds only its route-grammar leaf's two
  depguard entries.
- **Low cross-cutting amplification:** a cross-cutting change touches one file per format.

### Negative

- **No prescribed internal structure within format packages.** Format packages can drift apart in
  how they organize their files. This is a consistency problem, not a correctness one: the compiler
  and depguard still block every cross-boundary import. A reference implementation, a contributing
  guide, and conformance tests (each format implements the required interfaces, registers its
  routes, and passes behavioral contracts) carry consistency instead.
- **Large handler files need planned splitting.** At production scale a complex format's handler
  outgrows one file (the container registry's production manifests handler is 1,848 lines), and
  moderate formats may follow. The split is mechanical, such as separating client API handlers from
  management API handlers, and stays within the package. Plan for it rather than discover it under
  pressure.
- **Test overhead is unmeasured.** The demos had no tests, yet tests are the majority of production
  code (the container registry's handler test-to-code ratio is 2.3x) and regularly reshape package
  boundaries, interface placement, and file splits. The per-format layout may change once formats
  carry full test suites.
- **depguard cannot catch duplication.** Code duplicated within or across format packages still
  needs review, as it would under any of the three candidates.

## References

- [ADR-006: Technology Stack](006_technology_stack.md)
- [Go 1.4 `internal/` packages](https://go.dev/doc/go1.4#internalpackages)
- [depguard](https://github.com/OpenPeeDeeP/depguard)
- [go-arch-lint](https://github.com/fe3dback/go-arch-lint) (referenced in alternatives)
- Demo: [ar-guardrails-clean-arch](https://gitlab.com/gitlab-org/ci-cd/package-stage/ar-guardrails-clean-arch)
- Demo: [ar-guardrails-ddd-hex](https://gitlab.com/gitlab-org/ci-cd/package-stage/ar-guardrails-ddd-hex)
- Demo: [ar-guardrails-go-native](https://gitlab.com/gitlab-org/ci-cd/package-stage/ar-guardrails-go-native)
- Production reference: [container-registry](https://gitlab.com/gitlab-org/container-registry) (file size calibration)

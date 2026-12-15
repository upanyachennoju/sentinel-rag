---
title: "MFE Platform ADR 001: Tooling repository strategy"
creation-date: "2026-10-07"
authors: ["@ntepluhina"]
toc_hide: true
---

## Context

The UI Platform team owns shared tooling packages (TypeScript config,
ESLint config, Vitest setup, build helpers, publish scripts) and
standalone utility libraries (`@gitlab/frontend-utils`, `@gitlab/frontend-tests`).
These packages are consumed by the monolith, by LabBench modules that
carry their own MFE, and by MFEs that have no module of their own.

We need to decide where these packages live on the spectrum between:

- **(A) Polyrepo:** each package is its own repository, small and
  self-contained.
- **(B) Monorepo:** a single repository with multiple packages managed
  via workspaces.

This decision is about **tooling packages only**. Where MFE application
code lives is a [separate question](001_tooling_repository_strategy.md#mfe-application-code-open).

### Monorepo pros

- **Atomic cross-package changes.** A change that touches multiple
  packages is one MR, not a chain of releases and Renovate bumps.
- **Shared CI improvements.** Pipeline configuration, caching, and
  tooling upgrades happen once and apply to every package.
- **Shorter feedback loop.** Changing a shared package immediately
  surfaces breakage in downstream packages within the same repo.
- **Less infrastructure.** No Renovate chains between packages, no
  project templates, no per-repo CI duplication.
- **Discoverability.** Contributors find all tooling in one place
  instead of searching across repositories.

### Monorepo cons

- **CI complexity.** Pipelines need change-detection to avoid running
  every package's tests on every MR. Tools like Turborepo and Nx help
  but add their own maintenance cost.
- **Maintainer / CODEOWNERS mismatch.** GitLab project maintainers have
  access to the entire project. CODEOWNERS provides granular approval
  but not granular merge permissions.
- **CODEOWNERS upkeep.** Keeping the CODEOWNERS file correct in a
  multi-package repo is painful and error-prone.
- **Larger agent context.** AI agents need to load more context to
  understand the repo, though this can be mitigated with
  per-package AGENTS.md files.

### Polyrepo pros

- **Clear boundaries.** Each repo has exactly one owner, one pipeline,
  one set of maintainers.
- **Small surface for agents.** The smaller the repo, the cheaper it is
  to get an agent up to speed and the more likely it is to propose
  patterns that match.
- **Fast, focused pipelines.** No change-detection logic needed; every
  push runs the full pipeline and it finishes quickly.
- **No permission sprawl.** Maintainer access is scoped to exactly the
  code that person owns.

### Polyrepo cons

- **Renovate chains.** A change in package A that affects package B
  becomes: release A, Renovate bumps B, release B. Auto-merge reduces
  the cost but the chain remains.
- **CI duplication.** Each repo needs its own pipeline configuration,
  linting setup, and publish workflow.
- **Cross-package testing.** Verifying that a change in one package
  does not break consumers requires multi-project pipelines or manual
  testing.

## Decision

**Tightly coupled tooling packages** (TypeScript config, ESLint config,
Vitest setup, build and publish helpers) go in a **single monorepo**
with pnpm workspaces. These packages have strong interdependencies:
changes frequently span multiple packages, and the cost of Renovate
chains outweighs the CI complexity of a monorepo.

[ADR 004](004_packages_group_and_shared_setup.md#context) amends this: the
tooling configs always change together, so they ship as a single
package, `@gitlab/frontend-config`, with one subpath export per config
instead of a pnpm workspace.

**Standalone utility packages** (`@gitlab/frontend-utils`,
`@gitlab/frontend-tests` etc.) remain in **separate repositories**.
These packages have
minimal dependencies on each other, change independently, and gain
little from co-location. The polyrepo cons (Renovate chains,
cross-package testing) are near zero for these packages.

The dividing line: if a package regularly changes together with other
packages, it belongs in the monorepo. If it changes independently and
has a stable public API consumed by many, it stays standalone.

## Consequences

- The UI Platform team creates a single tooling monorepo under
  `gitlab-org/frontend/` with CODEOWNERS covering each package.
  Superseded by [ADR 004](004_packages_group_and_shared_setup.md#where-do-packages-live):
  `@gitlab/frontend-config` and the standalone packages live in
  `gitlab-org/frontend/toolkit`.
- Standalone packages keep their own repositories under the same group.
- Both the monorepo and standalone repos follow the same versioning and
  publishing conventions (changesets, npm publish, Renovate for
  consumers). [ADR 004](004_packages_group_and_shared_setup.md#how-do-we-publish-packages)
  defines the publishing gate, the release flow and the maintainer model.

---

## MFE application code (open)

Where MFE application code lives is a **separate decision** that has
not been made. The constraints differ from tooling:

- LabBench modules **must** carry their own MFE in the module's
  repository. This is polyrepo by construction and the UI Platform
  team must support it regardless.
- MFEs with no module of their own (Duo Chat, Compliance Center) could
  live in a shared monorepo or in separate repositories.

### Monorepo for MFE apps: pros

- Shared infrastructure (federation config, dev proxy, Storybook) is
  maintained once.
- Cross-MFE changes (shared layout, navigation integration) are atomic.
- The existing
  [`gitlab-mfe`](https://gitlab.com/gitlab-org/frontend/gitlab-mfe)
  repo demonstrates this approach with working CI, Turborepo, and
  Module Federation.

### Monorepo for MFE apps: cons

- The team must support polyrepo anyway (LabBench modules). Maintaining
  both a monorepo and polyrepo developer experience doubles the
  infrastructure work.
- MFE-specific concerns (bundle size, Vue version drift, security
  backports) apply to shipped code, unlike dev-time tooling.
- An MFE that ships with a module changes together with that module's
  backend. Putting it in a separate monorepo adds a cross-repo
  coordination step.

### Polyrepo for MFE apps: pros

- Each MFE is owned and released by the team that owns the surface.
- Aligns with LabBench's module-per-repo model, so the same tooling
  works everywhere.
- Pipelines are scoped to one MFE; no cross-MFE blast radius.

### Polyrepo for MFE apps: cons

- More infrastructure per MFE (CI, federation config, dev proxy).
- Cross-MFE changes require coordinated releases.
- Discoverability: no single place to see all MFEs.

This decision will be revisited once we have more experience with the
first MFE deliveries and a clearer picture of how many surfaces will
not have a LabBench module.

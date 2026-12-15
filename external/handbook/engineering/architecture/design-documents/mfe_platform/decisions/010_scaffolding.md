---
title: "MFE Platform ADR 010: Scaffolding responsibilities"
description: "One tool, @gitlab/mfe-scripts, scaffolds and validates a micro-frontend in any repository and lays out the source a module serves; repository generators and LabBench delegate to it instead of carrying templates of their own."
creation-date: "2026-11-12"
authors: ["@xanf"]
toc_hide: true
---

## Context

Three tools can plausibly create the frontend of a micro-frontend today: a repository
generator that sets up a new GitLab project with CI and conventions, LabBench's CLI when a
module declares a UI, and the platform's own tooling. ADR 004 covers the lifecycle of
reusable packages, not the files an application needs to be a valid micro-frontend. The
review of ADR 004 left open whether scaffolding should be a template engine (copier) in
each tool or a delegation to one shared command.

Each tool carrying its own template means three copies of the same `rspack` configuration,
`package.json` metadata, CI include and contract pins, drifting apart with every contract
minor (ADR 006). A producer would then get a different skeleton depending on which door
they came through, and the validator would have to accept all of them.

The same question applies after the build. ADR 003 says that a module serves its own
micro-frontend under the source protocol, and ADR 007 says that this is the normal case,
with the marketplace reserved for micro-frontends that have no module. Laying out a source
(the index with every version and the default, a sidecar manifest per version, the files
under `/-/mfe/<app>/<version>/`) is the same work for every module, and a module that is
not a LabBench assembly must not have to write it by hand.

### Constraints

- A scaffolded application must be valid against the current contract on the day it is
  generated: manifest metadata, declared clients, CI validation, release job.
- The repository layouts differ: a LabBench module keeps its UI under `ui/<name>` next
  to Go sources; a package workspace keeps applications under `mfes/<name>`; a plain
  repository keeps one application at its root.
- Tools that embed the scaffold run offline in CI and must fail clearly rather than
  silently generate something else.
- Templates must pin the platform packages at versions that exist; a scaffold that pins
  an unpublished version is broken on arrival.
- Any module must be able to serve its own micro-frontend with the platform's tooling,
  whether it is a LabBench assembly or a service built with something else; the platform
  has no second-class producers.

## Decisions

### 1. `@gitlab/mfe-scripts create --into` owns the frontend setup everywhere

The command writes, into an existing directory, everything an application needs to
build, validate and release as a micro-frontend: the `gitlabMfe` package metadata (name,
placement, clients), the `rspack` configuration built on `@gitlab/mfe-shell`'s plugin, the
test setup, a contract test, the `dev` script that runs the shell's dev server, the
`mfe:validate` script, and the CI snippet that includes the platform's CI template. It
detects the layout (`bench`, `workspace`, `plain`) from the repository, never overwrites a
file that exists, and merges into an existing `package.json` rather than replacing it.

It refuses to pin an unpublished version of the platform packages, so a scaffold always
points at versions a producer can install.

### 2. Repository generators call it; they do not copy it

A generator that creates a new GitLab project (CI, ownership, conventions) may offer a
micro-frontend as an option. It does so by calling `mfe-scripts create --into` after the
repository exists, not by carrying frontend templates of its own. The generator owns the
repository; the platform owns the application skeleton.

### 3. LabBench owns the module side and delegates the frontend

LabBench keeps what is specific to a module carrying a UI: the `ui` field of an assembly,
embedding the laid-out source into the module binary and serving it under the source
protocol of ADR 003, and the development task that runs the application's dev server.
When a declared UI has no directory yet, LabBench runs a **pinned**
`npx @gitlab/mfe-scripts@<version> create --into <dir>` with the module's name and layout.
At build time it runs `mfe-scripts source` (decision 4) on the built output and embeds
what it produced; the build fails when the output is not a valid micro-frontend.

LabBench carries no skeleton of its own: when the scaffolder cannot be fetched (offline
CI, a wrong pin), the build fails with a message that says so, instead of generating an
application that the platform would later refuse.

### 4. `mfe-scripts source` lays out the source a module serves

The command takes one or more built applications (each a directory with its sidecar
manifest) and writes the source layout of ADR 003: `/-/mfe/index.json` listing every
application with every version it carries and the default, each version's sidecar manifest
and files under `/-/mfe/<app>/<version>/`. It validates every application first and
refuses to lay out an invalid one. The module embeds or mounts the directory and serves it
from its own origin; how it does so is the module's business, and the same directory
served by a static file server is a source too. The marketplace's site is the same layout,
produced from locked versions instead of a module's build (ADR 007 decision 4).

A LabBench assembly, a service built with another stack and a static directory therefore
go through one code path, and a change to the protocol is one command's change.

### 5. One validator, one CI template

`mfe-scripts validate` is the single definition of "a valid micro-frontend": a built
directory, a served source, or a site. The platform's CI template runs it on every
merge request of a producer, lays out the source for a module that serves its own, and
packages the release asset on a tag for a marketplace producer (ADR 007). Every scaffold,
whichever tool produced it, wires the same template at a pinned ref.

## Alternatives considered

- **A copier template per tool.** Rejected: three copies of the frontend setup to keep in
  step with every contract change, and a different skeleton per entry point.
- **Amending ADR 004 to cover application scaffolding.** Rejected: ADR 004 is about the
  lifecycle of reusable packages in the toolkit; the question here is which tool owns an
  application's files, which deserves its own record.
- **A fallback skeleton in LabBench for offline use.** Rejected: a fallback is a second
  template that drifts; a clear failure is better than a silently different application.
- **Scaffolding inside the monolith.** Rejected: applications live outside the monolith
  by design (ADR 003), and the monolith has no view of producer repositories.

## Consequences

- A producer gets the same application skeleton whether they start from a new
  repository, a package workspace or a LabBench module, and it validates on day one.
- A contract minor changes one package's templates and validator; every tool that
  delegates picks it up by bumping one pin.
- LabBench's CLI shrinks to module concerns and a shell-out; its tests assert the exact
  arguments it passes, not the content of frontend files.
- A module that is not a LabBench assembly serves its own micro-frontend with the same
  command LabBench uses, and the marketplace stays what ADR 007 says it is: the source for
  micro-frontends without a module.
- Tools that scaffold must be able to reach the npm registry, or the build fails with an
  explicit message; air-gapped scaffolding is a separate decision if it is ever needed.

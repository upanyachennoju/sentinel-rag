---
title: 'Software Factory ADR 002: The product owns the factory configuration and its definition'
toc_hide: true
---

## Status

Accepted. Whether the factory definition stays in the monolith in the end state
is open.

## Context

A factory runs on flow triggers and flows. Today a working factory depends on
more than the configuration file:

- Some triggers that a factory needs can only be created by hand, or by setup
  tooling outside the product.
- More than one tool reads the configuration file, and they disagree about
  which keys it holds and what they mean.
- More than one tool writes the triggers of a factory, and each replaces the
  other's changes.
- Some decisions about how the factory behaves are recorded outside this
  document, and were not reviewed by the teams building the factory.

The validation and Sync in the product cannot check what they do not own. A
project can have a valid configuration file and a factory that does not work,
with nothing to tell the user why. Here, "does not work" means the
configuration and the platform do not line up: a trigger is missing, a flow is
not enabled, or a setting is not read. Whether the factory produces good work is
a separate question, and not what this ADR is about.

The configuration has two layers: what each project chooses, and the factory
definition that says how the factory works. See
[ADR 007](007_two_layers.md). The factory definition changes quickly while the
factory is being shaped, and the people shaping it need to be able to change it
quickly.

## Decision

The product owns the factory:

- Only the product defines the schema of the configuration file, validates it,
  and creates the triggers and flows a factory needs from it.
- Setting up a factory is one action. A project needs no manual triggers and no
  external setup tooling.
- Every behaviour a factory depends on is expressible in the configuration or
  the factory definition, and decided through this document and its ADRs.

In Iteration 1, the factory definition lives in the monolith, next to Sync and
the triggers that use it. The flows it refers to live in the AI Gateway, as
foundational flows do today. Keeping the definition in the monolith rather than
the AI Gateway means:

- Sync builds and runs the triggers in the monolith, so the definition sits next
  to the code that reads it.
- Sync does not depend on a call to the AI Gateway, and does not fail when the
  AI Gateway cannot be reached.
- The definition always matches the version of the code that reads it. A
  self-managed instance can run a different version of the AI Gateway, which
  could otherwise hold rules that its version of the monolith does not support.

Whether the end state keeps the definition in the monolith, or moves it to a
separate factory service with its own APIs, is open.

The format of the definition is in [ADR 009](009_factory_definition_format.md).

### Developing the definition outside the product until the end of M2

Today, the factory runs on a definition and setup tooling that live outside the
product. Until the end of M2, the definition can still be developed there, so
that it can change quickly. That is a way of working, not the end goal:

- What runs for users of the product is the product's own copy of the
  definition. A change made outside the product reaches those users when it is
  brought into the product.
- The product does not read the factory definition from outside the product.
- This covers the factory definition only: triggers, flows, and checks. The
  shape of the project configuration file is not part of it, but settings that
  only a flow reads can be added freely to a Stage's `metadata`. New proper keys
  in the file are proposed through an ADR. See
  [ADR 003](003_iteration_1_schema.md). Changing the values in a factory's
  file, such as its Statuses or settings, is an ordinary change to that file.
- Each project's triggers have one writer. Sync manages the triggers of a
  project that has enabled a factory from the AI Catalog, and enabling takes
  over the project's existing factory triggers. The setup tooling outside the
  product manages only projects that have not enabled a factory, and stops
  managing a project once it does.
- The factory definition moves into the product by the end of M2, and before
  M3.

### The Triage and Relay flows

The factory uses two flows that are not foundational flows yet: Triage and
Relay. Until they are:

- They are AI Catalog flows owned by the GitLab project (`gitlab-org/gitlab`),
  with restricted visibility, so only projects in the `gitlab-org` group can
  enable them. Maintainers of the GitLab project can update them, and every
  change is a new catalog version.
- For now, they run code from the dev-bureau project when they run.
- That code moves into the AI Catalog as Skills. Flows cannot use Skills from
  the AI Catalog yet, so that needs building, and it is a priority.
- They become foundational flows by the end of M2, and before M3.

## Consequences

- Sync is the only writer of factory triggers for a project that has enabled a
  factory.
- Every trigger a working factory needs is created by Sync. See
  [ADR 005](005_what_sync_creates.md).
- Behaviour that only exists in external tooling today must either be added to
  the product through an ADR, or stop being part of the factory.
- External setup tooling for the factory is retired when the factory definition
  moves into the product.
- While the definition is developed outside the product, there are two copies
  of it, and keeping them the same is the job of whoever changes the external
  one.
- Until Triage and Relay are foundational flows, setting up a factory also
  needs those two flows enabled, which a group can do once for all its
  projects. They are only available on GitLab.com, which is why they must be
  foundational before M3.
- Triggers that were created outside Sync and that overlap a managed trigger
  need handling. Today Sync adopts an unmanaged trigger only when its
  description matches a Stage. With one writer for each project, this only
  matters when a project that the setup tooling managed enables a factory.

## Alternatives

**External setup tooling that calls the product's API.** Faster to change, and
useful for experiments. The product cannot validate it, the configuration
splits between the file and the tooling, and decisions made in the tooling are
not reviewed with the product.

**A separate factory service,** with its own APIs, which owns validation and
calls the product as a service account. A clear boundary, and the APIs could
serve other clients, such as a CLI or chat integrations. It is a new service to
build and run, and Sync and the triggers it writes stay in the monolith. Open
for the end state.

**The product reads the factory definition from an external project until the
definition moves.** No second copy to keep the same. The product then depends
on a project outside the product, which it cannot review or release, and
setting up a factory needs access to that project.

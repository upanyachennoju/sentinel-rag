---
title: 'Software Factory ADR 008: How changes to the factory definition reach projects'
toc_hide: true
---

## Status

Accepted.

## Context

The factory definition changes while a project's configuration stays the same.
For example, a new trigger is added, or a filter rule is added to an existing
trigger. See [ADR 007](007_two_layers.md).

Today Sync saves the full rule in each project's trigger, and rebuilds it only
when the project's file changes. A project that is already set up keeps its old
triggers until something rebuilds them. Rebuilding every factory project after
each change to the definition could also put a lot of load on GitLab.com.

## Decision

Projects update when they choose.

- The factory definition has a version. See
  [ADR 009](009_factory_definition_format.md).
- When Sync builds a project's triggers, it records the definition version it
  used.
- When that version is behind the current definition, or a newer version of the
  factory is published, Maintainers see an **Update** action, the same one that
  AI Catalog items already have. Update runs Sync with the current definition.
- Any Sync, for example after a change to the project's file, also applies the
  current definition.
- A project cannot move back to an earlier version of the definition. The
  definition is part of the product, and a bad change to it is fixed with a new
  version. A project can move back to an earlier version of the factory it uses.
  See [ADR 001](001_repository_file_as_source_of_truth.md).

### Breaking changes

Changes to the factory definition are backwards compatible by default, so
triggers built from an older version keep working until the project updates.

A breaking change has one mechanism. The definition raises its minimum version,
and triggers built from a version below it are turned off until the project
updates. The project sees that it must update to turn the factory back on.

This is deliberately costly: a breaking change turns the factory off for every
project that has not updated. Breaking changes are expected while the factory
is being built, and should become rare.

As a last resort, the `dap_software_factory` feature flag turns the factory off
everywhere.

### In Iteration 1

The recorded version and the minimum version are part of Iteration 1. Without
them, projects can run on different versions of the definition at once, with
no record of which version each one uses. The **Update** action can be run
from outside the Factory Editor for now, if adding it to the editor does not fit
in the 19.7 milestone.

## Consequences

- No rebuild of every project, so no extra load on GitLab.com. Each update
  touches one project.
- Triggers that are already saved keep working until the project updates,
  because each one holds its own copy of the rules.
- It works the same way on a self-managed instance after an upgrade.
- Projects can fall behind, and a fix that is not breaking does not reach a
  project until it updates.

## Alternatives

**Rebuild every project's triggers when the definition changes.** Simple, and
uses what exists. Every change reaches every project. The load grows with the
number of factory projects, a bad change reaches every project at once, and
project owners do not decide when to take a change.

**Add the rules when an event happens.** Each trigger saves only the project's
values, and the product adds the rest of the rule from the factory definition
when an event happens, in the same way as the trigger preconditions of
foundational flows. A change reaches every project with no rebuild. Trigger
evaluation changes, and the saved triggers no longer show the full rule. This
can be added later if turning triggers off for breaking changes is too
disruptive.

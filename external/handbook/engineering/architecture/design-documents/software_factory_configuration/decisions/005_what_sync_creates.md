---
title: 'Software Factory ADR 005: Sync creates every trigger a factory needs'
toc_hide: true
---

## Status

Accepted.

## Context

Today Sync creates one trigger for each active Stage:

- A Status trigger for each Stage that starts automatically, except Review.
- For Review, a trigger that starts the fix loop when the reviewer requests
  changes on a merge request that a flow created.

A working factory needs more than that. These triggers must be created by hand
today:

- Resolving merge conflicts on a merge request that a flow created.
- Starting a fix run when the pipeline of an approved merge request fails.
- Starting the next Task of a plan when a merge unblocks it. See
  [ADR 004](004_iteration_1_stage_flow.md).

Because they are outside the configuration, a project set up only from the file
does not fix failed pipelines, does not resolve merge conflicts, and does not
start the next Task, and nothing tells the user. A pipeline trigger added by
hand to the managed Review trigger is also removed by the next Sync.

## Decision

Sync creates every trigger that a factory needs, so a factory runs end to end
from the project's file alone, with no manual triggers. It builds them from the
factory definition and the project configuration together. See
[ADR 007](007_two_layers.md).

In Iteration 1, the factory definition holds the seven triggers that the
factory runs today:

| Trigger | Stage | Starts on | Flow | When the flow finishes |
|---|---|---|---|---|
| Triage | Triage | An Issue gets the Triage Status | Triage | The flow sets the next Status itself |
| Approved plan | Triage | A factory Issue gets the project's `status.plan_approved`. Created only when the project sets it. | Triage | The flow sets the next Status itself |
| Plan | Plan | An Issue gets the Plan Status | Generate Workplan | The work item returns to the Triage Status |
| Build | Build | A factory work item gets the Build Status | Developer | The work item gets the next enabled Stage's Status, and its merge requests are marked ready if the project says so |
| Review loop | Review | A reviewer requests changes, or the pipeline fails after the reviewer approved | Developer | - |
| Merge conflict | Review | A merge request gets a merge conflict | Developer | - |
| Next Task | None. Created only when Build is enabled. | A merge request merges and closes a work item that blocks another | Relay | - |

The Review loop, Merge conflict, and Next Task triggers only start on non-draft
merge requests that a flow created.

Sync creates a Stage's triggers only when the Stage is enabled and not manual. A
manual Stage has no triggers, because people do it. A trigger that belongs to no
Stage names the Stage it needs, and Sync creates it only when that Stage is
enabled.

### Managed triggers

Managed triggers are ordinary flow triggers. People can see them, and anyone who
can manage flow triggers in the project can change or delete them. Each one is
marked in the database as owned by the factory. Sync replaces any change to a
managed trigger, and re-creates a deleted one, the next time it runs for the
project, for example when the project updates. See
[ADR 008](008_definition_changes_reach_projects.md).

Locking managed triggers, so that only the factory can change them, is a small
change. It is not in Iteration 1, because the factory is still set up from
outside the product for projects that have not enabled a factory. See
[ADR 002](002_product_owns_the_factory.md).

Fixing failed pipelines sits with Review for Iteration 1, because that is where
it runs today. Whether it belongs to Verify instead is an open question.

### The factory marker and entry work item types

Status triggers after Plan only start for work items that are marked as part of
the factory. Triage and Plan start on the entry work item types, because Plan is
what marks a work item.

- **The marker** is the AI planning flag on the work item. Triggers decide what
  to run based on the flag.
- **The marker label** is a label that Triage adds to each work item the factory
  handles, so people can see factory work. The project chooses its name, or turns
  it off, with `marker_label` in Triage's `metadata`. Nothing decides what to
  run based on it.
- **The entry work item type** is Issue, fixed in the factory definition for
  Iteration 1. Letting projects choose their entry types is a candidate for a
  later iteration.

A marker that is applied from Triage onwards, rather than from Plan, is a
candidate for a later iteration. It fits with tracking a work item's factory
state separately from its Status. See
[ADR 006](006_iteration_1_tracks_the_stage_with_status.md).

## Consequences

- A Stage can have more than one managed trigger. Today a project can have only
  one managed trigger for each Stage, so that constraint must change.
- Enabling a factory turns on any foundational flow it uses that is missing in
  the project. Custom flows must already be enabled, because the product does
  not turn them on in Iteration 1. That includes the Triage and Relay flows,
  which are not foundational flows yet. See
  [ADR 002](002_product_owns_the_factory.md).
- A change to these triggers is a change to the factory definition, not to each
  project's file. See [ADR 008](008_definition_changes_reach_projects.md).
- Triggers that were created outside Sync and overlap a managed trigger need
  handling when a project that the setup tooling managed enables a factory. See
  [ADR 002](002_product_owns_the_factory.md).
- Until managed triggers are locked, a change made to one by hand lasts until
  the next Sync.

## Alternatives

**Keep these triggers manual and document them.** No change to Sync. Setup is
no longer one action, and a factory can look correctly configured while missing
triggers.

**Warn about missing triggers instead of creating them.** Tells the user what
is missing, but still needs manual setup.

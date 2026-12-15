---
title: 'Software Factory ADR 004: The Stage flow and which work item each Stage acts on'
toc_hide: true
---

## Status

Accepted for Iteration 1. Open for the end state.

Iteration 1 runs what the factory runs today, and that may change. The
questions below stay open for the end state.

## Context

The configuration maps each Stage to a Status, but it does not say which work
item that Status is set on, or how work moves from one work item to the next.

Planning can split a work item into several child Tasks, linked so that some
are blocked by others. Each Task gets its own merge request, and moves through
Build, Verify, and Review on its own. A plan can also produce a single Task, or
none.

```mermaid
flowchart LR
  triage --> plan --> iterate
  iterate --> task-1 --> build-1 --> verify-1 --> review-1 --> ship-1 --> iterate
  iterate --> task-N --> build-N --> verify-N --> review-N --> ship-N --> iterate
  iterate --> completed
```

Three questions follow from this.

## Question 1: What happens after Plan

**Option A: Plan gets the work ready for Build.** Plan finishes by moving the
work on to the next enabled Stage, as every other Stage does, and Plan itself
decides which child Tasks are ready to start. Triage only decides whether the
work is worth building. This is the simplest rule, and matches how Sync works
today.

**Option B: Plan's gate runs in the Triage flow.** When Plan finishes, the
work item returns to the Triage Status, and the Triage flow runs again as Plan's
gate: it checks the plan, and moves each child Task that nothing blocks to Build.
The gate runs in the Triage flow because that is where the code that sets
Statuses lives today. It is the end of Plan, not a second Triage, but from the
outside the work item goes back to Triage. Plan's exit is then not "the next
Stage". The factory definition holds that rule, so the project's file does not
need to express it. See [ADR 007](007_two_layers.md).

For reference, dev-bureau's
[ADD 0004: Stage gates](https://gitlab.com/gitlab-org/dev-bureau/-/blob/main/docs/add/0004-stage-gates.md)
describes this mechanism. Decisions about the Stage flow are made in this
document and its ADRs.

## Question 2: Which work item each Stage acts on

**Option A: The same work item throughout.** Simple, but does not fit plans
that produce several Tasks.

**Option B: The entry work item for Triage and Plan, and each child Task for
Build onwards.** Fits multi-Task plans. The Statuses of Build onwards are set
on Tasks, so the configuration may need to know which work item types play
which role.

**Option C: Each child Task is its own run of the factory,** attached to the
entry work item, whose Status follows its slowest child. Fits multi-Task plans,
and keeps each Task's progress separate. It needs a way to tie child runs to
their parent, and to track the parent's state from them. The
[Software Factory Execution PRD](https://gitlab.com/gitlab-com/ai-engineering/dap-sw-factory/-/merge_requests/25)
covers this as requirement R9 and open question 4.

## Question 3: How the next Task starts

When a merge request merges and the Task it closes was blocking another Task,
something must move the unblocked Task to Build.

**Option A: An iterate step in the Stage model.** The configuration declares
it, and Sync creates its trigger. It is visible and configurable, but it is not
one of the six Stages, which changes the Stage model.

**Option B: Part of an existing Stage.** For example, the end of Review or Ship
starts the next Task. The Stage model stays as it is, but the behaviour is
hidden inside a Stage.

**Option C: Not in Iteration 1.** Iteration 1 supports plans where every Task
can start at once, or a single Task. Simplest, but limits what the factory can
do.

## Iteration 1

Iteration 1 runs what the factory runs today. This may change:

- **After Plan:** Plan's gate runs in the Triage flow, and moves each child
  Task that nothing blocks to Build. This is Option B of question 1.
- **Approving a held plan:** when Triage holds a Workplan, for example because
  it is too old, a human reviews it and sets the project's
  `status.plan_approved`. Triage then runs again and moves the work on to Build.
  This is a Checkpoint between Plan and Build. From when the human sets it until
  Triage moves the work on, the work item's Status is not the Status of any
  Stage. See [ADR 006](006_iteration_1_tracks_the_stage_with_status.md).
- **Which work item:** Triage and Plan act on the entry work item, and Build
  onwards act on each child Task, or on the entry work item when it has no
  child Tasks. This is Option B of question 2.
- **The next Task:** when a merge request merges and closes a Task that was
  blocking another, a trigger outside the six Stages moves each Task that is no
  longer blocked to Build. It is part of the factory definition, not the
  project's file. This is closest to Option A of question 3.

## Consequences

Whatever is decided here must be something Sync can create without manual
triggers. See [ADR 002](002_product_owns_the_factory.md) and
[ADR 005](005_what_sync_creates.md).

In Iteration 1, flows move work between Stages themselves: Triage decides where
work goes next, and Plan's gate runs in the Triage flow. That is why a project
with Plan enabled must also enable Triage. The next iteration plans Exit checks,
so that each Stage ends at its own gate and Stages own their transitions. See
[Next iteration](../_index.md#next-iteration-exit-checks).

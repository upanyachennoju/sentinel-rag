---
title: 'Software Factory ADR 006: Iteration 1 tracks the Stage with Status'
toc_hide: true
---

## Status

Accepted for Iteration 1, as a stopgap. Open for the end state.

## Context

The factory needs to know which Stage a work item is in, so it knows what to
start next, and people need to see it.

Work items already have a Status, and flow triggers can already start a flow
when a work item gets a Status, and set a Status when the flow finishes.
Iteration 1 is built on those triggers.

The [Software Factory Configuration PRD](https://gitlab.com/gitlab-com/ai-engineering/dap-sw-factory/-/blob/main/docs/ASF%20Config%20-%20PRD.md)
takes a different direction: Status stays untouched and owned by the customer,
and the Stage is tracked through the execution state of each Stage's flow. Where
that state lives is not decided.

## Decision

In Iteration 1, each enabled Stage maps to a work item Status, and a work item's
Stage is the Stage its Status maps to. This is a stopgap, chosen because it is
what exists today, and it may change.

### End-state direction

The end-state direction is a factory state on the work item that only the
factory can change. The factory state is what marks a work item as in the
factory, and the factory moves the work item's Status to match it, as the
configuration says. It is not in Iteration 1, because it does not exist yet.

## Consequences

- Iteration 1 works with what is built today, with no new runtime state.
- Status is owned by customers and by the team that owns work item Status. The
  factory takes over some Statuses, and a project must create them.
- A work item cannot show its own workflow Status and its factory Stage
  separately.
- Statuses are defined for each top-level group, so a factory that maps its
  Stages to Statuses cannot be shared with a project in another top-level group
  that does not have them. See
  [ADR 001](001_repository_file_as_source_of_truth.md).
- A work item at a Checkpoint can have a Status that is not the Status of any
  Stage. For example, from when a human sets the project's
  `status.plan_approved` until Triage moves the work on, the work item is in no
  Stage.
- Moving the Stage out of Status later changes how Stages start, but not the
  rest of the configuration.
- Because a Stage is a Status, a work item can enter the factory at any Stage by
  getting that Stage's Status. A factory state would need its own way to do
  that.

## Alternatives

**Track the Stage in each flow's execution state.** Leaves Status untouched.
Needs a decision on where that state lives, and agreement from the teams that
own it.

**A factory state on the work item, which only the factory can change.** Clear
and separate from Status, and the end-state direction. A new field to build, and
to agree with the team that owns work items. Work that is already in progress,
such as a work item that is already being built, has no factory state, so the
factory needs a way to start a work item partway through.

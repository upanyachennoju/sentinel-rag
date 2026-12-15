---
title: 'Software Factory ADR 010: The six Stages are fixed'
toc_hide: true
---

## Status

Accepted.

## Context

Every factory moves work through the same sequence of Stages: Triage, Plan,
Build, Verify, Review, and Ship. The rest of this document depends on that
sequence: the configuration has one key for each Stage, the factory definition
groups its triggers by Stage, and a work item's Stage is tracked by its Status.

The configuration could instead let each project define its own Stages, or
rename, add, and remove them.

## Decision

The factory has six Stages, in this order: Triage, Plan, Build, Verify, Review,
and Ship.

- A project can skip a Stage.
- A project cannot add, remove, or rename a Stage.

## Consequences

- A project can skip a Stage, so it can adopt the factory partially, one Stage
  at a time. In Iteration 1, Verify and Ship have no triggers, so every project
  already skips them in practice.
- Flows, and the prompts inside them, refer to Stages by name. Fixed Stages mean
  those names always mean the same thing. Renamed or custom Stages would drift
  away from them.
- Every factory uses the same vocabulary. Dashboards, policy, such as requiring
  a Checkpoint at Review, and the Factory Editor can rely on the same six Stages
  in every project.
- The configuration does not sprawl. A new need becomes a setting on an existing
  Stage, not a new Stage.
- A team whose process does not match the six Stages maps its process onto them,
  or skips the Stages it does not use.

## Risks

- Agents are becoming more open-ended, and companies want flows that match how
  they work. A fixed set of Stages could feel rigid to them.
- Some teams might not be able to map their process onto the six Stages, even by
  skipping Stages, making Stages manual, or choosing different flows.

Choosing a flow for each Stage, skipping Stages, and manual Stages are how a
team fits the six Stages to its process. If teams regularly cannot fit their
process this way, this decision should be revisited.

## Alternatives

**Stages defined by each project.** Fits every team's process. Flows cannot
rely on Stage names, every factory has its own vocabulary, and the
configuration grows a new Stage for each new need.

**Fixed Stages that projects can rename.** Lets a team use its own words.
Flows and prompts that refer to a Stage by name no longer match what the
project calls it.

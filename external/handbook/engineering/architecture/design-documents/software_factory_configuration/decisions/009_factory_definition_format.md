---
title: 'Software Factory ADR 009: The factory definition format'
toc_hide: true
---

## Status

Accepted. This ADR decides the principles of the format. The details are
settled in the merge request that adds the definition to the product. See
[Settled by the implementing merge request](#settled-by-the-implementing-merge-request).

## Context

The factory definition says how every factory works, and is the same for every
factory. Factories differ in their configuration, not in the definition. See
[ADR 007](007_two_layers.md). Today it is written as code inside
Sync. Until the end of M2, a copy of it is also developed outside the product.
See [ADR 002](002_product_owns_the_factory.md).

The two copies need one format, so a change can be brought from one to the
other without translating it. The definition also needs a version and a minimum
version. See [ADR 008](008_definition_changes_reach_projects.md).

There is precedent for both data and code. Foundational flows define what the
flow does as versioned YAML files in the AI Gateway, and define how the monolith
runs them in Ruby. CI ships its templates as YAML files in the monolith.

## Decision

1. **The factory definition is data,** not code. It is a YAML file in the
   monolith. Logic, such as feature flags, stays in Sync.
1. **The product's format leads.** A copy developed outside the product follows
   the product's format, not the other way round.
1. **It has a version and a minimum version.** See
   [ADR 008](008_definition_changes_reach_projects.md).
1. **It refers to a factory's configuration only through a fixed list of
   placeholders** that the product defines, such as the Status of a Stage or a
   setting of a Stage. The product validates every placeholder when it loads the
   definition.
1. **Its triggers are written in the shape of the flow trigger API.**
1. **Anything the format cannot express is decided through an ADR** before it
   goes into Sync's code.

### Settled by the implementing merge request

These are proposals for the merge request that adds the definition to the
product. They are not part of this decision, and the merge request can change
them:

- One file for each version of the definition.
- Placeholders written as `$[[ ... ]]`, the same syntax as CI inputs.
- The parts of the definition: `flows`, `requires`, `entry_work_item_types`, and
  `triggers`.
- `requires` limited to what setup can check by itself, such as enabled flows
  and project settings. Feature flags are temporary, so they stay in Sync's
  code, not in the definition.
- Each trigger naming its `stage`, or, if it belongs to no Stage, the Stage it
  needs with `requires_stage`.
- `on_finish` sending work to `next`, the next enabled Stage of the factory, or
  to a specific Stage.
- How the definition refers to flows that are not foundational flows yet.

### What the implementing merge request must show

The merge request can decide the details, but it must show that the format can
do what the factory does today:

1. **It runs what the factory runs today.** For a project using `schema: 2`,
   Sync builds exactly the seven triggers in
   [ADR 005](005_what_sync_creates.md), compared field by field with the
   triggers that exist today.
1. **Every value the factory uses today is accounted for.** Every key in
   [ADR 003's changes](003_iteration_1_schema.md#changes-from-the-file-in-use-today)
   is either reachable through the placeholders, held in the definition, or in
   a Stage's `metadata` for its flow to read, as ADR 003 says.
1. **Nothing is dropped silently.** Anything in the file in use today that the
   format cannot express is listed in the merge request, with a linked ADR or the
   reason it is no longer part of the factory.
1. **Enabled, manual, and Checkpoint Stages work.** Triggers of a disabled or
   manual Stage are not created, a trigger that belongs to no Stage is only
   created when the Stage it needs is enabled, `next` resolves correctly for
   every combination that ADR 003 allows, a Checkpoint stops the work after the
   flow, and a target that points at a disabled or manual Stage is rejected.
1. **Versions work as [ADR 008](008_definition_changes_reach_projects.md) says.**
   A project built from an older version sees **Update**, and a project built
   from a version below the minimum version has its triggers turned off.
1. **The definition is validated when it loads.** An unknown placeholder, or an
   invalid definition, fails when it loads, not when a trigger fires.
1. **The copy outside the product can follow it.** The merge request includes
   the definition in use today, translated into the format, side by side, to
   show that bringing a change across is mechanical.

The merge request is merged by the end of the 19.7 milestone, on 11 December
2026. A detail that is not settled by then becomes an ADR, and is not left open.

### Illustration

This is an illustration of the proposals above, not part of the decision.

```yaml
version: 1
minimum_version: 1

flows:
  generate_workplan: { foundational: workplan/v1 }
  developer: { foundational: developer/v1 }
  triage: { foundational: triage/v1 }
  relay: { foundational: relay/v1 }

requires:
  flows_enabled: [generate_workplan, developer, triage, relay]
  project_settings: [auto_duo_code_review_enabled, duo_code_review_decisions_enabled]

entry_work_item_types: [Issue]

triggers:
  triage:
    stage: triage
    flow: triage
    event: work_item
    when:
      action: [status_changed]
      status.name: ["$[[ status.triage ]]"]
      work_item_type: ["$[[ entry_work_item_types ]]"]
    on_finish: null

  approved_plan:
    stage: triage
    only_if: "$[[ status.plan_approved ]]"
    flow: triage
    event: work_item
    when:
      action: [status_changed]
      status.name: ["$[[ status.plan_approved ]]"]
      work_item_type: ["$[[ entry_work_item_types ]]"]
      software_factory_enabled: [true]
    on_finish: null

  plan:
    stage: plan
    flow: generate_workplan
    event: work_item
    when:
      action: [status_changed]
      status.name: ["$[[ status.plan ]]"]
      work_item_type: ["$[[ entry_work_item_types ]]"]
    on_finish:
      status: "$[[ status.triage ]]"

  build:
    stage: build
    flow: developer
    event: work_item
    when:
      action: [status_changed]
      status.name: ["$[[ status.build ]]"]
      software_factory_enabled: [true]
    on_finish:
      status: next
      merge_requests_ready: "$[[ stages.build.mark_merge_requests_ready ]]"

  review_loop:
    stage: review
    flow: developer
    event: merge_request
    when:
      action: [requested_changes, pipeline_failed]
      created_by_flow: [true]
      draft: [false]

  merge_conflict:
    stage: review
    flow: developer
    event: merge_request_code_conflict
    when:
      created_by_flow: [true]
      draft: [false]

  relay:
    requires_stage: build
    flow: relay
    event: merge_request
    when:
      action: [merged]
      created_by_flow: [true]
      draft: [false]
      closes_blocking_work_item: [true]
```

Triage and Relay are not foundational flows yet. Until they are, the definition
refers to them as the AI Catalog flows owned by the GitLab project. See
[ADR 002](002_product_owns_the_factory.md). How it does that is settled in the
implementing merge request.

## Consequences

- A change to the definition is a change to a versioned file, reviewed like any
  other change to the product.
- A copy developed outside the product can be compared with the product's copy
  line by line.
- The definition can only express what the format allows. Logic that the format
  cannot express stays in Sync, and is decided through an ADR.
- A loader and a schema to validate the definition need building.

## Alternatives

**Code, as Sync is written today.** Nothing new to build, and logic is easy to
add. The copy developed outside the product cannot follow the same format, so
every change is translated by hand, and the version is a constant in the code.

**The format of the copy developed outside the product.** Bringing changes into
the product needs no translation. The product's format then changes whenever
the external copy does.

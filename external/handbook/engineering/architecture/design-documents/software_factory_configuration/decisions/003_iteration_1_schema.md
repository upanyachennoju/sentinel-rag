---
title: 'Software Factory ADR 003: The Iteration 1 configuration schema'
toc_hide: true
---

## Status

Accepted.

## Context

[Iteration 1](../_index.md#iteration-1) needs a schema that a project can set
up in one action, and that stays as close as possible to what is already
built. This schema is for the project configuration only. How the factory works
is in the factory definition. See [ADR 007](007_two_layers.md).

The file is held by the project that publishes the factory. Projects that get
their factory configuration from the AI Catalog have no file. See [ADR 001](001_repository_file_as_source_of_truth.md).

The file that is built today has four top-level keys: `factory`, `status`,
`stages`, and `review`. A Stage is active when it has a Status. Each Stage has
`start` and `exit`, each `automated` or `manual`, and only three of the four
combinations are valid. The settings of the Review Stage's fix loop live in the
top-level `review` key, separate from the Review Stage under `stages`, and are
read differently: Sync turns `status` and `stages` into triggers, but the fix
loop reads `review` from the file each time it runs.

Other keys are in use in some projects, for settings that the factory's flows
read: the marker label, the milestone that Triage sets, the age limit of a
Workplan, and the Status that approves a held Workplan. The product does not
read them, and new ones appear as the flows change. See [Changes from the file in use today](#changes-from-the-file-in-use-today).

## Decision

The Iteration 1 file is `.gitlab-dap-factory.yml` at the root of the
repository, read from the default branch, with a maximum size of 40 KB.

```yaml
schema: 2
name: My factory
description: The factory for our product's projects
visibility: restricted
status:
  triage: Start
  plan: Planning breakdown
  build: In dev
  verify: Verifying
  review: In review
  plan_approved: Ready for development
stages:
  triage:
    enabled: true
    metadata:
      marker_label: built-with-sf
      milestone: '^\d+\.\d+$'
      plan_check:
        max_age_hours: 48
  plan:
    enabled: true
  build:
    enabled: true
  verify:
    enabled: true
    manual: true
  review:
    enabled: true
    max_fix_runs: 3
```

In this example, Triage, Plan, and Build run their flows and move work on by
themselves. Build leaves its merge requests as drafts. People do Verify, and
mark the merge requests ready when they are done. Review runs its flow, then
waits for a human. Ship is not enabled.

Review starts on merge request events, not on a Status, so a manual Stage before
it does not hold it back by itself. In this example, Review waits for Verify
because Build leaves its merge requests as drafts. If Build marked them ready,
Review would start while the work item is still in Verify.

### Top-level keys

| Key | Type | Description |
|---|---|---|
| `schema` | Integer | The version of the schema. Iteration 1 is version `2`. A reader rejects a version it does not know. |
| `name` | String | A name for the factory, shown in the AI Catalog. |
| `description` | String | A description of the factory, shown in the AI Catalog. Optional. |
| `visibility` | `private` or `restricted` | Who can see and enable the factory. `private`, the default: only the project that publishes it. `restricted`: projects in the same top-level group. |
| `status` | Mapping of name to Status name | The Statuses the factory uses. See [The `status` key](#the-status-key). |
| `stages` | Mapping of Stage to settings | The settings of each Stage. |

### The `status` key

`status` holds the Statuses the factory uses:

- One for each enabled Stage, keyed by the Stage. A disabled Stage can have a
  Status, and it has no effect.
- In Iteration 1, one more: `plan_approved`, the Status that a human sets on a
  work item with a held Workplan, to approve it as it is. It is optional, and it
  is for the Checkpoint between Plan and Build.

Other keys under `status` are not part of the schema, and are warnings like
any other unknown key.

### Stage keys

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | Boolean | `false` | Whether the Stage is part of the factory. A disabled Stage is skipped: work moves past it to the next enabled Stage. |
| `manual` | Boolean | `false` | `true`: no flow runs, and people do the Stage and move the work on. `false`: the Stage's flow starts when a work item gets the Stage's Status. |
| `checkpoint` | Boolean | `false`, and `true` for Review | `true`: after the flow finishes, the work waits for a human to move it on. `false`: the work moves on by itself. |
| `flow` | AI Catalog item ID, or a foundational flow reference such as `developer/v1` | The factory definition's flow for the Stage | Optional. The flow that runs, if the project chooses one other than the default. |
| `mark_merge_requests_ready` | Boolean | `false` | Whether the merge requests the flow creates are marked ready when it finishes. |
| `metadata` | Mapping | None | Settings that only the Stage's flow reads. See [Metadata](#metadata). |

A disabled Stage and a manual Stage are different. Work moves past a disabled
Stage. Work stops at a manual Stage, and people do it.

### Settings of individual Stages

Settings that only one Stage uses, and that the product reads, live under that
Stage. They are not Exit checks or policies. In Iteration 1, these are the
Review Stage's settings, which the product's review loop reads.

| Key | Type | Default | Description |
|---|---|---|---|
| `review.reviewer` | Username | The Duo Code Review bot | The reviewer whose verdicts start a fix run. |
| `review.max_fix_runs` | Integer, 1 to 10 | `3` | The maximum number of fix runs before the loop stops. |

### Metadata

Each Stage can have a `metadata` mapping for settings that only the Stage's flow
reads. The product checks that it is a mapping, and nothing else. It does not
read the keys inside it, and nothing that Sync builds depends on them.

```yaml
stages:
  triage:
    metadata:
      marker_label: built-with-sf     # the label Triage adds to factory work items
      milestone: '^\d+\.\d+$'         # the milestone title Triage sets
      plan_check:
        max_age_hours: 48             # a Workplan older than this fails the plan check
```

A flow can add, change, or remove its own keys in `metadata` without changing
the schema. When a key needs to become part of the contract, so that the
product validates it or acts on it, it is promoted to a proper key through an
ADR.

Because the product never reads `metadata`, it cannot change which triggers
exist or where work goes. Anything that does, such as a new key under `status`,
must be a proper key.

`metadata` is only allowed under a Stage, so each key belongs to the Stage whose
flow reads it.

Labels are for people to see. Nothing in the factory decides what to run based
on a label.

### Rules

- `schema` must be `2`. A file with `schema: 1`, or with no `schema` key, is
  rejected, with a message that points to
  [the changes from the file in use today](#changes-from-the-file-in-use-today).
  An invalid file changes no triggers, so a factory that is already running
  keeps running until its file is updated.
- The Stage keys under `stages` are the six fixed Stages. Any other key is an
  error.
- Every enabled Stage must have a Status.
- Settings on a Stage that is not enabled are a warning. A disabled Stage can
  have a Status, but other settings on it usually mean `enabled: true` is
  missing.
- A Stage that the factory definition has no flow for, such as Verify or Ship in
  Iteration 1, must be manual if it is enabled.
- A manual Stage runs no flow, so setting `flow`, `checkpoint`,
  `mark_merge_requests_ready`, or `metadata` on it is an error.
- `metadata` must be a mapping. The product does not check the keys inside it.
- A Stage that runs a flow and has no Checkpoint moves work on by itself, so it
  needs an enabled Stage after it.
- `mark_merge_requests_ready` cannot be used with a Checkpoint.
- The Review Stage always has a Checkpoint. Leaving `checkpoint` out on Review
  means `true`, and setting it to `false` is an error.
- Each Status must exist in the project. Two enabled Stages that run a flow
  cannot share a Status, and `status.plan_approved` cannot be the Status of an
  enabled Stage.
- A custom flow must be enabled in the project. A foundational flow does not
  need to be, because enabling the factory turns on any foundational flow that
  is missing. In Iteration 1, the product does not turn on custom flows for a
  project.
- When the factory definition sends work to a specific Stage, that Stage must be
  enabled and not manual, because a manual Stage has no triggers to pick the
  work up. For example, Plan returns work to Triage, so a project with Plan
  enabled must also enable Triage, and Triage cannot be manual.
- Unknown keys, other than Stage keys, are warnings, not errors.

These rules follow the rules that the product already applies, rewritten for
`enabled`, `manual`, and `checkpoint`. The rules about `schema`,
`status.plan_approved`, settings on a disabled Stage, and Stages the factory
definition sends work to are new, as are `description`, `visibility`, and
`metadata`.

Everything the AI Catalog shows about a factory comes from the file, so a
factory is never edited in the catalog.

`schema` is the version of the project's file. It is separate from the version
of the factory definition. See [ADR 008](008_definition_changes_reach_projects.md).

### Changes from the file in use today

Factories running today use a file with a different shape. These are the
changes, and why. The configuration developed outside the product is designed
to change quickly (see [ADR 002](002_product_owns_the_factory.md)), so it can
follow this shape.

| In use today | Iteration 1 | Why |
|---|---|---|
| `factory` | `name` | It is a name. Renaming it leaves `factory` free for the end-state block of whole-factory settings. |
| `schema: 1` | `schema: 2` | The shape of the file changes, so its version changes. |
| A Stage with a Status is active | `enabled` | Turning a Stage on is stated, not implied by a Status. A Status can then be set for a group, while each factory turns its own Stages on. |
| `start: manual` | `manual: true` | A Stage that starts manually is a manual Stage: no flow runs, and people do it. Only three of the four combinations of `start` and `exit` were valid. |
| `exit: manual` | `checkpoint: true` | A manual exit is a Checkpoint: the flow runs, then a human moves the work on. |
| `status.<stage>` | `status.<stage>` | Kept as it is. |
| `status.plan_approved` | `status.plan_approved` | Kept as it is. It is a Status the project creates, so it sits with the other Statuses. |
| `review.reviewer`, `review.max_fix_runs` | `stages.review.reviewer`, `stages.review.max_fix_runs` | Settings that one Stage uses live with that Stage, and are read the same way as the Stage's other settings. |
| `review.label` | Removed | The review triggers already only start on non-draft merge requests that a flow created. Labels are for people to see, not for deciding what runs. |
| `triage.label` | `stages.triage.metadata.marker_label` | Only the Triage flow reads it, so it lives in Triage's metadata. The new name says what the label is for. |
| `triage.milestone`, `triage.plan_check.max_age_hours` | `stages.triage.metadata.milestone`, `stages.triage.metadata.plan_check.max_age_hours` | Only the Triage flow reads them, so they live in Triage's metadata. |
| `work_item_types`, `roles` | The factory definition | They are the same for every project in Iteration 1. Letting projects choose them can come later. |
| `project_overrides` | Not needed | Everything in the project's file is the project's to set. |
| `engine`, `flow_name`, `feedback_agent`, `flows`, `triggers`, `labels`, `agents`, `requires` | The factory definition, or not part of the configuration | They describe how the factory works, or the setup outside the product. See [ADR 007](007_two_layers.md). |
| Other keys under `status`, such as `complete`, `declined`, `blocked`, and `by_work_item_type` | Not in the schema | The product does not read them. They can be proposed through an ADR. |

### Known limitations

These are left for the next iteration, which plans Exit checks. See
[Next iteration](../_index.md#next-iteration-exit-checks).

- `checkpoint` has no effect on a Stage whose flow sets the next Status itself.
  In Iteration 1, that is Triage.
- `mark_merge_requests_ready` is an Exit check written as a setting. Review only
  starts on merge requests that are ready, so turning it off on Build stops
  Review from starting until a human marks them ready. That is also the only way
  a Stage between Build and Review can hold Review back.

A project that enables a shared factory gets the factory as it is published. To
change any part of it, a project publishes its own factory. Overriding parts of
a shared factory, without publishing a separate one, is future work. See
[ADR 007](007_two_layers.md).

### End-state direction

The [Software Factory Configuration PRD](https://gitlab.com/gitlab-com/ai-engineering/dap-sw-factory/-/blob/main/docs/ASF%20Config%20-%20PRD.md)
sketches a different shape: a `version` key, a `factory` block of whole-factory
settings, a `match` block for what enters the factory, and for each Stage a
`step` with a `flow_ref`, a `checkpoint`, `exit_checks`, and `skip` rules. It is
where the discussion is heading, not a commitment. Renaming `factory` to `name`
leaves `factory` free for that block, and `checkpoint` uses the same name.

## Consequences

- All the settings of a Stage are in one place.
- Each Stage says plainly whether it is on, whether people or a flow do it, and
  whether a human moves the work on afterwards.
- A stage with no settings beyond `enabled: true` runs its flow and moves work on
  by itself.
- Renaming `factory`, replacing `start` and `exit`, and moving the review and
  Triage settings are breaking changes to the file. Existing files are migrated
  to `schema: 2`. The product does not accept the older shapes.
- Settings that the product reads are part of the schema, so the product
  validates them, and new ones are proposed through an ADR.
- Settings that only a Stage's flow reads go in that Stage's `metadata`. They
  can change as quickly as the flow does, and the product does not validate
  them, so a mistake in one shows up when the flow runs. A key that becomes
  stable, or that the product needs to act on, is promoted through an ADR.
- `metadata` could become a permanent home for keys that should be promoted. The
  keys in use are reviewed at each iteration, and promoted or dropped.
- Checkpoints are expressed as `checkpoint: true`, or as
  `status.plan_approved`. Exit checks and failure routing are not in the schema.

## Alternatives

**Keep `start` and `exit`.** No change to existing files. One of their four
combinations is invalid, and a manual start reads like an approval before the
flow, when it means people do the Stage.

**One `mode` key with three values,** such as `automated`, `checkpoint`, and
`manual`. No invalid combinations. It reads less plainly than two booleans, and
does not match the end-state `checkpoint` key.

**A Stage is active when it has a Status,** as today. One less key. Turning a
Stage on is implied, and cannot be separated from where Statuses are set.

**Keep the top-level `review` key.** No change to existing files. The Review
Stage's settings stay split across two places, and are read in two different
ways.

**Keep the settings of individual Stages as top-level keys,** such as a
`triage` key. Matches files in use today. Settings of one Stage are spread
across the file, and the top level grows a key for each Stage that has
settings.

**Every setting as a proper key.** The product validates everything. Each new
setting that a flow reads needs a schema change, which slows down flows that
are still changing quickly.

**A free-form settings block that the product also reads.** New settings need
no schema change. The product cannot validate settings it acts on, and the
schema stops being the contract for the file. `metadata` avoids this, because
the product never reads it.

**A top-level `metadata` mapping.** One place for every extension key. Keys have
no owning Stage, so it is unclear which flow reads them.

---
title: "Reporting and measurement"
description: How the Co-Create & Community Engineering team measures growth outcomes, reports progress, and uses supporting metrics and dashboards
---

## Why this exists

We report work against the [contributor flywheel and growth outcomes](/handbook/marketing/developer-relations/engineering/#strategy).
This page defines our measures, reporting categories, and ownership so anyone can distinguish outcomes from activity.
For projects, prioritisation, and delivery, see [How we work](/handbook/marketing/developer-relations/engineering/how-we-work/).

We intend to bring these metrics into the [contributor flywheel board](https://flywheel-97bd65.gitlab.io/) so activity and outcomes can be viewed alongside work.
Where relevant, we intend to break metrics down by customer contribution and individual contribution.

## Measuring the flywheel

The flywheel supports two growth outcomes:

- **[Customer Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/35):** expansion pipeline through co-creation.
  Attribution (sourced versus influenced pipeline), measurement window, baseline, and target are being defined.
- **[Product Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/36):** valuable contributions.
  The definition of value, contribution scope, measure, baseline, and target are under development.

Contribution volume and speed provide supporting context, not proof of value.
Numeric ambitions from previous planning require reconfirmation under these outcomes.
OKRs are not public.

### Supporting signals and activities

These examples explain what progress through the flywheel could look like.
They are not a list of configured metrics or agreed baselines and targets.

| Stage | Examples | What they tell us |
|---|---|---|
| **Awareness** | Reach, contributor platform visits, and applications. | Leading signals of interest, not evidence of valuable contributions or customer growth. |
| **Onboarding & Enablement** | Onboarding issues completed, Co-Create workshops, and a contributor's first contribution. | Completed onboarding issues and workshops are activity measures, not proof that a contribution followed. A first contribution shows progress from getting started to contributing; its value still needs evidence. |
| **Contributing** | Ongoing valuable contributions and collaboration. | Evidence of sustained contribution, with value assessed separately from volume. |

Advocacy can build awareness throughout the journey.
Events, content, and social posts are activities; their reach is a supporting signal.

### Performance indicator references

Historical references include [Unique Wider Community Contributors per Month](/handbook/marketing/developer-relations/performance-indicators/#unique-wider-community-contributors-per-month) and [Open Community MR Age (OCMA)](/handbook/marketing/developer-relations/performance-indicators/#open-community-mr-age).

For the team, SHIP Time (Scope Handoff to Impact Published) supersedes OCMA.
It measures the time from an assigned idea entering delivery to a reusable artifact shipping.
The SHIP Time baseline is being established; the legacy Tableau documentation below still describes OCMA, not a migrated SHIP Time dashboard.

Community office hours, hackathons, contribution automation, coaching, and improvements to CI and contribution tooling are activities supporting these indicators.
Report their results rather than treating their completion as outcome evidence.

## Report progress

Report delivery progress separately from outcomes.
Completing an action shows that work shipped; it does not prove a KPI improved.
Report the result with supporting evidence, and make unknown baselines, targets, or attribution explicit rather than substituting issue counts.

### The structure

Each quarter, we reassess our **objective**, **KPIs**, and **PIs**, assign ownership, and review delivery progress.

- The objective sets the qualitative direction.
- KPIs measure aggregate growth outcomes across contributions; PIs provide supporting signals to help interpret those outcomes.
- Contributions may influence both Customer Growth and Product Growth; we do not assign each delivery item to a single outcome.

The flywheel brings delivery work and measurement together.
Work is organised under the delivery epics below, with relevant metrics and indicators intended to appear alongside it in the visualisation.
KPI and PI records describe what we measure; they do not act as parent containers for delivery work.
All delivery issues and epics sit beneath one of these epics, directly or through child epics:

- [Awareness (54)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/54)
- [Onboarding & Enablement (56)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/56)
- [Contributing (57)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/57)
- [Advocacy (58)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/58)
- [Outside objectives (59)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/59)
- [Operations and team efficiency (60)](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/60)

KPI and PI measurement records sit outside this delivery hierarchy and do not act as delivery parents.
PIs are supporting measures, not children of KPI records.
See [delivery groups](/handbook/marketing/developer-relations/engineering/how-we-work/#epics-and-delivery-groups) for how to organise delivery work.

### The categories

We use four reporting types to distinguish measurement records from delivery work.
These types describe how to report an item, not where it sits in GitLab.

| Type | What we report | Reporting approach |
|---|---|---|
| **KPI** | A key aggregate growth outcome. | Report the measure against its baseline and target, making gaps and attribution limits explicit. |
| **PI** | A supporting measure that helps interpret outcomes. | Report its own measure and context, without treating it as proof that a KPI improved. |
| **Action** | A discrete deliverable. | Report delivery status and results, distinguishing completion from evidence of outcome change. |
| **Recurring** | Repeated delivery work. | Report status and results for each cycle, linking to the process it tracks. |

In summary, **KPIs** measure aggregate outcomes, **PIs** provide supporting context, and **actions** and **recurring** items describe delivery.
Recurring describes cadence, not a separate kind of outcome.
We retain it as a reporting type for convenience, even though recurring work also consists of actions.

Delivery work does not need its own metric to be valid.
Explain its purpose and report what happened without claiming an unmeasured KPI impact.

### How the category is recorded

Use one `report-as::` scoped label per item included in team reporting, whether a measurement record or delivery work:

| Label | Reporting type |
|---|---|
| `report-as::kpi` | KPI |
| `report-as::pi` | PI |
| `report-as::action` | Action |
| `report-as::recurring` | Recurring |

The scoped label permits one reporting type at a time.
For repeated delivery work, use `report-as::recurring` rather than also applying `report-as::action`.
An item included in team reporting without a `report-as::` label needs classification.

These labels are our reporting convention, independent of GitLab nesting.
They identify how to present an item: KPI outcomes, PI signals, or delivery status and results.
They do not assign contributions to a single outcome or establish causal attribution.
Do not infer a reporting type from an item's parent or board position.

### Who decides, and who owns

Two responsibilities, kept separate:

1. **Classification is decided at the team level, with the objective owner as the decisive voice.**
   Agree whether to report an item as KPI, PI, action, or recurring, with confirmation from the objective owner.
   Classification does not change the delivery hierarchy or require choosing a single growth outcome.
   We reformulate and iterate as our understanding sharpens.
1. **Each measurement record and larger delivery item has a DRI.**
   As a [Directly Responsible Individual](/handbook/people-group/directly-responsible-individuals/), you are not required to execute the work.
   All of our work is a team effort.
   For a measurement record, the DRI owns its definition, reporting, and interpretation, including uncertainty and attribution limits.
   For delivery work, the DRI owns the delivery strategy and reporting of progress and results.
   As DRI, you own the decision and escalate when you see risks or opportunities.

The reporting type tells you how to report an item; the DRI tells you who owns that reporting.

## Dashboards we use

The legacy Tableau dashboard documentation lists the following measures.

- [Wider Community PIs](https://us-west-2b.online.tableau.com/t/gitlabpublic/views/WiderCommunityPIsPart1/WiderCommunityPIsDashboardPart1)
  - Unique Wider Community Contributors per Month
  - Amount of MRs created, merged & closed
  - Time between MR created and merged (OCMA, a historical measure for the team)
  - Time between MR ready for review & reviewed

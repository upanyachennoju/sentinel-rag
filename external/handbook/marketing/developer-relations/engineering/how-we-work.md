---
title: "How we work"
description: How the Co-Create & Community Engineering team structures, prioritises, and delivers work
---

## Why this exists

We organise work around the [contributor flywheel and growth outcomes](/handbook/marketing/developer-relations/engineering/#strategy).
This page connects our backlog, planning, and delivery so anyone can understand what we are doing, why, and who owns it.
See [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/) for outcomes, reporting categories, and supporting metrics.

## Structure work

### Projects and issues

Our [team project](https://gitlab.com/gitlab-org/developer-relations/contributor-success/team-task) is the entry point for the team's tasks and backlog.
The issue location depends on the work:

- **GitLab product and contribution flow:** create public issues that enhance the open source GitLab project in [gitlab-org/gitlab](https://gitlab.com/gitlab-org/gitlab) by default.
  Contributors and team members should be able to work on them alike.
- **Team operations and coordination:** use [team-task](https://gitlab.com/gitlab-org/developer-relations/contributor-success/team-task) for internal team workings, onboarding, and customer coordination that belongs separately from the GitLab product project.
- **Contributor platform delivery:** use [contributors-gitlab-com](https://gitlab.com/gitlab-org/developer-relations/contributor-success/contributors-gitlab-com/-/issues) for small, scoped, actionable technical tasks.
  Track larger platform initiatives, planning, and coordination in `team-task`, linking their implementation issues rather than duplicating the same delivery task.
  Use a group epic where appropriate to organise the larger work.
- **Contributor platform alerts:** follow [observability alert triage](/handbook/marketing/developer-relations/engineering/observability-alert-triage/).
  Alerts are created in `contributors-gitlab-com`; keep sensitive details in the confidential alert issue.

### Epics and delivery groups

Use epics to group related delivery work and issues to describe concrete deliverables.
Group delivery under the relevant [flywheel stage or Advocacy epic](/handbook/marketing/developer-relations/engineering/#contributor-flywheel), using child epics where needed.

- [Outside objectives](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/59) holds cross-cutting work.
- [Operations and team efficiency](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/60) holds operational work.
  Neither is a funnel stage.

The [Customer Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/35) and [Product Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/36) records define outcomes, not delivery containers.

For a [high-effort issue](#effort), consider an epic and smaller, independently useful issues rather than one large delivery task.
For a high-effort epic, consider child epics, smaller issues, or phased delivery milestones.
These are ways to make progress reviewable, not automatic requirements based on an estimate.

### Boards and visibility

The [contributor flywheel board](https://flywheel-97bd65.gitlab.io/) groups delivery by stage and epic.
We aren't yet using GitLab epic and issue boards, but will consider them (probably grouped by priority or assignee) in the future.

The flywheel board is not a complete cross-project backlog.
Its [counting rules](https://gitlab.com/gitlab-org/developer-relations/contributor-success/flywheel/-/blob/main/README.md#what-counts) include open `contributor-success` epics and open `team-task` issues only.
Issues in other projects are excluded even when attached to those epics.
Sign-in and permissions also affect what each viewer sees.
For outcome reporting rather than board placeholders, see [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/#report-progress).

When reporting work outside `team-task`, link to its issue rather than treating an absent board entry as absent work.
A `team-task` coordination issue gives a larger platform initiative visibility, but its `contributors-gitlab-com` implementation issues remain excluded.
Representing all owning-project issues in a cross-project backlog remains an open decision; board coverage does not change the issue-routing rules above.

## Assess and prioritise

Validate effort against expected impact on our team strategy before committing to delivery.

### Impact and effort

For new issues, use the issue template to capture the initial rationale:

- **[Impact](#impact):** who benefits and what changes, including evidenced savings.
- **[Effort](#effort):** total delivery and ongoing work over a stated planning horizon, with assumptions and uncertainty.
- **Contributor participation:** what a community contributor could deliver and what support the team would provide, or why the work is not suitable yet.
- **[Priority](#priority-labels).**

Use plain Low, Medium, or High assessments for impact and effort.
These are starting guidelines to calibrate over time, not the definitions of GitLab-wide `Impact::` or `Effort::` labels.
Capture the same context in new epic descriptions.

For items covered by the [weekly triage report](#weekly-triage-report), apply the required scoped labels during creation or refinement.
Labels complement the rationale; they do not replace it.
AI-generated assessments are inputs to human judgement, not completed human reviews.
Existing labels alone do not show that a person has checked the reasoning.

When reassessing an existing issue or epic, post a comment explaining why a meaningful assessment changes, especially when it affects sequencing or scope.
Update the description's durable context when the underlying scope changes.
Avoid comments for purely mechanical label corrections or bulk labelling that does not change the assessment.

Compare rough estimates during refinement using judgement, not a numeric scoring formula.
Use the [priority matrix](#priority-labels) as the default, documenting any exceptions.
Split work when a smaller deliverable can test the assumption or remove the blocker.
Record the reason for the chosen priority so others can revisit it when evidence changes.
Unknown impact or effort is not Low.
Keep confidence separate from the assessment, and identify the smallest discovery action needed to resolve uncertainty.

#### Impact

Every item needs an expected benefit: describe who benefits, the problem or blocker, and the contribution to a growth outcome or supporting indicator.
Link evidence, such as contributor feedback or an observed bottleneck, and state confidence and assumptions.
Separate the observed problem from the predicted benefit of solving it.
Include expected time or support savings here, supported by evidence, frequency, and a stated planning horizon.
Do not deduct savings from effort or count the same benefit twice under different descriptions.
Describe how we could recognise a useful result, following the [outcome reporting guidance](/handbook/marketing/developer-relations/engineering/reporting/#report-progress), without inventing a baseline or target.

| Assessment | Decision anchor | Evidence to explain the choice |
| --- | --- | --- |
| Low | An incremental convenience or local improvement. The affected task or outcome remains achievable without it; the change does not remove a substantial recurring obstacle. | Describe the friction and who encounters it. Explain the limited consequence of leaving it unchanged. |
| Medium | Removes a meaningful recurring blocker or improves a shared workflow for an identifiable group, reducing repeated delays or workarounds. Shared use alone is insufficient; the improvement must go beyond convenience without the substantial outcome change described under High. | Link examples of the recurring problem, affected workflow, and expected change. Explain why this is more than a local improvement. |
| High | Removes a critical barrier to a valuable contribution or key customer outcome, a significant shared bottleneck, or supports a material growth outcome. The expected change must substantially affect the outcome, not just improve the workflow. | Show what important outcome is blocked or substantially constrained, for whom, and how the change addresses it. For reusable capabilities, link evidence of use or adoption needs, not hypothetical reuse. Explain why Medium understates the consequence. |

Consider reach, depth of benefit, frequency, and reuse together; headcount alone does not determine impact, and customer work is not automatically High.
Explain why the evidence supports the chosen band rather than an adjacent band.
Depth can justify High impact for a small audience; broad reach with little benefit does not automatically justify High.
Keep urgency and implementation size out of the impact assessment.
Calling work strategic, reusable, or growth-related does not establish High impact.
Valuable experiments do not need certainty: if impact is unknown, state the uncertainty and propose a small experiment with a learning goal.

Illustrative calibration examples, not evidence about current team work:

- **Low:** improve onboarding instructions that contributors already follow successfully, removing occasional clarification questions.
- **Medium:** improve the same instructions to remove repeated setup failures and support-assisted workarounds for an identifiable contributor group.
- **High:** correct the same instructions where evidence shows contributors cannot proceed to a valuable contribution and no viable workaround exists.

These examples do not assign impact by work category; assess the benefit and evidence for each item.

#### Effort

Estimate total hands-on person-effort across everyone involved: delivery plus ongoing maintenance, support, and operations over a stated planning horizon.
Record delivery and recurring components separately, including frequency and assumptions, then use their combined total for the overall effort band.
Compare alternatives over the same horizon, not elapsed calendar time or unstated lifetime obligations.
A working person-day means the work one person could complete in a normal working day, without prescribing a fixed hour count.
Add contributions across people: parallel work can shorten elapsed time without reducing total person-effort.
Include discovery, design, implementation, testing, review, documentation, coordination, and rollout, as well as the ongoing work needed to sustain the useful deliverable.
Waiting for a dependency is not hands-on effort, but coordinating that dependency is.
Describe the smallest useful deliverable, dependencies, and uncertainty.
If uncertainty prevents an estimate, including unknown recurring burden, scope a discovery action rather than assigning Low effort by default.

| Item type | Low | Medium | High |
| --- | --- | --- | --- |
| Issue | A few hours of total delivery and ongoing person-effort over the stated horizon, including checks and review. | About one working person-day of total delivery and ongoing effort over the stated horizon, rather than a short task or multi-day commitment. | Multiple working person-days of total delivery and ongoing effort over the stated horizon, even if implementation takes only a few hours. |
| Epic | A few working person-days of aggregate delivery and ongoing effort across its scope over the stated horizon. | A few working person-weeks of aggregate delivery and ongoing effort over the stated horizon: a coordinated set of deliverables, beyond a few days. | Longer than a few working person-weeks of aggregate delivery and ongoing effort over the stated horizon; consider phases or child epics to make the scope reviewable. |

These bands are rough guides, not exact boundaries or delivery commitments.
They retain judgement between hours and about a day, or days and weeks; calibration below helps the team interpret those boundaries consistently.
At a boundary, state the expected effort range and choose the band that best describes delivery and ongoing work together.
Explain what would move it into the adjacent band; do not choose a smaller band by excluding necessary testing, coordination, or recurring work.
Complexity and dependencies inform the estimate but do not set a band by themselves.
An epic estimate covers its aggregate scope over the stated horizon; do not compare a Low epic directly with a Low issue or count both in a roll-up.

Material recurring work can raise the overall effort band even when implementation takes only a few hours.
Expected savings contribute to impact, not a lower or negative net-effort estimate.
For an automation, include the work to build, maintain, and operate it in effort; assess the manual work it avoids under impact.

Community participation changes who supplies capacity, not necessarily total effort.
Identify what a community contributor could deliver and what support the team would need to provide.
Where suitable, define a bounded deliverable and the team's scoping, onboarding, mentoring, coordination, and review work.
Agree who would own ongoing maintenance and support, including any handover.
Include everyone's delivery and ongoing work in the overall estimate, and identify the team's share for capacity planning.
Record actual contributor interest and availability, any uncertainty, and a fallback if contributions do not happen.
Do not treat possible community participation as committed capacity.
For example, a multi-day issue remains High total effort when the community implements it; the team still budgets review and support.
Assess contributor enablement, shared ownership, or reusable capability benefits separately under impact, using evidence rather than an automatic uplift for community involvement.

For the same hypothetical onboarding-instructions change, assume negligible ongoing work over the stated planning horizon:

- **Low:** edit a known paragraph, verify the documented steps, and review the change within a few hours in total.
- **Medium:** reproduce the documented failure, revise the instructions, validate the fix, and review it in about one working day in total.
- **High:** investigate several supported setups and validate revised instructions across them, requiring multiple working days in total.

In contrast, a hypothetical change taking a few hours to implement is High effort if recurring support adds multiple person-days over the stated horizon.
Record the expected support frequency and effort per occurrence to explain that assessment.
An automation that avoids repeated manual support can have substantial impact, but its effort still includes delivery and ongoing upkeep without deducting those savings.

The impact of these changes depends on the problem they solve, not the effort band.

Aim for Low- or Medium-effort actions in `contributors-gitlab-com`.
For High-effort issues, review splitting and [tracking the larger work in `team-task`](#projects-and-issues), with an [epic where useful](#epics-and-delivery-groups).

### Priority labels

Normally, determine priority from impact and effort using the table below.
Explain capacity-driven sequencing decisions or other overrides rather than silently changing either assessment.

| Impact | Low effort | Medium effort | High effort |
| --- | --- | --- | --- |
| High | `priority::1` | `priority::1` | `priority::2` |
| Medium | `priority::1` | `priority::2` | `priority::3` |
| Low | `priority::2` | `priority::3` | `priority::4` |

`priority::1` is the highest priority; `priority::4` is the lowest.
Priority expresses relative importance, not a delivery commitment, date, or assignment.
Urgency, dependencies, or strategic commitments can override the default.
Explain an override in the initial rationale or, when reassessing existing work, in a comment.
Name the deadline, dependency, or commitment and the consequence of delay.

## Deliver work

Larger items have a [DRI](/handbook/marketing/developer-relations/engineering/reporting/#who-decides-and-who-owns) who owns the strategy and reporting, not necessarily every implementation task.

### Workflow labels

We are not currently using workflow labels to track our work.
In future, we may adopt work item statuses but should avoid legacy workflow labels.

### How to pick issues

Select issues by priority.
Focus on `priority::1` and `priority::2` for the current quarter.
A lower-priority task can fit between larger projects.
Use GitLab's principles of efficiency and iteration to act as a manager of one when choosing tasks.

Keep the issue's status, implementation plan, and blockers current as delivery progresses.
Use the [team stand-up](#stand-up) to collaborate on progress and blockers.

## Team cadence

### Weekly triage report

Triage automation is configured to run on Mondays at 02:00 UTC and create a confidential **Contributor Success weekly triage report** issue in [team-task](https://gitlab.com/gitlab-org/developer-relations/contributor-success/team-task/-/issues).
No report is created when there are no findings.

The report checks open epics directly in the Contributor Success group and open issues in `team-task` for:

- Missing `Impact::*`, `Effort::*`, or `priority::*` labels.
- Assigned work last updated more than 14 days ago.
- Missing or incorrect epic ancestry to the [delivery groups](#epics-and-delivery-groups).

The label checks assess completeness, not the quality of the reasoning.
Subgroup epics and issues in other projects are outside its scope, even when linked to an included epic.
The [triage report helper](https://gitlab.com/gitlab-org/quality/triage-ops/-/blob/master/lib/contributor_success_triage_report_helper.rb) defines the checks and exceptions; the [report policy](https://gitlab.com/gitlab-org/quality/triage-ops/-/blob/master/policies/groups/gitlab-org/contributor-success/weekly-triage-report.yml) defines issue creation.

Review the items in your report section and correct labels or epic hierarchy on the source issue or epic.
For stale assigned work, share a meaningful progress update or unassign yourself if you no longer own it.
Tick each checkbox after addressing its findings; ticking a box does not update the source item.

Your report section assigns triage follow-up, not implementation ownership.
The automation does not change source assignees or other source item data.

### Human backlog review

**Proposal:** Consider a `needs retriage` queue (label) for issues without an explicit human review or whose last human review was 90+ days ago,
and revisit material changes sooner.
Use the recorded human review date (label removal), not `updated_at` or bot activity, to judge freshness.
This is a process proposal, not an implemented queue or automation.

### Retrospective

The most recent recorded team retrospective covered [FY26Q3](https://gitlab.com/gitlab-org/developer-relations/contributor-success/team-task/-/issues/1002) and ran asynchronously in November 2025.
We have not held regular retrospectives for several quarters.
We are reviewing how we work and may resume retrospectives in future.

### Stand-up

The purpose of this stand-up is to collaborate between team members.
This is a team-specific meeting to check in on blockers, progress and ways to think differently and iterate towards our goals.

- Agenda: <https://docs.google.com/document/d/1chIzCdg1CNRrRRuYR7c7OW_BF1mBxKFTJoXyP2HLt4E/edit#heading=h.o6qzal1u0b7i>

## Report progress

See [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/#report-progress) for how we separate outcomes from delivery activity, classify work, assign reporting ownership, and use supporting metrics and dashboards.

---
title: "Self-Managed Database Team"
description: "The Self-Managed Database team gives self-managed customers visibility into the state of their database, faster database migrations, and a prediction of how long an upgrade takes."
---

The Self-Managed Database team formed in September 2026 from the self-managed half of the [Database Health](/handbook/engineering/data-engineering/database-excellence/database-health/) team and the upgrade and migration work that had been planned for a separate Database Migrations team. Until November 2026, the team was called Self-Managed Database Experience, and its GitLab group label was `group::database health`.

## Scope

### Database state visibility

We give self-managed administrators visibility into the state of their database, so they can upgrade with confidence and keep the database healthy between upgrades. Before an upgrade, we check the integrity of the database, its objects, and its configuration. Between upgrades, we check the performance and operation of the database. We make the database health and the severity of each problem available in the product, in one place for administrators and support. Detection is our commitment. Where possible, we also guide administrators to fix the problems we find, or fix them automatically. The result is fewer failed upgrades, fewer database incidents, and fewer database-related support tickets.

### Migration testing

We make sure that every migration is tested against data before it reaches customers. The multi-version upgrade test restores the database of the latest required stop and runs every newer migration against it. A migration that changes a table with no data in that database passes without being tested. We work with the feature teams that own the tables, so that every table has fixture data, and new tables cannot merge without it. The result is fewer migrations that fail for the first time during a customer upgrade.

### Upgrade time prediction

We help self-managed administrators plan their upgrade. We predict how long the migrations of an upgrade take and which migrations can affect performance. We base the prediction on the data of the instance itself, not on general estimates. Administrators can then plan the maintenance window with confidence. The result is fewer unexpected delays during upgrades and fewer upgrade-related support tickets.

### Dependency graph migrations

We speed up database migrations and reduce the time an upgrade takes for self-managed customers. Migrations run in the correct order, and independent migrations run at the same time. We move most of the migration work to before the maintenance window, so the downtime is short. Customers upgrade directly to their target version, without stops at intermediate versions. We make sure that the data stays correct after each upgrade.

## Team

The team is composed of backend engineers with deep PostgreSQL and Rails migration experience. Regardless of role, all team members share stage-level responsibilities including database reviews, oncall rotations, and operational needs alongside the other Database Excellence teams.

{{< group-by-slugs nbelokolodov amsingh6 imanpalsingh krasimirangelov pradumkumar10 >}}

## Project management process

Our team uses a hybrid of Scrum to manage projects. This process follows the GitLab [monthly milestone release cycle](/handbook/engineering/releases/monthly-releases/).

- We work only from issue boards. The issue boards are our single source of truth.
- We move issues to the next workflow stage continuously.
- We work on both product and engineering initiatives.
- We prioritize and estimate all issues that we work on.
- We plan each monthly milestone before it starts.
- We do weekly check-ins to share updates in the team.

The Engineering Manager (EM) owns delivery program management for the team. The EM breaks larger problems into actionable work with clear owners, acceptance criteria, and delivery dates. The Product Manager (PM) owns the product definition, the customer conversations, and the adoption outcomes.

### Workflow

We use these build stage labels from the [Product Development Flow](/handbook/product-development/how-we-work/product-development-flow/#workflow-summary):

| Label | Usage |
| --- | --- |
| `~"workflow::planning breakdown"` | The EM applies it when engineers can break down the issue and [estimate](#estimation) it. |
| `~"workflow::ready for development"` | The EM applies it when the issue is broken down and scheduled. |
| `~"workflow::in dev"` | The engineer applies it when work on the issue starts, including documentation. |
| `~"workflow::in review"` | The engineer applies it when all MRs for the issue are in review. |
| `~"workflow::verification"` | The engineer applies it when the MRs are merged and the change needs verification in staging or production. |
| `~"workflow::complete"` | The engineer applies it when the change is verified, and closes the issue. |
| `~"workflow::blocked"` | Any team member applies it when the issue is blocked, for example by a technical problem, an open question, or a dependency on another team. |

### Milestone planning and timeline

We follow the [Product Development Timeline](/handbook/engineering/workflow/#product-development-timeline). Self-Managed releases are monthly snapshots cut from stable GitLab.com code, so our changes reach GitLab.com first and self-managed customers in the next [monthly release](/handbook/engineering/releases/monthly-releases/). The [deployments and releases](/handbook/engineering/deployments-and-releases/) page explains how the two processes work together. We plan the next milestone in the last two weeks of the current milestone. Development starts when the next milestone starts.

#### Planning and breakdown phase

This phase starts two weeks before the end of the current milestone.

1. Initial planning
    1. EM: Creates the milestone planning issue and adds the objective and theme of the milestone, with input from the PM.
    1. PM: Prioritizes product issues.
    1. EM: Adds and prioritizes engineering issues and high-priority bugs, and adds the product issues that the PM prioritized.
    1. EM: Makes sure that only the issues in the planning issue are in the milestone. The EM and the PM agree on the scope.
1. Breakdown and weighing
    1. EM: Removes weights that are older than six months, and moves unweighed issues to `~"workflow::planning breakdown"`.
    1. Engineers: Add a solution proposal if there is none, add their [estimation](#estimation), ask questions, link blockers, and break down issues if necessary.
    1. EM: Moves estimated issues to `~"workflow::ready for development"`.
1. Final planning
    1. EM: Adds issues that will probably carry over from the current milestone.
    1. EM and PM: Add or remove issues based on weights.
    1. EM: Prioritizes the issues on the [next milestone board](https://gitlab.com/groups/gitlab-org/-/boards/11667448?milestone_title=Upcoming&label_name[]=group%3A%3Aself-managed%20database).
    1. EM and PM: Present the plan in the last team sync of the current milestone.

#### Development phase

This phase starts on the first day of the new milestone.

- Engineers assign themselves to issues on the [current milestone board](https://gitlab.com/groups/gitlab-org/-/boards/11648246?milestone_title=Started&label_name[]=group%3A%3Aself-managed%20database) in priority order, based on interest and experience.
- When no issues are left, engineers first help with issues that other engineers have. If there is nothing to help with, they tell the EM, who adds issues from the next milestone.

#### Milestone commitment

The milestone commitment is the list of issues that we aim to complete in the milestone. We [plan ambitiously](/handbook/product/product-principles/#how-this-impacts-planning), so we do not always deliver everything.

#### Due dates

We sometimes add a due date to an issue to tell stakeholders when we expect to deliver it. A due date does not put pressure on the team. We also use due dates to timebox iterations. For example, a due date of one week instead of one month helps us find a smaller iteration.

### Agentic development

We follow the [agentic development](/handbook/engineering/development/principles/#develop-with-agents) direction. From FY28 (February 2027), every engineer uses agents to write, test, and improve code instead of editing it by hand.

- Engineers delegate complete, longer-running tasks to agents. They define the outcome, the constraints, and the acceptance criteria, and let the agent work between checkpoints without step-by-step supervision.
- Engineers stay accountable for the design, quality, security, and reliability of everything they ship, including the code that agents write.
- The EM uses agents to audit the codebase and delivers improvements to product code, such as bug fixes, refactoring, and tests, through review and merge. The EM also coaches engineers on agentic workflows and removes blockers.
- Every change passes the applicable automated checks: a green pipeline, clean security scans, close to 100% test coverage on the changed lines, and functional tests for new behavior.
- We follow the [Code Review Guidelines](/handbook/engineering/workflow/code-review/) as GitLab moves toward risk-based review. Database schema changes are high-risk, so they need a second, independent human reviewer, in addition to the database review that the [Database Architecture](/handbook/engineering/data-engineering/database-excellence/database-architecture/) team coordinates.

### Estimation

We estimate issues async. Each issue scheduled for an upcoming milestone gets an initial weight.

- Each issue needs two estimations. A ➕ reaction to an estimation counts as agreement. Exceptions are issues that come up during the milestone, or issues where only one engineer has the necessary knowledge.
- If the two estimations agree, the second engineer sets the weight. If they do not agree, the second engineer mentions the first engineer to resolve it.
- An estimation includes a proposed solution if the issue has none, or if the estimation suggests a different one. Spikes are an exception, and get a weight of 8 by default.
- If an issue has many unknowns, we estimate high.

We value velocity over predictability. Estimation helps us focus on the MVC and find blind spots. We aim for 70% predictability, not 90%.

See the [unweighed upcoming issues](https://gitlab.com/groups/gitlab-org/-/issues?sort=created_date&state=opened&label_name[]=group::self-managed+database&weight=None&milestone_title=Upcoming).

#### Estimation examples

| Weight | Definition | Example |
| --- | --- | --- |
| 1 | The simplest possible change. We are sure that it has no side effects. | TBD |
| 2 | A simple change with minimal code changes. We understand all of the requirements. | TBD |
| 3 | A simple change with a bigger code footprint, for example many files or tests. The requirements are clear. | TBD |
| 5 | A complex change that affects many areas of the codebase and can include refactoring. We understand the requirements, but we expect some gaps. | TBD |
| 8 | Only used for spikes. If an issue appears to have the weight higher than 5 it has to be broken into smaller parts. | TBD |

#### Estimation template

Engineers can use this template when they add an estimation to an issue.

```markdown
### Refinement / Weighing

**Ready for Development**: Yes/No

<!--
Is the issue clear? Is it small enough, or can we break it into smaller issues? If so, how?
-->

**Weight**: X

**Reasoning**:

<!--
How can we break down this issue? Which code changes does it need? Link to prior art and similar examples.
-->

**Iteration MR/Issues Count**: Y

<!--
Can we split the issue into smaller issues or MRs? List them, and note any caveats.
-->

**Documentation required**: Yes/No

<!--
Do we need to add or change documentation?
-->
```

---
title: Growth Milestone Planning, Refinement and Estimation
description: "Continuous refinement process and estimation guidelines for Growth teams"
---

## Milestone Planning Phase

Growth operates on a continuous flow model anchored by milestone planning. The milestone planning issue serves as the central coordination hub, aligning priorities, ownership, and timelines.

- Milestone planning starts at-least two weeks before the actual start date of milestones
- A milestone planning Issue is created following [milestone planning template](https://gitlab.com/gitlab-org/growth/team-tasks/-/blob/master/.gitlab/issue_templates/milestone-planning-issue.md)
- Planning Issue includes strategic themes, focused work tracks for Design, Feature work, Tech Debt, Bugs and available capacity of the Engineers
- PM, EM, UXM, Designers and Engineers identifies epics and Issues for the target milestone across the feature, experiment, bugs and annotate with target milestone
- PMs work with EM to break down priority projects into implementation Issues usually before milestone start date (as required)
- Ideally, issues assigned to a target milestone should have cleared the design stage before milestone begins. This gives engineering enough clarity to scope and plan delivery with confidence. If market commitments require locking a target milestone before design is complete, we will treat it as an exception.
- EM organizes a milestone kickoff meeting on the start date of the target milestone. Engineers are expected to review the milestone issues ahead of time and self-assign [DRI](./engineering_dri.md) based on interest, capacity, and complexity. The kickoff is a discussion forum and not an assignment session for surfacing blockers, dependencies, and open questions before work begins.

## Execution Phase

- DRIs coordinate work across Issues, manage dependencies, and flag blockers immediately
- The complete development process follows [Work Progression Guidelines](#work-progression-guidelines)
<!-- markdownlint-disable-next-line MD051 : the anchor is valid; lint miscomputes it because of the {.h5} heading attribute -->
- The priority projects and work listed in milestone planning take precedence. Once those are completed and there is available capacity, engineers can pick up additional Issues from the [work queue boards](#work-queue-boards).
- Bot posts weekly progress update in milestone planning Issue showing work completed, in-progress, blocked, risks, and velocity
- Retrospective feedback is collected in the milestone planning Issue thread rather than a separate retrospective Issue

### Two Modes of Work Intake {.h5}

Not all planned work will reach `Ready for Development` by the time a milestone starts — issues will continue to trickle in as they clear design and refinement. We therefore operate in two modes during a milestone:

1. **Assigned at kickoff** — Issues that are `Ready for Development` when the milestone starts. Engineers review these ahead of the kickoff and self-assign as DRI based on interest, capacity, and complexity.
   <!-- markdownlint-disable-next-line MD051 : the anchor is valid; lint miscomputes it because of the {.h5} heading attribute -->
1. **Kanban pull during the milestone** — Priority issues that reach `Ready for Development` after the milestone starts. The [work queue boards](#work-queue-boards) (also linked from the milestone planning issue) act as queues for this work. Engineers are expected to monitor those boards and pick up newly-ready issues in priority order (top to bottom) as their capacity allows, before pulling from the general backlog.

### Work Queue Boards {.h5}

We centralize milestone execution around two boards that group the tracks in the milestone planning issue, following the [cross-functional prioritization](/handbook/product/product-processes/cross-functional-prioritization/) components. Issues on these boards are ranked top-to-bottom by priority — pick in order.

1. [Growth - Feature Work](https://gitlab.com/groups/gitlab-org/-/boards/11511990) - Driving First Orders feature work (`type::feature`). PM ranks this board.
1. [Growth - Product Foundations](https://gitlab.com/groups/gitlab-org/-/boards/11512114?or%5Blabel_name%5D%5B%5D=type%3A%3Amaintenance&or%5Blabel_name%5D%5B%5D=type%3A%3Abug&or%5Blabel_name%5D%5B%5D=Category%3AEngineering%20Excellence&or%5Blabel_name%5D%5B%5D=Engineering%20Time&label_name[]=section%3A%3Agrowth&milestone_title=Started) - bugs (`type::bug`), tech debt (`type::maintenance`), and [Engineering Time](/handbook/engineering/#engineering-initiatives) / Engineering Excellence work. EM and Staff+ engineers rank this board, using [bug prioritization](/handbook/engineering/infrastructure-platforms/developer-experience/bug-prioritization/) and [severity SLOs](/handbook/product-development/how-we-work/issue-triage/#severity-slos) for bugs.

## Milestone Closure Phase

- Bot summarizes outcomes, generates velocity metrics (cycle time, completion rate etc), and auto-forwards incomplete work to next milestone with efficiency analysis
- Bot manages the spill over by adding a milestone missed label to the issues still open and move them into next milestone
- Bot closes the milestone

## Initiative Counterparts

Growth staffs work from one shared pool, so engineers are not standing members of a small group with a fixed Product Manager and Product Designer. To keep the benefit of stable counterparts, every initiative gets a named Product, UX, and Engineering counterpart when it enters Problem Validation. An initiative is any piece of roadmap work big enough to have its own epic. Child epics and issues under it share the same counterparts. All three stay with the initiative until it ships. The counterparts are the epic's assignees, so anyone working on the initiative knows who to tag. Initiatives that start past Problem Validation, such as an issue promoted to an epic or one already in progress, get counterparts the same way when they are created or picked up.

- The Engineering counterpart takes on the Technical Lead responsibilities described in [Product Development Roles and Responsibilities](/handbook/product-development/how-we-work/roles-and-responsibilities/). They help shape the problem, the solution, and the breakdown of the initiative alongside the Product Manager and Product Designer, from the start.
- Not every initiative needs an [Engineering DRI](/handbook/engineering/development/growth/engineering_dri/). An initiative needs one when it is likely to span more than one milestone, needs more than one engineer, depends on another team, or has a committed date. The Engineering counterpart usually takes the role. Other initiatives have only a counterpart. The counterparts decide this at Problem Validation and note it on the epic. At the same time, they check whether the initiative needs a Staff+ engineer, and in which role.
- When an initiative enters Problem Validation, the Product Manager asks for an Engineering counterpart in a comment on its epic that mentions `@gitlab-org/growth/engineers`, and can boost it in `#sd_growth_engineering`. Engineers volunteer by replying on the epic. The call stays open for 2 working days, so engineers in every time zone and those back from time off can respond. Replying first does not give priority.
- If more than one engineer volunteers, the volunteers agree among themselves based on capacity, existing context, and growth opportunity, favoring someone who has not been a counterpart recently. Other volunteers are welcome to stay involved as reviewers.
- The Engineering Manager steps in if nobody volunteers or the volunteers have not settled it when the call closes. They bring the wider view, such as capacity across the roadmap and each engineer's development goals.
- The Engineering Manager can also change a settled choice when needed. They note the change on the epic. Reasons that involve an individual engineer stay between the Engineering Manager and that engineer.
- The three counterparts shape the problem and the solution together, and each leads in their area: the Product Manager on the problem and its priority, the Product Designer on the user experience, and the Engineering counterpart on feasibility and the technical approach. Because developers are GitLab's primary users, the Engineering counterpart also brings that user's perspective, in the spirit of [Dogfooding](/handbook/engineering/development/principles/#dogfooding). The Product Manager remains the DRI for overall [prioritization](/handbook/product/product-processes/#working-with-your-group).
- Include all three counterparts in any Slack thread, document, or meeting about the initiative, and prefer [public channels](/handbook/communication/#use-public-channels) over direct messages. [Slack is not for documenting decisions](/handbook/communication/#slack), so a decision made outside GitLab is not final until it is recorded in the epic description, which is the [single source of truth](/handbook/company/culture/all-remote/handbook-first/) for the initiative.
- Aim for an engineer to be Engineering counterpart on no more than two active initiatives at a time. If a new initiative can't get a counterpart without going past that, treat it as a prioritization question for the Product Manager and Engineering Manager, not a reason to stretch someone further. Before time off of more than a few days, the counterpart names a backup on the epic. If a counterpart rolls off, a new one is found the same way and the handoff is noted on the epic.
- Counterparts reply to questions on the epic within 24 hours on working days, the same as In-Design feedback, so the initiative keeps moving.

## Work Progression Guidelines

### Problem Validation {.h5}

- Product Manager validates that the problem is clearly defined, worth solving, and free of blockers
- The Engineering counterpart reviews the problem and adds an early read on technical feasibility and rough effort size, which also informs the Ease score in [ICE](/handbook/product/groups/growth/#growth-ideation-and-prioritization)
- Once the counterparts agree, the Product Manager moves the status of the Epic/Issue to `Ready for Design`

### In-Design {.h5}

- Product Designer creates an Issue under the Epic to create necessary Design
- Designer iterates on designs and gathers early feedback:
  - Designer tags the Engineering counterpart, plus 1-2 other engineers at random for a broader view. Rotating the random picks keeps those feedback requests distributed evenly across the team.
  - Ideally, engineers provide feedback within 24 hours, on working days.
- Designer refines designs based on discussion
- When the scope is clear, the discussions have been addressed, and the Engineering counterpart has confirmed technical feasibility, Designer/PM moves the Issue to `Planning Breakdown` status
- If there is no Design Issue, Product Managers creates a bare minimal implementation Issues using [Experiment Implementation](https://gitlab.com/gitlab-org/gitlab/-/Issues/new?description_template=Experiment%20Implementation) or [Implementation](https://gitlab.com/gitlab-org/gitlab/-/Issues/new?description_template=Implementation) and proceed to `Planning Breakdown` status

### Small UI changes drafted by engineers {.h5}

For small changes where the design answer is already clear from an existing pattern, an engineer can draft the UI in the MR instead of waiting for a design issue. This complements design rather than replacing it.

- **When it fits:** the change reuses an existing [Pajamas](https://design.gitlab.com/) component or a pattern we've already shipped, such as the shared upgrade promotion, and the placement, copy and behavior follow from that pattern.
- **When it doesn't:** exploratory or net-new work, new patterns, or changes to a flow or journey. These go through In-Design.
- **Agree first:** the Product Designer confirms on the issue that the change fits before the engineer starts, and the Product Manager is looped in there.
- **Draft and review in the MR:** the engineer adds screenshots and copy to the MR and asks the Product Designer to review. The designer approves before merge.
- **Escalate when needed:** if the designer decides it needs more design work, the issue moves back to In-Design.

### Refinement {.h5}

Despite the name, refinement is a planning-breakdown and engineering-feasibility step — not just weight voting. It's where the team works through *how* the Issue would actually be built: the technical approach, dependencies, risks, and whether the scope is right. See [Team Participation in Refinement](#team-participation-in-refinement) for what that looks like in practice. The weight estimate is an *output* of that analysis, not the point of it.

- Issues are moved from the `Planning Breakdown` status to the `Refinement` status automatically by the triage bot in order of priority (from top to bottom). An Issue qualifies for automatic refinement if it either has the `Next Up` label or is assigned a current or future milestone (an active milestone whose due date is today or later). Both pools compete for the same limited refinement slots: `Next Up` Issues fill slots first, then milestone-assigned Issues backfill any remaining slots, in priority order. The bot will only move Issues to refinement if there is room in refinement column, meaning there is less Issues than maximum limit for this column. This is first chance for PMs to prioritize Issues by moving them higher in the `planning breakdown` column. After the Issue is moved to refinement, a dedicated `refinement thread` is created, which acts as a place for discussion and weight estimation.
  - When the refinement thread is created, the bot tags a rotating cohort of 3 available growth engineers (out-of-office engineers are skipped) rather than the whole engineering group. Being tagged means you are on the refinement cohort for that Issue, and the expectation is that tagged engineers provide their weight estimate and any feedback within 48 hours at most, ideally within 24.
  - 💡 Hint: In rare case when an Issue has to be expedited, it's possible to move it to refinement manually by setting the Issue's status to `Refinement`. This will invoke a reaction from triage bot, which will add `refinement thread` for such Issue instantly so the refinement can proceed the same way as with automated path.
- During refinement the team ensures that the Issue is well described and requirements are clear. They can use the `refinement thread` to discuss but they should make sure that any changes and decisions made there are also reflected in Issue's description. Once a refining engineer is comfortable with the way the Issue is described, they set the weight directly on the Issue based on our [guidelines](#estimation-guidelines) and should add a short comment justifying the estimate. The justifying comment should call out the key factors driving your estimate (complexity, unknowns, code footprint, dependencies) — a number alone gives the team no signal. If you have concerns about feasibility or scope, start a discussion in the thread; reaching a shared understanding matters more than the raw number.
  - 💡 Hint: You can also try the [Growth Refinement Review](https://gitlab.com/gitlab-org/growth/ai/growth-refinement-review) AI skill to help with refinement.
  <!-- markdownlint-disable-next-line MD051 : the anchor is valid; lint miscomputes it because of the {.h5} heading attribute -->
- If an Issue would require a weight above `5` (i.e. `5+`), it likely needs to be broken down into smaller Issues rather than given a weight. React to the `refinement thread` with 🚀 to flag it, and — with bias for action — break it into smaller Issues and move those through refinement, looping in the Issue author and any other stakeholders as needed rather than waiting for someone else to do the breakdown. To signal that the Issue should not be promoted to `Ready for Development` while a blocking concern stands, add a ❌ reaction to the `refinement thread` (see the hint in the [Development Phase](#development-phase) section below).

> ⚠️ Once design and refinement are complete, the planned design, functionality, and UX approach should be treated as stable. Changes proposed during development or review are expensive and disruptive. Use the design and refinement phases to get as confident as possible in the implementation plan before the development phase begins.

### Development Phase {.h5}

We develop agent-first. See [Growth Engineering](/handbook/engineering/development/growth/) for how we work with agents and how roles are changing.

- Once the weight is set and refinement is complete (and the Issue does not need splitting), the engineer moves the Issue to the `Ready for Development` status.
  - 💡 Hint: If there is some problem with the Issue and it shouldn't be moved forward, add a ❌ reaction to the `refinement thread` as a visual signal that it must not be promoted to `Ready for Development` until the problem is resolved. Whoever adds it is also responsible for removing it once the problem is gone.
- Prioritization of ready work happens through milestone assignment: PMs signal that an Issue is scheduled by setting its milestone. There is no separate scheduling status — the milestone acts as the scheduling signal.
- Engineers pick the Issue from `Ready for Development` and move the status to `In Dev`. If the Issue is not already scheduled to a milestone, the triage bot assigns the current milestone.
- Once the MR associated with the Issue reaches to review stage, the status of the Issue is changed to `In Review`
- Once the MR is merged and MR changes is deployed to production, the status of the Issue is changed to `Verification`
- If an Issue is moved to any post-refinement status (`Ready for development`, `In dev`, `In review`, `Verification`, `Blocked`, or `Complete`) while its weight is missing, the triage bot pings the person who moved it to assign a weight according to the [estimation guidelines](#estimation-guidelines).

### Verification {.h5}

- The Engineering DRI determines the appropriate verification level - either mentioning the PM and closing for straightforward completions, or requesting formal PM verification for complex changes.
- AI agents play a central role in code verification: they perform initial code review, generate and run tests, and help verify changes after deployment. Engineers remain accountable for design, quality, security, and reliability.

## Estimation Guidelines

[The development estimation is the time spent in the `In dev` status until the Issue is moved to `Complete`, key factor is the review cycle that is uncertain with pipeline failures and reviewer availability]

| Weight | Usual Timeline | Description                                                                                                                                                                                                                                                                                      |
| ------ | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1      | < 1 week            | The simplest possible change. We are confident there will be no side effects.                                                                                                                                                                                                                    |
| 2      | 1-2 weeks         | A simple change (minimal code changes), where we understand all of the requirements.                                                                                                                                                                                                             |
| 3      | 2-3 weeks            | A simple change, but the code footprint is bigger (e.g. lots of different files, or tests affected). The requirements are clear.                                                                                                                                                                 |
| 5      | 3-4 weeks          | A more complex change that will impact multiple areas of the codebase, there may also be some refactoring involved. Requirements are understood but you feel there are likely to be some gaps along the way.                                                                                     |
| 5+     | 4 weeks+            | A significant change that may have dependencies (other teams or third-parties) and we likely still don't understand all of the requirements. It's unlikely we would commit to this in a milestone, and the preference would be to further clarify requirements and/or break into smaller Issues. |

In planning and estimation, we value [velocity over predictability](/handbook/engineering/development/principles/#velocity). The main goal of our planning and estimation is to focus on the MVC, uncover blind spots, and help us achieve a baseline level of predictability without over optimizing. We aim for 70% predictability instead of 90%. We believe that optimizing for velocity (merge request rate) enables our Growth teams to achieve a [weekly experimentation cadence](/handbook/product/groups/growth/#weekly-growth-meeting).

- If an Issue has many unknowns where it's unclear if it's a 1 or a 5, we will be cautious and estimate high (5).
- If an Issue has many unknowns, we can break it into two Issues. The first Issue is for research, also referred to as a [Spike](<https://en.wikipedia.org/wiki/Spike_(software_development)>), where we de-risk the unknowns and explore potential solutions. The second Issue is for the implementation.
- If an initial estimate is incorrect and needs to be adjusted, we revise the estimate immediately and inform the Product Manager. The Product Manager and team will decide if a milestone commitment needs to be adjusted.

## Team Participation in Refinement

<!-- markdownlint-disable-next-line MD051 : the anchor is valid; lint miscomputes it because of the {.h5} heading attribute -->
Operating asynchronously means refinement can't rely on scheduled meetings where everyone shows up at the same time. Instead, the team should adopt a continuous refinement mindset where engineers regularly check the [growth Epic board](https://gitlab.com/groups/gitlab-org/-/epic_boards/2079888) and the [work queue boards](#work-queue-boards) for items in refinement status. When an Epic appears in the `Refinement` status, engineers should review it, ask clarifying questions, evaluate technical feasibility, and provide feedback on the proposed direction. The epic's [Engineering counterpart](#initiative-counterparts) leads this and is usually the Engineering DRI. Other engineers who build interest and context during refinement are encouraged to join as reviewers or pick up implementation Issues. This isn't a passive activity - the goal is to surface concerns, suggest alternatives, ensure the Epic is well-understood, and help with the breakdown and implementation.

<!-- markdownlint-disable-next-line MD051 : the anchor is valid; lint miscomputes it because of the {.h5} heading attribute -->
Similarly, the [work queue boards](#work-queue-boards) should be monitored for Issues in the `Refinement` and `Ready for Development` statuses. Issues in refinement need weight estimates and technical feedback. Issues in ready for development are immediately available for pickup. By regularly scanning these columns, engineers maintain awareness of upcoming work, can identify Issues that align with their expertise or interests, and keep the pipeline moving.

Currently, the team should prioritize any work labeled with ~"Growth::Driving First Orders". These represent high-priority items that need immediate attention.

## Issue sequencing

In order to convey Issue implementation order and blocking concepts, we leverage the [blocking Issue linking feature](https://docs.gitlab.com/ee/user/project/Issues/related_Issues.html#blocking-Issues).

More on the discussion can be seen in https://gitlab.com/gitlab-org/growth/team-tasks/-/Issues/752.

## Labelling Issues & Epics

We use workflow boards to track Issue progress throughout a milestone. Workflow boards should be viewed at the highest group level for visibility into all nested projects in a group.

The Growth stage uses the `~"devops::growth"` label and the following groups for tracking merge request rate and ownership of Issues and merge requests. Growth operates as one team, so the group labels are kept for tracking and reporting and do not represent separate teams.

| Name          | Label                   | gitlab-org                                                                                                                          | All Groups                                                                                                                                         |
| ------------- | ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Growth        | `~"devops::growth"`     | [Growth Workflow](https://gitlab.com/groups/gitlab-org/-/boards/11511990)                                                            | [-](https://gitlab.com/dashboard/Issues?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=devops%3A%3Agrowth)                                     |
| Acquisition   | `~"group::acquisition"` | [Acquisition Workflow](https://gitlab.com/groups/gitlab-org/-/boards/11511990)                                                       | [-](https://gitlab.com/dashboard/Issues?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=devops%3A%3Agrowth&label_name[]=group%3A%3Aacquisition) |
| Activation    | `~"group::activation"`  | [Activation Workflow](https://gitlab.com/groups/gitlab-org/-/boards/11511990)                                                        | [-](https://gitlab.com/dashboard/Issues?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=devops%3A%3Agrowth&label_name[]=group%3A%3Aactivation)  |
| Engagement    | `~"group::engagement"`  | [Engagement Workflow](https://gitlab.com/groups/gitlab-org/-/boards/11511990)                                                        | [-](https://gitlab.com/dashboard/Issues?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=devops%3A%3Agrowth&label_name[]=group%3A%3Aengagement)  |
| Experiments   | `~"experiment-rollout"` | [Experiment tracking](https://gitlab.com/groups/gitlab-org/-/boards/1352542)                                                        | [-](https://gitlab.com/dashboard/Issues?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=experiment-rollout)                                     |
| Feature Flags | `~"feature flag"`       | [Feature flags](https://gitlab.com/groups/gitlab-org/-/boards/1725470?&label_name[]=devops%3A%3Agrowth&label_name[]=feature%20flag) |                                                                                                                                                    |

Growth teams work across the GitLab codebase on multiple groups and projects including:

- The [gitlab.com/gitlab-org](https://gitlab.com/gitlab-org/) group
- [gitlab](https://gitlab.com/gitlab-org/gitlab)
- [GLEX](https://gitlab.com/gitlab-org/ruby/gems/gitlab-experiment)
- [customers-gitlab-com](https://gitlab.com/gitlab-org/customers-gitlab-com)
- The [gitlab.com/gitlab-com](https://gitlab.com/gitlab-com/) group
- [about.gitlab.com](https://gitlab.com/gitlab-com/marketing/digital-experience/about-gitlab-com)

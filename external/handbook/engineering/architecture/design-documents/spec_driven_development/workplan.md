---
title: "Workplan"
description: "Design for the Workplan, the Markdown artifact on a work item that captures the How of the work and is consumed by downstream agents."
status: ongoing
maturity: mature
creation-date: "2026-04-16"
authors: [ "@fredericcaplette", "@vanessaotto" ]
owning-stage: "~devops::plan"
toc_hide: true
---

Read more about SDD in [Spec-Driven Development](_index.md).

**Maturity: Mature**

## Summary

The Workplan is a Markdown document attached to a work item. It is the core artifact of the SDD flow: shaped by humans and agents, then consumed downstream by Duo Developer or any other agent.

The work item description (the spec) captures the Why and the What. The Workplan captures only the How. Changes to the Why or What belong in the description, and the Workplan follows from it. Updating the generation prompt so the Workplan focuses on the How is tracked in [issue 630891](https://gitlab.com/gitlab-org/gitlab/-/work_items/630891).

Epic: [WS-2: Crafting the user journey of spec to code](https://gitlab.com/groups/gitlab-org/-/work_items/22703)

User documentation: [Workplan](https://docs.gitlab.com/user/work_items/workplan/)

## Naming

The plan is named **Workplan**, written as one word. The parent widget is named **Implementation**. `AgentPlan` is the legacy code name and still appears in the backend and in GraphQL. Aligning the backend naming, including API compatibility, the database table, and object storage paths, is tracked in [issue 630474](https://gitlab.com/gitlab-org/gitlab/-/work_items/630474).

## Data model

Workplans are stored in a separate table, `work_item_agent_plans`, joined to the work item by `work_item_id`. The issues table is too large to extend directly. The Workplan content and the readiness score feedback can be stored in object storage, so reading them can cost a network round-trip. Each field has its own stored payload and its own pointer column, so checking whether a Workplan has content reads the `content_file` column instead of object storage ([merge request 251354](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/251354)).

The table also stores whether AI planning is enabled for the work item (`ai_planning_enabled`) and the readiness score.

## API surface

The Workplan is exposed through the `WorkItemWidgetAgentPlan` GraphQL widget type. Main fields:

| Field | Description |
| ----- | ----------- |
| `aiPlanningEnabled` | Whether AI planning is turned on for the work item. |
| `content`, `contentHtml` | The Workplan Markdown and its rendered HTML. Resolvable for only one work item per request. |
| `hasContent` | Whether the Workplan has content. Read from a database column, so it can be requested for every work item in a list. |
| `updatedAt` | When the Workplan record was last updated. Also changes when the readiness score, its feedback, or the AI planning setting changes. Null when the Workplan has no content ([merge request 262844](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/262844)). |
| `generationStatus` | Status of the most recent `workplan/v1` flow: `NOT_STARTED`, `GENERATING`, `NEEDS_INPUT`, `COMPLETED`, `CANCELED`, or `FAILED`. |
| `latestWorkflowId` | Experimental. The global ID of the most recent `workplan/v1` workflow. Null when there is no run or the user lacks `read_duo_workflow`. Resolvable for only one work item per request ([merge request 267094](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267094)). |
| `questions`, `openQuestionsCount` | Flow-note threads across all workplan runs, ordered oldest first, with answered state and open count based on thread resolution. Resolvable for only one work item per request. See [question navigation and its current limitations](human-in-the-loop.md#question-navigation). |
| `readinessScore`, `readinessScoreFeedback`, `readinessScoreFeedbackHtml` | The readiness score, its Markdown explanation, and rendered HTML. Feedback is resolvable for only one work item per request and is fetched when the readiness drawer opens. |

The async flow is started and resumed with the `WorkItemGenerateWorkplan` and `WorkItemResumeWorkplan` mutations. See [Async workplan flow](workplan-flow.md).

The Workplan is also readable and writable through the MCP work item tools, so external agents and tools can use it. `get_work_item` returns the plan content, or null when there is no plan, with the same tier, `workplan` feature flag, and work item type gating. The list tools don't return plan content ([merge request 262475](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/262475)). The work items REST API has an `agent_plan` feature for the content, readiness score, and feedback, behind the `work_item_rest_api` feature flag ([merge request 259712](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259712)).

## Widget

The Implementation widget is hidden by default. A user turns on AI planning for a work item by selecting **Plan**, a split button that is the first work item header action. Its dropdown offers **Create workplan manually**, which turns on planning without starting generation and opens the Workplan editor. It stays available when **Plan** is disabled ([merge request 264753](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264753)). Users who can't start a workplan flow see neither **Plan** nor its dropdown ([merge request 271330](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271330)). The dropdown also offers **Implement**, listed last, which starts Duo Developer without a Workplan and does not turn on planning. When the Developer flow can't run, **Implement** is disabled with a popover that explains why ([merge request 264754](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264754), [merge request 266949](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266949)). After planning is turned on, the widget shows:

- The Workplan status: not yet created, reviewing the work item, generating, awaiting input, ready for review, canceled, or failed.
- [Readiness](readiness.md): the readiness level after a score exists, or the evaluation status while there is none.
- Open-question count and navigation while the flow awaits input.
- Actions to view, edit, regenerate, and delete the Workplan, and to **Implement** it.

**View** is a split button. Its dropdown offers **Regenerate** to users who can update the work item. **Regenerate** is hidden on closed work items and while the Workplan is being edited, and it is disabled with the availability popover when generation can't run ([merge request 268677](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268677)).

When generation fails, the widget offers **Try again** and **Create manually**, so a user can still write the Workplan by hand. A canceled generation uses a neutral status color instead of the error color ([merge request 266500](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266500)).

Starting or resuming a flow opens its session in the Duo drawer. This includes **Plan**, **Generate**, **Regenerate**, **Try again**, and **Continue**. While a session starts or resumes, the action that triggered it is hidden and the widget shows a **Preparing...** placeholder instead of a loading button ([merge request 269975](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269975)). While the flow awaits input, the widget stops polling, and polls again after **Continue** ([merge request 267874](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267874)). The generated Workplan opens only when requested, so completing a background run does not interrupt the user. An icon-only **View session** button next to the Workplan status opens the latest workplan session in the Duo drawer, and selecting it again closes the drawer. It shows while the flow reviews the work item or generates the Workplan, and after a first run fails before a Workplan exists. It is hidden while the flow awaits input, and when the user can't read the session ([merge request 267096](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267096)).

The Workplan opens in a side panel. The widget, its polling, and its subscription use `hasContent` to decide what to show, and the Workplan content is fetched only while the panel is open. The panel shows a skeleton while the content loads ([merge request 266958](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266958)). The panel header shows when the Workplan was last updated ([merge request 269522](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269522)). Adding, updating, or removing a Workplan adds a system note to the work item. The note is hidden from users who can't see the Workplan ([merge request 269589](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269589)). A user can also create a Workplan manually, optionally from a template. Workplan templates are description templates with filenames that end in `.plan`.

Showing the Implementation widget only when a user starts the AI-driven flow was decided in [issue 605174](https://gitlab.com/gitlab-org/gitlab/-/work_items/605174). After planning is turned on, it cannot be turned off.

Every workplan session also turns on AI planning, whatever started the run, for example a Software Factory status trigger or a mention. An `on_session_created` hook on the flow sets it, so a run that asks a question before it writes a plan still shows the widget, its questions, and **Continue** ([merge request 272994](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/272994)).

Writing Workplan content or a readiness score also turns on AI planning, from any caller, including the MCP work item tools and the REST and GraphQL APIs. Creating a work item through the MCP `create_work_item` tool without plan content doesn't turn it on ([merge request 273516](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/273516)).

On closed work items, the widget and **Plan** are hidden when no Workplan exists, for users who can update the work item. Users who can't update it still see the read-only widget. When a Workplan exists, **Continue**, **Regenerate workplan**, and **Implement** are hidden, while viewing, editing, and deleting the Workplan stay available ([merge request 264899](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264899)).

## Generation

**Plan** starts the async `workplan/v1` flow, which refines the work item, asks clarifying questions when needed, and writes the Workplan. See [Async workplan flow](workplan-flow.md) and [Human in the loop](human-in-the-loop.md).

## Permissions and feature gating

1. **Licensed feature**: The Workplan is available in the Premium and Ultimate tiers and reuses the `ai_workflows` licensed feature.
1. **Work item types**: Issues and tasks, including issues with child tasks.
1. **User permissions**: Seeing the Workplan requires `read_work_item_agent_plan`. It is granted to Planner, Reporter, and above, not to Guests or auditors, and is prevented when the user can't read internal notes, because the plan can contain their content. Workplan system notes follow the same check. Editing the Workplan and turning on AI planning check `update_work_item` together with it, so a Guest author or assignee can't change the plan. Generating and resuming check `generate_work_item_agent_plan`, granted to Developer and above, together with `update_work_item` ([merge request 259719](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259719), [issue 634208](https://gitlab.com/gitlab-org/gitlab/-/work_items/634208), [issue 627951](https://gitlab.com/gitlab-org/gitlab/-/work_items/627951)). Generation also passes through the CI flow permission, `create_duo_workflow_for_ci`, which currently requires Developer or above. The frontend reads `generateWorkItemAgentPlan` from the work item `userPermissions` ([merge request 278820](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/278820)). When it is false, which also covers Developers without a GitLab Duo seat because it is prevented without `create_duo_workflow_for_ci`, **Plan**, **Generate**, **Try again**, **Regenerate**, and **Create manually** are hidden, and the handlers refuse to start a run ([merge request 271330](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271330), [merge request 271359](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271359)). **Continue** is hidden too, and the widget says that someone who can start GitLab Duo flows can continue the run ([merge request 273601](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/273601)).
1. **Duo availability**: Generating a Workplan requires the Duo Agent Platform and the `workplan/v1` foundational flow to be available. When workplan generation is unavailable, **Plan** and the widget's **Generate**, **Continue**, **Try again**, and **Regenerate workplan** actions are disabled with a popover that explains why. Manual actions stay available ([issue 629825](https://gitlab.com/gitlab-org/gitlab/-/work_items/629825), [merge request 262899](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/262899)). The Generate Workplan flow is a beta flow, so generating also requires beta and experimental features to be turned on for the group, or for the instance on GitLab Self-Managed ([merge request 276745](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/276745), [merge request 276829](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/276829)).
1. **GitLab Credits**: **Plan**, **Generate**, **Try again**, **Continue**, and **Regenerate** stay enabled and check GitLab Credits when selected. Without credits, a credits alert appears in the work item body and gets focus, and no session starts ([merge request 273702](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/273702)). Whether this check should apply while the beta flow doesn't consume credits is still open.

Open follow-ups:

- [Add a `hasAgentPlan` type policy once the `widgets` field is retired](https://gitlab.com/gitlab-org/gitlab/-/work_items/623135)

## Decisions

| Date | Decision | Who |
| ---- | -------- | --- |
| 2026-03-30 | The plan is **not a standalone entity**. It is a widget on the work item. | Workshop |
| 2026-03-31 | Output format is **Markdown**, shaped by work item templates. | @fredericcaplette |
| 2026-04-09 | Use **sync Duo Chat** for AI interactions on the work item. Superseded by the [async workplan flow](workplan-flow.md). | @vanessaotto, @fredericcaplette |
| 2026-04-09 | **Markdown over YAML** for simplicity and human readability. | @fredericcaplette, @vanessaotto, @timzallmann |
| 2026-04-09 | Named **"Agent plan"** for the first iteration. Superseded by **Workplan**. | @izzychu, @fredericcaplette |
| 2026-04-16 | Stored in a **separate table** joined to the work item (issues table too large to extend). | @fredericcaplette |
| 2026-04-16 | AI Gateway will **expand the existing work item tool** (not create a new tool) to read and write the plan. | @fredericcaplette |
| 2026-04-16 | Content is stored and served as **raw Markdown**. No structured schema or YAML front matter. | @fredericcaplette |
| 2026-09-09 | The widget appears only after a user turns on AI planning for the work item. | WS-2 |
| 2026-09-22 | The plan is named **Workplan**, written as one word. The parent widget is named **Implementation**. | @nickbrandt, @brendan777 |

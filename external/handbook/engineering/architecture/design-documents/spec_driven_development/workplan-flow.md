---
title: "Async workplan flow"
description: "Design for the async workplan flow, the Duo Agent Platform flow that refines a work item and generates its Workplan in the background."
status: ongoing
maturity: still defining
creation-date: "2026-09-29"
authors: [ "@vanessaotto" ]
owning-stage: "~devops::plan"
toc_hide: true
---

Read more about SDD in [Spec-Driven Development](_index.md).

**Maturity: Still defining**

## Summary

The async workplan flow refines a work item and generates its [Workplan](workplan.md) in the background, without Duo Chat. It replaces the earlier plan for an interactive builder, a Duo Chat and live preview UI for iterating on a plan. Instead of one user shaping one plan in a chat session, a user can start several flows in parallel, leave the page, and come back when a flow needs input. Collaboration happens in the work item discussions. See [Human in the loop](human-in-the-loop.md).

Epic: [WS-3: Crafting the Workplan](https://gitlab.com/groups/gitlab-org/-/work_items/22702). The initial [work plan refinement loop](https://gitlab.com/gitlab-org/gitlab/-/work_items/605157) is complete; follow-ups continue in the workstream.

## Requirements

1. **Agents make their own suggestions.** When a question comes up, the flow does not stop at the first unknown. It lists its questions, gives options for each, and states its recommendation. This supports both users who trust the agent's recommendations and users who want to review and iterate before handoff.
1. **Notifications are mandatory.** When the flow needs input, the user must be notified.
1. **Research happens upfront.** The Workplan contains as much research as possible, so cheaper models can implement it and humans can review it accurately.
1. **Parallel work is considered.** If tasks should be done by different sub-agents, the Workplan says so.

## Flow

```mermaid
sequenceDiagram
    actor User
    participant WI as Work item
    participant Rails as GitLab Rails
    participant DAP as Duo Agent Platform (workplan/v1)

    User->>WI: Select Plan
    WI->>Rails: WorkItemGenerateWorkplan
    Rails->>DAP: Create and start workflow (CI or Workhorse)
    DAP->>WI: Read work item, comments, and project
    alt Decision needed
        DAP->>WI: Post clarifying question and mention user
        DAP-->>Rails: Status input_required (NEEDS_INPUT)
        User->>WI: Reply to question
        User->>WI: Select Continue
        WI->>Rails: WorkItemResumeWorkplan
        Rails->>DAP: Resume with eligible replies or best-assumptions instruction
    else More context needed
        DAP->>WI: Ask user to expand the description
        DAP-->>Rails: Pause at context_gate
        User->>WI: Update description and select Continue
        WI->>Rails: WorkItemResumeWorkplan
        Rails->>DAP: Resume research with the original goal
    end
    DAP->>WI: Write Workplan
    opt Readiness scoring available
        DAP->>WI: Read plan and context, write score and feedback
    end
    DAP-->>Rails: Status COMPLETED
```

1. A user selects **Plan**. The frontend calls the `WorkItemGenerateWorkplan` mutation.
1. `Ai::DuoWorkflows::GenerateWorkplanService` starts the `workplan/v1` foundational flow for the work item's project. The flow runs through the Duo Agent Platform, in CI or on Workhorse (see [Runtime](#runtime)). The goal only names the target work item. The flow's system prompt in AI Gateway defines the plan format, how to handle ambiguity, and when to ask questions.
1. Research gathers requirements, comments, and repository context through GitLab API tools, then passes its findings to the planner. Either stage can post a clarifying question, mention the user, and pause in the `input_required` state.
1. For clarifying questions, a user replies and selects **Continue**. The frontend calls `WorkItemResumeWorkplan`, which forwards eligible replies from users with the Developer role or above. Only flow notes with question payloads are included as questions; progress notes and context requests are excluded. Thread resolution is not required to resume, and unanswered questions do not block it. If there are no eligible replies, the flow is instructed to continue with its best assumptions.
1. If the description lacks enough context to research, either stage routes to `context_gate`. The user expands the description and selects **Continue**. The resume service sends the original goal, so research reads the updated work item instead of treating a missing reply as permission to guess. This is implemented in [merge request 257208](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257208).
1. The planner writes the Workplan and posts a completion comment. When readiness scoring is available, the same flow continues into a [scoring stage](readiness.md#computation) that writes the score and feedback.

The widget shows progress through `generationStatus`: `NOT_STARTED`, `GENERATING`, `NEEDS_INPUT`, `COMPLETED`, `CANCELED`, or `FAILED`. Cancellation is distinct from failure ([merge request 258021](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/258021)). Starting or resuming a run opens its session in the Duo drawer.

Rails picks the flow version per project. When the `dap_software_factory` feature flag is on for the project or its root namespace, the flow runs version 1.3.0. Otherwise it runs 1.1.0 ([flow definition](https://gitlab.com/gitlab-org/gitlab/-/blob/master/ee/app/models/ai/catalog/foundational_flow/workplan/definition.rb)). Version 1.3.0 also turns the Workplan's parallel tracks into child tasks, with blocking links between dependent tracks ([merge request 7807](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7807)). It refuses a split whose tracks form a chain, and keeps the plan as one work item ([merge request 8171](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/8171)).

## Runtime

The flow reads the repository only through GitLab API tools, so `workplan/v1` declares no coding environment and does not need a repository clone. With the `workplan_on_workhorse` feature flag on for the session user, the flow runs on Workhorse without a clone. While the flag is off, it runs in CI with a clone. The flag is off by default and enabled for GitLab team members ([merge request 267832](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267832), [rollout issue 639663](https://gitlab.com/gitlab-org/gitlab/-/work_items/639663)).

- The run's identity and the service account's project membership are decided before either runtime starts, so a Workhorse run no longer fails silently when the flow's service account isn't a project member ([merge request 268477](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268477)).
- A resume follows the runtime of the session owner, so a teammate who selects **Continue** gets the same runtime.
- A second **Continue** click while a resume is in progress is rejected instead of queueing the same reply again.
- Plan quality and API load without a clone are being evaluated in [issue 636936](https://gitlab.com/gitlab-org/gitlab/-/work_items/636936).

## Lifecycle and safety

- **Single flow per work item**: Only one workplan flow in a non-terminal state can exist per work item. An exclusive lease prevents two concurrent requests from both starting a flow.
- **Concurrent flows across work items**: Flows on different work items can run at the same time, so a user can refine several work items in parallel.
- **Permissions**: Generate and resume check `generate_work_item_agent_plan` together with `update_work_item` ([merge request 259719](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259719)). `generate_work_item_agent_plan` is withheld from users who can't `create_duo_workflow_for_ci`, the permission needed to start a flow. So a resume checks the resuming user's own GitLab Duo seat, Duo Agent Platform availability, and the minimum role for running flows, like a start does ([merge request 277349](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/277349)). A resumed turn still runs as the original flow owner.
- **Answer eligibility**: The resume service includes replies only from users with the Developer role or above, the same roles that can resume. It collects eligible replies regardless of thread resolution. This differs from the question counter, which uses thread resolution. Aligning the two is tracked in [issue 631546](https://gitlab.com/gitlab-org/gitlab/-/work_items/631546).
- **Project work items only**: The flow runs in a project context, so group-level work items are not supported.
- **Tool approvals**: Tools the flow uses must be approved in advance, so the flow does not stop for tool approvals. A dedicated workplan tool may be needed to limit which tools are approved.
- **Human input gates**: Research, planning, and context gates use external interaction: the user acts on the work item and resumes explicitly. They are not requests to approve or reject a tool call in the session drawer.
- **Observability**: The flow is instrumented with LangSmith. Tracking events are tracked in [issue 631134](https://gitlab.com/gitlab-org/gitlab/-/work_items/631134). Generation runs use their own workflow source type, `work_item_workplan` (`WORK_ITEM_WORKPLAN` in GraphQL), separate from flow triggers and from the **Implement** handoff, which is tracked with `work_item_plan_to_merge_request` ([merge request 263691](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/263691)). A resume sends its own event, which records the user who selected **Continue** rather than the user who started the run, labeled by whether it sent answers, no answers, or a context request ([merge request 268657](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268657)).

## Open work

- [Make Workplan research a sub-agent the planner delegates to](https://gitlab.com/gitlab-org/gitlab/-/work_items/621869)
- [Hand the open questions to the flow at trigger time](https://gitlab.com/gitlab-org/gitlab/-/work_items/628043)
- [Pass the triggering user in the goal](https://gitlab.com/gitlab-org/gitlab/-/work_items/628042)

## Decisions

| Date | Decision | Who |
| ---- | -------- | --- |
| 2026-09-08 | A paused flow resumes through an explicit **Continue** action and the `WorkItemResumeWorkplan` mutation, not automatically when threads are resolved ([merge request 252945](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/252945)). | @stefanosxan |

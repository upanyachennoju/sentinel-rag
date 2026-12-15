---
title: "Spec-Driven Development (SDD)"
description: "Design document for Spec-Driven Development, a structured planning layer for capturing intent and driving agentic execution on GitLab work items."
status: ongoing
creation-date: "2026-04-16"
authors: [ "@fredericcaplette", "@vanessaotto" ]
coaches: [ "@ntepluhina" ]
dris: [ "@fredericcaplette", "@vanessaotto", "@msaleiko" ]
owning-stage: "~devops::plan"
participating-stages: []
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

Spec-Driven Development (SDD) is about capturing intent and using it to drive agentic work. Today, the context needed to execute work is scattered across issues, comments, design files, code, and people's heads. Agents that act on a work item without structured input produce inconsistent results because they lack the why, how, and what.

**SDD supports human-led and autonomous work.** Our work supports Software Factory while serving a broader set of customer needs. Many customers need substantial human involvement, with people guiding decisions through execution. Software Factory focuses on autonomy, and the Workplan and its supporting features can serve that path too.

The readiness level signals readiness for execution. A future threshold could gate execution and help manage token costs. The decision log is designed to capture human and AI decisions from the work item through execution.

Throughout this design document:

- The **spec** is the work item description. It captures the Why (motivation) and the What (requirements).
- The **Workplan** is a separate artifact on the work item. It captures the How (implementation approach) and is consumed by downstream agents such as Duo Developer.

We build every part of this feature so it works for both agents and humans. SDD is a documentation-centric way of developing, accelerated by agents.

For product context, see the [parent epic](https://gitlab.com/groups/gitlab-org/-/work_items/22445), the [SDD wiki](https://gitlab.com/groups/gitlab-org/plan-stage/sdd/-/wikis/_Home) (GitLab team members only), and the [Workplan user documentation](https://docs.gitlab.com/user/work_items/workplan/).

### Terminology

| Term | Meaning |
| ---- | ------- |
| Spec | The work item description (Why and What). |
| Workplan | The plan artifact that captures the How. Written as one word. |
| Implementation widget | The parent widget on the work item that shows the Workplan status, the readiness level, and the actions to plan and implement. |
| `AgentPlan` | Legacy code name for the Workplan. It still appears in GraphQL types, the database, and backend classes. Aligning the backend naming is tracked in [issue 630474](https://gitlab.com/gitlab-org/gitlab/-/work_items/630474). |
| Readiness | Signals how ready a work item is for agent execution. The UI shows a readiness level of Low, Medium, or High. It is backed by a readiness score from 0 to 100, which the UI does not show. Formerly called confidence in the user interface; the rename is implemented in [merge request 259555](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259555). |

## End-to-end flow

```mermaid
flowchart LR
    subgraph intent["Intent"]
        Chat[Duo Chat] -->|creates| WI[Work item]
        Backlog[Existing work item] --> WI
    end

    subgraph planning["Refinement and planning"]
        Flow["Async workplan flow (workplan/v1)"]
        Questions[Clarifying questions in discussions]
        WP[Workplan]
        Score[Readiness]
        DL[Decision log]
    end

    subgraph implementation["Implementation"]
        DD["Duo Developer (developer/v1)"] -->|opens| MR[Merge request]
    end

    WI -->|user selects Plan| Flow
    Flow -->|pauses and asks| Questions
    Questions -->|user selects Continue with eligible replies| Flow
    Questions -.->|record and resolve decisions when available| DL
    Flow -->|writes| WP
    Flow -->|scores after writing the plan| Score
    WP -->|user selects Implement| DD
    MR -->|linked in Development section| WI
```

1. A user starts from an intent in Duo Chat, or opens an existing work item.
1. The user selects **Plan** on the work item. This turns on AI planning for the work item and starts the async workplan flow in the background. The user can leave the page while the flow runs.
1. The flow refines the work item and researches the project. When a decision is not the agent's to make, the flow posts a clarifying question in the work item discussions, pings the user, and pauses. If the description is too thin to research, it asks the user to expand the description instead.
1. A user answers and resolves question threads, or updates the description after a context request, then selects **Continue**. Question navigation uses thread resolution to track open questions. The resume service includes replies only from users with the Developer role or above; thread resolution is not required to resume. A context-request resume starts research again with the original goal.
1. The flow writes the Workplan, then computes readiness within the same flow when readiness scoring is available. Clarifying questions are recorded as open decisions, and resolving their threads through the work item UI resolves those decisions when the decision log is available. See [Human in the loop](human-in-the-loop.md#relationship-to-the-decision-log).
1. A user reviews the Workplan and selects **Implement**. Duo Developer uses the Workplan as its primary specification and opens a merge request. The merge request is linked in the work item's **Development** section.

## Workstreams

The work is split into workstreams under the [parent epic](https://gitlab.com/groups/gitlab-org/-/work_items/22445). For timing and current status, see the epic and each workstream epic.

| Workstream | Scope | Design |
| ---------- | ----- | ------ |
| [WS-2: Crafting the user journey of spec to code](https://gitlab.com/groups/gitlab-org/-/work_items/22703) | End-to-end user experience: entry points, opt-in AI planning, separation of spec and Workplan, fewer approval steps, execution visibility. | [Workplan](workplan.md) |
| [WS-3: Crafting the Workplan](https://gitlab.com/groups/gitlab-org/-/work_items/22702) | The async, agent-driven workplan generation flow: lifecycle, tool approvals, single-flow enforcement, concurrency, and observability. | [Async workplan flow](workplan-flow.md) |
| [WS-4: HITL and notifications](https://gitlab.com/groups/gitlab-org/-/work_items/22772) | Clarifying questions in work item discussions, answering them, notifications, and resuming the flow. | [Human in the loop](human-in-the-loop.md) |
| [WS-5: Decision log](https://gitlab.com/groups/gitlab-org/-/work_items/21552) | A record of decisions made about a work item, for humans and agents. | [Decision log](decision_log.md) |
| [WS-6: Work item readiness score](https://gitlab.com/groups/gitlab-org/-/work_items/23050) | A readiness level that signals whether a work item is ready for agent execution. | [Readiness](readiness.md) |
| [WS-7: Testing and feedback](https://gitlab.com/groups/gitlab-org/-/work_items/22773) | QA, bug triage and reporting, and dogfooding. | [Testing and feedback](#testing-and-feedback) |

The handoff to Duo Developer is described in [Downstream consumers](downstream_consumers.md).

### Testing and feedback

[WS-7](https://gitlab.com/groups/gitlab-org/-/work_items/22773) uses the [feedback issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/630531) to turn dogfooding findings into work across the other workstreams. Current follow-ups include visibility of implementation progress, behavior on closed work items, and [usage metrics](https://gitlab.com/gitlab-org/gitlab/-/work_items/631308).

Measurement distinguishes reading a Workplan through the API from displaying a saved Workplan in the UI. Saving a plan no longer counts as a backend read ([merge request 257324](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257324)), and a separate event tracks displaying the saved plan ([merge request 258352](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/258352)). Decision-log panel views and decision resolution also have dedicated events. See [Decision log](decision_log.md#observability).

Dogfooding is necessary but not sufficient. Before SDD reaches general availability (GA), it must have a named customer zero, a real customer using it for a real workflow, and design partners with intent to pay who validate that it solves their problem.

### Deferred designs

These designs are not part of the current epic. They are kept for context.

| Design | Status |
| ------ | ------ |
| [Downstream consumers](downstream_consumers.md) | The Duo Developer handoff is in scope. Duo Review validation and merge checks are deferred. |
| [Work item to merge request relationship](wi_mr_relationship.md) | Deferred. |

## Constraints

- No live collaborative chat. Collaboration happens asynchronously through work item comments and threads.
- Workplans are available on issues and tasks.
- Only one workplan flow can run on a work item at a time.
- The backlog refinement loop, which estimates effort to find low-complexity issues in the first place, is out of scope.
- New capabilities follow the modular-services default. See the [Theseus Platform Vision](../theseus_platform_vision/_index.md).

## Decisions

| Date | Decision | Who |
| ---- | -------- | --- |
| 2026-03-30 | The short-lived artifact is a plan on the work item (not standalone, supports all work item types). | Workshop |
| 2026-03-31 | Output is **Markdown** through work item templates. | @fredericcaplette |
| 2026-03-31 | **Approval workflow out of scope** for current phase. | @izzychu, @shekharpatnaik |
| 2026-04-09 | Use **sync Duo Chat** for AI interactions on work items. Superseded by the async workplan flow. | @vanessaotto, @fredericcaplette |
| 2026-04-09 | **Markdown over YAML** for human readability. | @fredericcaplette, @vanessaotto, @timzallmann |
| 2026-08-25 | The parent widget is named **Implementation** ([issue 612831](https://gitlab.com/gitlab-org/gitlab/-/work_items/612831#note_3734387905)). | @nickbrandt |
| 2026-09-08 | A paused workplan flow resumes through an explicit action, not automatically when a thread is resolved ([merge request 252945](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/252945)). | @stefanosxan |
| 2026-09-09 | The Implementation widget appears only after a user turns on AI planning for a work item ([issue 605174](https://gitlab.com/gitlab-org/gitlab/-/work_items/605174)). | WS-2 |
| 2026-09-09 | The decision log is independent of the Workplan and of AI planning ([issue 624791](https://gitlab.com/gitlab-org/gitlab/-/work_items/624791)). | WS-5 |
| 2026-09-15 | The decision log can be offered in the Free tier, but this is not a priority ([issue 628417](https://gitlab.com/gitlab-org/gitlab/-/work_items/628417)). | @gweaver, @nickbrandt |
| 2026-09-22 | The plan is named **Workplan**, written as one word ([issue 612831](https://gitlab.com/gitlab-org/gitlab/-/work_items/612831#note_3886070970)). | @nickbrandt, @brendan777 |
| 2026-09-23 | The **Implement** action runs Duo Developer asynchronously instead of opening Duo Chat ([issue 628801](https://gitlab.com/gitlab-org/gitlab/-/work_items/628801)). | WS-7 |

## Links

- [Parent epic](https://gitlab.com/groups/gitlab-org/-/work_items/22445)
- [Previous parent epic](https://gitlab.com/groups/gitlab-org/-/work_items/21218)
- [SDD wiki](https://gitlab.com/groups/gitlab-org/plan-stage/sdd/-/wikis/_Home) (GitLab team members only)
- [SDD feature flags overview](https://gitlab.com/groups/gitlab-org/plan-stage/sdd/-/wikis/Feature-Flags): setup and rollout details (GitLab team members only).
- [Workplan user documentation](https://docs.gitlab.com/user/work_items/workplan/)
- [Prototype](https://plan-sdd-bdc021.gitlab.io/)
- [Latest walkthrough](https://gitlab.com/groups/gitlab-org/-/work_items/22703#note_3754968901)
- [Feedback issue for async refinement and workplan generation](https://gitlab.com/gitlab-org/gitlab/-/work_items/630531)
- [AI Panel architecture](../ai_panel/_index.md)
- [Duo Agent Platform memory design proposal](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20409). Memory and context injection are designed there instead of in SDD.
- [Workshop notes](https://docs.google.com/document/d/1zFs7ziXNBrY7rYvXhhWZvyavWT-j_DAqNwmxbMMTa4o/edit?tab=t.0)

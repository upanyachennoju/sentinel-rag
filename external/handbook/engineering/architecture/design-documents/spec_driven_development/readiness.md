---
title: "Readiness"
description: "Design for readiness, which signals whether a work item is ready for agent execution."
status: ongoing
maturity: still defining
creation-date: "2026-04-16"
authors: [ "@fredericcaplette" ]
owning-stage: "~devops::plan"
toc_hide: true
---

Read more about SDD in [Spec-Driven Development](_index.md).

**Maturity: Still defining**

## Summary

Readiness communicates how ready a work item is for agent execution. It is a lightweight quality gate before the handoff to Duo Developer. Without it, anyone can start an agent on a poorly scoped work item, which wastes tokens and produces low-quality output, and there is no signal of whether a work item is good enough to hand off.

Readiness applies to the whole work item, not only to the Workplan. It is backed by a numeric readiness score, but the user interface shows only the readiness level, not the number. The rename from confidence is implemented in [merge request 259555](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259555).

Epic: [WS-6: Work item readiness score](https://gitlab.com/groups/gitlab-org/-/work_items/23050)

User documentation: [Readiness](https://docs.gitlab.com/user/work_items/workplan/#readiness)

## Scoring model

The score is a number from 0 to 100. The scoring stage evaluates the saved Workplan against the work item description and comments. Its supervisor coordinates two rounds of three evaluators:

1. A rubric evaluator scores coverage, groundedness, specificity, feasibility and ordering, and completeness. A coverage evaluator maps requirements to plan steps in both directions. A falsifier looks for a wrong premise, wrong target, or success criteria that could pass without solving the problem.
1. Three cross-examiners reassess those findings against each other. The supervisor combines the revised scores and caps the result when a material defect remains plausible or confirmed.

Each round is designed for parallel delegation, with sequential fallback if the execution environment does not support it. An incomplete first round does not produce a score. These scoring caps affect the assessment, not the user's permission to implement.

The supervisor also writes Markdown recommendations, ordered by impact. It lists up to three recommendations and does not invent issues to fill the list. The gate's amendment, when a gate fired, and any finding a cross-examiner confirmed are marked blocking. Blocking items are listed first, non-blocking items are dropped first when trimming to three, and minor cons are skipped. Every scoring run writes feedback, using an empty string when there is no genuine recommendation, so a new score always replaces the previous feedback ([merge request 7554](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7554)). The implementation is in the [workplan scoring configuration](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/main/duo_workflow_service/agent_platform/v1/flows/configs/workplan/1.1.0.yml). Further simplification is tracked in [issue 2913](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/2913).

## Computation

Scoring runs inside the [async workplan flow](workplan-flow.md), after the planner writes the plan, rather than launching a separate workflow. The scoring stage fetches the saved work item and non-system notes, evaluates them, and writes only the score and feedback; it does not rewrite the plan ([merge request 7039](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7039)). A scoring fetch failure ends the scoring stage without turning a successfully written plan into a failed planning run.

The score and feedback are stored with the Workplan and exposed through `readinessScore`, `readinessScoreFeedback`, and `readinessScoreFeedbackHtml`. The AI Gateway work item tool persists both the score and feedback ([merge request 7144](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7144)). When a score is written without feedback, from any caller such as the Duo work item tool, MCP, or GraphQL, the backend clears the stored feedback, so earlier recommendations don't stay next to a new score ([merge request 273517](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/273517)). The MCP work item tools support the score; feedback support remains tracked separately in [issue 627234](https://gitlab.com/gitlab-org/gitlab/-/work_items/627234).

Readiness follows the `workplan` feature flag on the work item's root namespace, in GraphQL and in the REST `agent_plan` feature. Enabling `workplan` only for a subgroup, project, or user does not show the score. The separate `workplan_score` flag was removed ([merge request 268375](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268375), [merge request 271667](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271667)).

## Display

When a numeric score exists, including zero, the Implementation widget shows the readiness indicator.

| Score | Level | Indicator color |
| ----- | ----- | --------------- |
| 0–39 | Low | Error |
| 40–79 | Medium | Warning |
| 80–100 | High | Success |

The indicator bar fills to the score, clamped to 0–100, so a score of 85 does not look the same as 100. The level, color, and label still follow the thresholds above ([merge request 263153](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/263153)).

**Readiness details** opens an overlay drawer titled **Readiness**. The title stays the same for every score state. When feedback exists, the drawer body shows it under a **How to improve readiness** heading, which leaves room for other per-state content ([merge request 263908](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/263908)). When the feedback is empty and loading succeeded, the drawer shows **Ready to implement** with a short explanation ([merge request 267040](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267040)). The drawer fetches rendered feedback with its own query, which is skipped while the drawer is closed and then served from the cache. The feedback is refetched when the score changes or a workplan run finishes, so the drawer shows the latest feedback without a page reload ([merge request 265399](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/265399), [merge request 265706](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/265706)). While feedback loads, the drawer shows a skeleton. If loading fails, it shows an inline error with **Try again**. The readiness explanation is pinned to the drawer footer ([merge request 264391](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264391)). The readiness level stays in the widget. Opening the drawer does not resize the work item or change its URL. Closing it restores focus to the trigger ([merge request 259135](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259135)).

When no score exists, the Readiness segment shows the status from the experimental `readinessScoreStatus` field. It returns `EVALUATING`, `EVALUATED`, `FAILED`, `CANCELED`, or `NOT_EVALUATED`, derived from the score and the latest `workplan/v1` run ([merge request 262079](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/262079)). The segment shows **Evaluating...** while the flow scores, and **Evaluation failed**, **Evaluation canceled**, or **Not evaluated** with a tooltip on how to try again ([merge request 264958](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264958), [issue 642079](https://gitlab.com/gitlab-org/gitlab/-/work_items/642079)).

The field returns `EVALUATING` only after the running flow has written its plan ([merge request 274505](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274505)). After a page reload, the widget therefore shows **Ready for review** and **Implement** while the score is calculated. During a regeneration, Readiness stays hidden until the new plan is saved ([merge request 274908](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274908)). A manual plan edit after a failed or canceled run can still report `FAILED` or `CANCELED` ([issue 640164](https://gitlab.com/gitlab-org/gitlab/-/work_items/640164)).

## Behavior

In this iteration, readiness is advisory. Users can start implementation regardless of the readiness level. This avoids hard approval gates while still signaling when a work item needs more refinement.

Future iterations might add:

- Approval gates for handoff below a threshold, restricted to specific roles.
- Project-level policies, such as automatic handoff above a threshold.
- Score history.
- Criteria configurable by project owners.
- A separate score for how well the merge request matches the Workplan.

## Open questions

- Whether to also score before plan generation. The standalone `readiness_score/v1` flow, its `workItemGenerateReadinessScore` mutation, and the `readiness_score_on_workhorse` flag were removed, so scoring runs only inside `workplan/v1`. The standalone flow can be reintroduced if independent scoring is needed ([merge request 271836](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271836)).
- How the workplan flow acts on the feedback itself. The agreed first step loops the feedback back into the planner for one refinement cycle before a human sees the plan ([issue 3609](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/3609)). The planner applies feedback it can act on (`agent_actionable`), records an assumption in the Workplan for feedback that needs user input (`user_input_required`), and the flow then scores once more. The new flow builds on version 1.3.0 and is exposed as 2.0.0. Surfacing those assumptions is tracked in [issue 3920](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/3920). Pausing the flow when feedback that needs human input remains, and whether a threshold decides it, is tracked in [issue 4009](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/4009).
- Default thresholds for any warning before handoff.
- Whether to store score history or only the current score.

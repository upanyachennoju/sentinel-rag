---
title: "Auto Mode"
status: accepted
creation-date: "2026-07-09"
last-updated: "2026-09-30"
authors: [ "@dbernardi" ]
coach: [ "@viktomas", "@erran" ]
approvers: [ ]
owning-stage: "~devops::ai_powered"
participating-stages: []
toc_hide: true
description: "What Duo auto mode is today, and how it works from the CLI."
---

{{< engineering/design-document-header >}}

This document describes what **auto mode** is today and how it works from the CLI. Sections 1 to 3 describe current behavior. [§4](#4-which-ask-auto-mode-relaxes) records the decided rule for how auto mode treats admin tool rules, which iteration 1 implements. For where auto mode is going, see [§5](#5-where-this-is-heading).

## 1. What auto mode is

Auto mode is a third agent mode in the Duo CLI, alongside `build` and `plan`. Selecting it lets the agent run its tool calls without stopping for per-call approval, when an admin has enabled auto mode and has not restricted the tool.

The problem it addresses: leaving a Duo workflow to run on its own means answering an approval prompt on nearly every tool call. The pre-existing ways to avoid that are coarse: an admin sets a whole privilege group (`run_commands`, `use_git`, and so on) to always-allow for the entire group, or a user starts the CLI with `--dangerously-skip-permissions`, which pre-approves the full tool set for the whole process and cannot be switched off mid-session. Today, auto mode is effectively `--dangerously-skip-permissions` that a user can switch on and off within a session, and that appears only where an admin has enabled it. Tool-level governance over what auto mode may run arrives in iteration 1 (see [§4](#4-which-ask-auto-mode-relaxes)).

Auto mode is **beta** and **off by default**. It appears in the CLI only when both of these requirements are met:

- the `duo_auto_mode` beta feature flag is enabled for the namespace (rollout tracked in [`gitlab` issue 629172](https://gitlab.com/gitlab-org/gitlab/-/issues/629172)), and
- an admin has turned on the cascading **Auto mode** setting (`duo_auto_mode_enabled`) for the group or project in its GitLab Duo settings.

To turn it on and try it, see [Duo CLI auto mode (beta)](/handbook/engineering/ai/ai-clients/developer-clients/duo-cli/auto-mode/). The guide assumes both requirements above are met.

## 2. User experience

For step-by-step usage, see the [Duo CLI auto mode (beta)](/handbook/engineering/ai/ai-clients/developer-clients/duo-cli/auto-mode/) guide. The design choices behind that experience:

- **Per session, not persisted.** Auto mode is selected with `Tab`, like the other agent modes, and does not carry across sessions: a new, resumed, or `/new` session starts in `build` mode.
- **Takes effect on the next prompt.** The CLI re-sends the privilege set each turn (see [§3](#3-how-it-works)), so a mode change applies from the next prompt, not on the keypress.
- **Visibly distinct.** Auto mode renders in yellow with an `&` prefix and pins a notice above the prompt, so a user can always tell it is on.
- **Interactive CLI only.** It is not offered in headless runs or under `--dangerously-skip-permissions`, which already pre-approve the same set, or to IDE clients connecting over ACP.
- **What runs without a prompt.** Relative to `build` mode, which already runs file-write tools without asking, auto mode additionally pre-approves commands, git operations, GitLab writes, MCP tools, and sub-flow starts.
- **What still prompts.** Any call outside the pre-approved set. Admin tool rules narrow that set only where local tool governance is enabled (see [§3](#3-how-it-works)), and there every `ask`, default or explicit, still prompts. Iteration 1 changes this (see [§4](#4-which-ask-auto-mode-relaxes)).

## 3. How it works

Auto mode today is a **client-driven pre-approval, enforced server-side**. There is no separate auto-mode decision engine: it reuses the same privilege pre-approval machinery that `build` and `plan` modes already use, with the full pre-approved privilege set.

1. **Capability advertisement.** When the CLI connects, Rails reports a `duo_auto_mode` capability in its flow metadata (`Ai::FlowsMetadataService`, surfaced through the `aiFlowsMetadata` GraphQL query) when both requirements are met. Only then does the CLI offer `auto` in the mode cycle.
2. **Privilege push.** Selecting `auto` makes the CLI send the full pre-approved privilege set for the workflow, reusing the headless-CLI pre-approved set, through the `updateDuoWorkflowAgentPrivileges` mutation. The CLI re-asserts the set on every turn, which is why a mode change takes effect on the next prompt.
3. **Governance clamp, only where local tool governance is on.** For CLI sessions, Rails skips the clamp unless the `duo_workflow_local_tool_governance` flag is enabled for the top-level group, and records the requested set as is. With the flag on, Rails intersects the requested privileges with the admin-authored tool governance resolution ([ADR-009](009_ai_governance.md)) and records the result. That resolution pre-approves only tools whose rule resolves to `allow`, so every `ask`, default or explicit, still prompts and auto mode adds little beyond `build`. Iteration 1 changes this (see [§4](#4-which-ask-auto-mode-relaxes)).
4. **Server-side enforcement.** The AI Gateway (DWS) honors the workflow's pre-approved set each turn: it does not pause for a tool call the set covers. Anything else routes to a human approval, resolved through Rails, or fails closed on error.
5. **Local hooks.** The CLI's PreToolUse hooks run only on calls the server pauses on. A pre-approved call is never sent back to the client for approval, so hooks do not see it; they remain available for the calls that do prompt.

```mermaid
sequenceDiagram
    participant CLI as Duo CLI
    participant Rails as Rails (Monolith)
    participant DWS as AI Gateway (DWS)

    CLI->>Rails: aiFlowsMetadata query
    Rails-->>CLI: capabilities (incl. duo_auto_mode when both requirements met)
    Note over CLI: user selects "auto" (offered only if duo_auto_mode advertised)
    CLI->>Rails: updateDuoWorkflowAgentPrivileges (full pre-approved set, re-sent each turn)
    alt local tool governance on
        Rails->>Rails: clamp requested privileges to the governance resolution
    else local tool governance off
        Note over Rails: requested set kept unclamped
    end
    Note over Rails: result recorded as the workflow's pre-approved privileges
    loop each tool call
        DWS->>DWS: covered by pre-approved set? run without pausing : request human approval
    end
    Note over CLI: PreToolUse hooks run only on calls DWS pauses on
```

## 4. Which `ask` auto mode relaxes

This section records a decision that iteration 1 implements. It is not yet the current behavior described in [§3](#3-how-it-works).

With local tool governance on, auto mode promotes only a **default** `ask` (a tool the admin left unconfigured) to `allow`. An `ask` an admin wrote explicitly still prompts, and nothing overrides a `deny`. For admins, in one sentence: leave a tool unconfigured and auto mode may run it; write "ask" and it will always ask you.

| Admin rule for the tool | Outside auto mode | In auto mode |
| --- | --- | --- |
| None (default `ask`) | Ask | Allow |
| Explicit `ask` | Ask | Ask |
| `deny` | Deny | Deny |
| `allow` | Allow | Allow |

GitLab read tools default to `allow` rather than `ask`. The client can still only narrow the result: a tool its current mode does not request, such as file edits in `plan` mode, is not offered at all.

The rule was decided in [`gitlab` work item 631439](https://gitlab.com/gitlab-org/gitlab/-/work_items/631439) and is implemented server-side by [`gitlab` work item 630345](https://gitlab.com/gitlab-org/gitlab/-/work_items/630345). It is a reversible decision and can be revisited. Because a default and an explicit `ask` can look the same to an admin, the auto mode setting and the tool rules UI must say which rules auto mode respects.

## 5. Where this is heading

Auto mode today is the client-driven pre-approval described in [§3](#3-how-it-works). Follow-up work is tracked in these epics:

- **Iteration 1: clamping and receipts** ([`gitlab-org` work item 23670](https://gitlab.com/groups/gitlab-org/-/work_items/23670)) applies the governance clamp to local surfaces with the rule in [§4](#4-which-ask-auto-mode-relaxes), and adds audit receipts for auto-approved calls.
- **Iteration 2: agent-based approvals** ([`gitlab-org` work item 23683](https://gitlab.com/groups/gitlab-org/-/work_items/23683)) explores an agent-based classifier for deciding which calls auto mode can run without a prompt.
- **Rollout and progress** is tracked in [`gitlab-org` work item 23697](https://gitlab.com/groups/gitlab-org/-/work_items/23697).

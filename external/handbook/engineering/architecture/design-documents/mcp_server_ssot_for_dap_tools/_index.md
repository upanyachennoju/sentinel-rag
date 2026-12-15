---
title: "GitLab MCP server as the single source of truth for DAP tools"
description: "Plan for making the GitLab MCP server the one source of GitLab tools in DAP: where tools are duplicated today, the rules for replacing native tools, the plan for each consumer, and the decisions."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
coaches: [ "@jessieay" ]
dris: [ "@fdegier", "@amandarueda" ]
owning-stage: "~devops::agent foundations"
participating-stages: []
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

GitLab Duo Agent Platform (DAP) has two sets of GitLab tools. Duo Workflow Service (DWS) implements native tools
in Python, and Rails serves the tools of the
[GitLab MCP server](https://docs.gitlab.com/user/model_context_protocol/mcp_server/). Many of them do the same job,
such as native `get_job_logs` and the MCP tool `get_job`. In this document, a **pair** is a native tool and the MCP
tool that replaces it.

This document is the plan for making the MCP server the one place DAP gets its GitLab tools from, for every
consumer, without a breaking change. The MCP server is generally available, so this document doesn't describe the
server. It covers only the work in [epic &23947](https://gitlab.com/groups/gitlab-org/-/work_items/23947). The epic
holds the issues that do the work. This document holds the goal, the plan for each consumer and the decisions.

## Goals

- Chat, AI Catalog custom agents and foundational agents get their GitLab tools from the MCP server.
- When an MCP tool replaces a native tool, DAP offers one of them, not both.
- Rails stops offering a replaced native tool, and later removes it.
- The MCP server's own duplicates fold into aliases of the tools that replace them.
- Nothing breaks. Saved agents and flows, API scripts that create agents, and prompts that name the old tool keep
  working.

### Non-goals

- Changing what external MCP clients (Claude Code, Cursor, IDEs) see, apart from old tool names becoming aliases and
  a new `com.gitlab/replaces` key in `_meta`.
- Removing native tools from DWS while a supported GitLab version still needs them.
- Legacy Python workflows in DWS.
- Giving flows MCP tools. Flows get none today, so they have no duplicates. ADR-005 gives them our MCP server, and
  until pairs exist a tool name picks the native tool first ([flows](consumers/flows.md)).
- Moving DAP to the `orbit` toolset in our MCP server. DWS gets Orbit's tools from the separate Orbit MCP server, and
  retiring that server needs the Orbit team, the DWS owners and billing
  ([&23430](https://gitlab.com/groups/gitlab-org/-/work_items/23430),
  [&24456](https://gitlab.com/groups/gitlab-org/-/work_items/24456)).

## Where tools are duplicated today

| # | Where | Today |
|---|---|---|
| 1 | Inside the MCP server | 10 unlisted tools sit next to the tools that replace them, for example `get_merge_request_diffs` next to `get_merge_request` with `include: ["diffs"]`. |
| 2 | DAP Chat | On GitLab.com, Chat gets about 20 pairs of native and MCP tools that do the same job. Only `search` is de-duplicated, only in the legacy `chat` workflow, and the check doesn't confirm that the MCP tools arrived. |
| 3 | AI Catalog custom agents | The tool picker lists both kinds. An agent that selects a built-in tool with the same name as an MCP tool gets both at runtime. |
| 4 | Foundational agents | Native tools, plus the MCP tools that the agent's AI Catalog version lists, if it has one. |
| 5 | Flows | Native tools only. Flows get no MCP tools, so nothing is duplicated. |
| 6 | Orbit | Orbit's command tools are in the MCP server under the `orbit` toolset, but DAP gets them from the separate Orbit MCP server (`api/v4/orbit/mcp`). |
| 7 | New MCP tools | A new MCP tool can duplicate a native tool, for example `search_documentation` and native `gitlab_documentation_search`. |

## Rules that apply everywhere

1. **While both tools exist, swap only when our MCP tool arrived.** DAP drops a native tool for its MCP replacement
   only when the replacement registered, came from our MCP server, and passed governance. Otherwise the session keeps
   the native tool, as it does today. This rule only holds during the transition. Once the native tool is removed
   (rule 5), the MCP tool is the only one.
   - On older GitLab versions, and on instances with the [rollout gates](#rollout-gates) off, sessions keep the
     native tool.
   - The swap flag ([decision 007](decisions/007_rollout_flags.md)) rolls out only where
     `duo_workflow_local_tool_governance` ([#613544](https://gitlab.com/gitlab-org/gitlab/-/issues/613544)) is on, and
     DWS swaps only in sessions where tool governance is active, so both tools get the same rules.
2. **No swap without parity.** The MR that sets a pair to `true` in `native_tool_swaps` checks that the MCP tool
   covers the native tool ([decision 011](decisions/011_turn_on_each_pair.md)). The check covers:
   - Arguments and output.
   - Read or write, so approval doesn't change. Rails pre-approves an MCP tool whose `readOnlyHint` is true
     ([`preapproved_tools_from_annotations`](https://gitlab.com/gitlab-org/gitlab/-/blob/457086d081040a46b5c4ece463b084bb350b554b/ee/app/services/ai/duo_workflows/mcp_config_service.rb#L180-191)),
     and DWS pre-approves a native tool in `read_only_gitlab`
     ([`_READ_ONLY_GITLAB_TOOLS`](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/e805bf7877976975dc70a5d3c549cd38ff6ab39f/duo_workflow_service/components/tools_registry.py#L143-201)).
     The two must match.
   - The output processing DWS does today, such as diff exclusion.
   - Access. The MCP tool can't reach more than the native tool did, unless tool governance covers the wider access
     ([decision 009](decisions/009_accept_widening_under_governance.md)). A pair that widens access stays `false`
     until the pre-approval rule in decision 009 is in place.

   Two cases work differently:
   - Governance needs no separate check. A pair only exists when the native name is a listed MCP tool's name or one
     of its aliases ([decision 002](decisions/002_pairs_in_meta.md)), and a pair only swaps where tool governance is
     active (rule 1).
   - A flow component that sets tool options on a native tool keeps the native tool, because the options don't carry
     over to the MCP tool. Other components, and Chat, still swap. As of 2026-11-09, `workplan` sets options on
     `create_work_item_note`, and `fix_pipeline` on `get_pipeline_failing_jobs` and `get_job_logs`. A component
     moves to the MCP tool in a new major flow version, once the MCP tool takes the same options and the
     [proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/59a7d5abb8a2cfeb15fdbd966b5bd03bfe251a43/docs/flow_registry/decisions/adr-005-toolset-selectors.md#L84-88)
     can set options on an MCP tool (`ops`).
3. **Nothing stored is rewritten.** Saved agent and flow versions keep the tool names they were saved with. A saved
   agent gets the MCP tool through the same swap as Chat, and the people who can edit it are told. Deterministic flow
   steps change only in a new major flow version.
4. **A new MCP tool that duplicates a native tool ships with its pair.** The MR that adds the MCP tool lists the pair
   on the [pairs page](pairs.md), and sets it to `false` in `native_tool_swaps`
   ([decision 011](decisions/011_turn_on_each_pair.md)). A later MR sets it to `true` once the pair passes the parity
   check. [Decision 007](decisions/007_rollout_flags.md) says when the pair goes live. A spec fails when a listed MCP
   tool's name or alias is a built-in tool name with no entry, so every new pair needs an explicit `true` or `false`.
5. **Rails removes a replaced native tool. DWS keeps the Python code only for older GitLab.**
   - Rails stops offering a native tool once its MCP replacement reaches every session on that GitLab version.
   - DWS is hosted and serves older self-managed and Dedicated versions, so it keeps the Python tool until those
     versions are out of support.
   - The removal is tracked in code. Each replaced Python tool declares its MCP replacement and the first GitLab
     version that delivers it everywhere. A check reports the tools that no supported GitLab version still needs.
     This works like `ignore_column ... remove_with:` and `rake db:obsolete_ignored_columns` in Rails.
   - DWS doesn't record the oldest GitLab version it serves today, only per-feature version checks. This plan adds it
     for the check to read.
   - After removal, a session where Workhorse can't reach our MCP server has neither tool, and the plan accepts this.
     Workhorse already counts it with the
     [`gitlab_workhorse_duo_workflow_mcp_init_failures_total`](https://gitlab.com/gitlab-org/gitlab/-/blob/18c49b16b974d50620daf7f5c7a88daf11e51df4/workhorse/internal/ai_assist/duoworkflow/metrics.go#L151-154)
     metric (`server="gitlab"`) and logs it as
     ["Failed to initialize MCP server"](https://gitlab.com/gitlab-org/gitlab/-/blob/18c49b16b974d50620daf7f5c7a88daf11e51df4/workhorse/internal/ai_assist/duoworkflow/mcp.go#L410-413)
     with the `workflow_id`.
6. **New GitLab tools go in our MCP server.** From phase 1, a new tool that reads or writes GitLab data is built in
   our MCP server, not in DWS. Phase 1 is the earliest point, because before it an MCP-only tool doesn't reach
   sessions behind the [rollout gates](#rollout-gates).
   - A check in ai-assist fails when a new tool calls the GitLab API and isn't on a list of today's native tools.
   - The list only gets shorter, as rule 5 removes native tools.

## Plan by consumer

| Consumer | What changes | Depends on | When |
|---|---|---|---|
| [External MCP clients](consumers/external_mcp_clients.md) | A deprecated tool is an unlisted tool that declares its replacement with `replaced_by`. It then folds into an alias of the replacement, with argument defaults. Clients keep calling the old names. | Alias argument defaults | Runs alongside the others |
| [AI Catalog custom agents](consumers/ai_catalog_custom_agents.md) | The picker stops listing replaced native tools. Rails sends the MCP tool next to each saved built-in tool, DWS swaps them as in Chat, and the agent's editors are told. | Pairs carried to DWS in `_meta` | Phases 3 to 5, second |
| [DAP Chat](consumers/dap_chat.md) | DWS swaps each native tool for its MCP replacement, keyed on the replacement itself. | Pairs carried to DWS in `_meta` | Phases 3 to 5, first |
| [Foundational agents](consumers/foundational_agents.md) | Each agent lists the MCP replacements next to its native tools. The swap picks one per session. | Pairs proven in Chat | Phases 3 to 5, third |
| [Flows](consumers/flows.md) | Nothing yet. Flows get no MCP tools today. When they do, the swap runs in their agent components. | Flows getting our MCP tools ([proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550) phase B) | Not in a phase |

A list of the pairs, grouped by how much work each needs, is on the [pairs page](pairs.md).

## Phases

One feature flag turns the swap on and off everywhere ([decision 007](decisions/007_rollout_flags.md)).

### Phase 1: Take our MCP server out from behind the rollout gates

- DWS exempts trusted tools from our MCP server from **Allow external MCP tools** ([rollout gates](#rollout-gates)).
  It already does this for Orbit
  ([ai-assist!7058](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7058))
  and the GitLab for Slack app's MCP server
  ([ai-assist!7936](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7936)).
- `mcp_client` is on by default ([decision 006](decisions/006_no_opt_in_for_our_mcp_server.md)).
- It ships only where [#613544](https://gitlab.com/gitlab-org/gitlab/-/issues/613544) turns on tool governance.
- It adds the ai-assist check from [rule 6](#rules-that-apply-everywhere).
- No code removes a native tool until this ships, including [rule 5](#rules-that-apply-everywhere) removing a Python
  tool.

### Phase 2: No change in behavior

- Build the list of pairs from the MCP tools' names and aliases.
- Add `native_tool_swaps` and its spec, with every pair set to `false`
  ([decision 011](decisions/011_turn_on_each_pair.md)).
- Ship the contract change from [#635112](https://gitlab.com/gitlab-org/gitlab/-/work_items/635112) (confidential),
  so Workhorse sends DWS each tool's server, origin and `com.gitlab/replaces`.
- Add the DWS swap and the description line.
- Write the parity checklist.

### Phase 3: The pairs that are ready

- This phase covers the "Same name" and "The native name is already an alias" groups on the [pairs page](pairs.md),
  in every consumer.
- An MR sets each pair to `true` after its parity check ([decision 011](decisions/011_turn_on_each_pair.md)).
  [Decision 007](decisions/007_rollout_flags.md) says when the pair goes live.
- The consumers turn on as their work lands: DAP Chat first, then AI Catalog custom agents, then foundational agents.
- Chat's turn includes the `search` fix, so DWS drops the native search tools only when the MCP `search` tool
  arrived.
- This phase is done when no governed DAP session offers both a native tool and its MCP replacement for these pairs,
  and the AI Catalog tool picker offers only the MCP tool.

### Phase 4: The pairs that need work first

- This phase covers the "Needs work first" group on the [pairs page](pairs.md).
- When its work lands, an MR sets each pair to `true` after its parity check.
  [Decision 007](decisions/007_rollout_flags.md) says when the pair goes live.

### Phase 5: The pairs that wait on a fold

- This phase covers the "Waits on a fold" group on the [pairs page](pairs.md).
- After its MCP tool folds, an MR sets each pair to `true` after its parity check.
  [Decision 007](decisions/007_rollout_flags.md) says when the pair goes live.
- The pair then points at the tool it folded into.

### Not in a phase

- Flows wait until they get our MCP tools ([flows page](consumers/flows.md)).
- Orbit is a [non-goal](#non-goals).
- [Rule 5](#rules-that-apply-everywhere) removes the Python code.

## Rollout gates

Our MCP tools reach a DAP session only when both of these are on: Rails checks the flag, and DWS checks the setting.
Both are off by default, so a session gets our MCP tools only where the flag is on for the user and a group Owner has
turned on the setting. Removing a native tool while either gate applies to our MCP server would take the tool away
from those users ([decision 006](decisions/006_no_opt_in_for_our_mcp_server.md)).

| Gate | Kind | Default | Where it's read |
|---|---|---|---|
| `mcp_client` | Feature flag (`gitlab_com_derisk`), [rollout issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/572340) | Off | Per user, in `Ai::DuoWorkflows::McpConfigService` |
| `duo_workflow_mcp_enabled` | Top-level group setting, [**Allow external MCP tools**](https://docs.gitlab.com/user/gitlab_duo/model_context_protocol/mcp_clients/#allow-external-mcp-tools) | Off | `Ai::DuoWorkflows::Workflow#mcp_enabled?`, then DWS `_permitted_mcp_tools` |

The group setting was added in 2025 for third-party MCP servers that users configure in their IDE. Our MCP server's
tools reached DAP later, over the same path, and the setting now gates them too. Trusted tools from Orbit
([ai-assist!7058](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7058))
and from the GitLab for Slack app's MCP server
([ai-assist!7936](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7936))
are already exempt.
This plan applies the same exemption to our MCP server as its first phase
([decision 006](decisions/006_no_opt_in_for_our_mcp_server.md)).

## Decisions

1. [001: Fold a replaced MCP tool into an alias](decisions/001_fold_into_alias.md)
1. [002: Declare each native to MCP pair once, and carry it to DWS in `_meta`](decisions/002_pairs_in_meta.md)
1. [003: Only one tool from our MCP server can replace a native tool](decisions/003_origin_rule.md)
1. [004: The model sees the MCP tool's own name](decisions/004_tool_name.md)
1. [005: Rails removes replaced native tools, and old names keep working](decisions/005_remove_built_ins.md)
1. [006: Our MCP server doesn't sit behind the MCP opt-in switches](decisions/006_no_opt_in_for_our_mcp_server.md)
1. [007: One feature flag for the native tool swap](decisions/007_rollout_flags.md)
1. [008: Flows run MCP tools through Workhorse](decisions/008_flows_through_workhorse.md)
1. [009: Accept wider access when governance covers it](decisions/009_accept_widening_under_governance.md)
1. [010: DWS swaps tools in `toolset:` and `tools:` components](decisions/010_swap_in_toolset_and_tools_components.md)
1. [011: Each pair turns on after its parity check](decisions/011_turn_on_each_pair.md)

## Fundamental design areas

These need a decision. They're listed here so the work can start while they're open.

The MCP server's deprecation policy ([#634007](https://gitlab.com/gitlab-org/gitlab/-/work_items/634007),
confidential) was approved on 2026-11-13. It answers two questions that were listed here: whether a change in output
is a breaking change, and when an alias can be removed.

1. **How do we handle input schemas that differ in a breaking way?** For each pair, is the name the only
   difference, or does the MCP tool's input schema break calls written for the native tool? The options are on the
   [custom agents page](consumers/ai_catalog_custom_agents.md#open-questions).
1. **What does the notice to a custom agent's editors look like?** See the
   [custom agents page](consumers/ai_catalog_custom_agents.md#open-questions).
1. **How do deterministic flow steps move to MCP tools?** A `tool_name:` step calls one tool with fixed arguments and
   no model, so the run fails when those arguments don't fit the MCP tool. GitLab's flows and custom flows in the AI
   Catalog both have these steps. The
   [proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/59a7d5abb8a2cfeb15fdbd966b5bd03bfe251a43/docs/flow_registry/decisions/adr-005-toolset-selectors.md#L450-451)
   leaves the same question open. Tool versions don't protect a step's output, even once the
   [proposed gitlab!256213](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256213) lets a caller ask for one.
   No MCP tool declares an output schema, and tools change in place, so a step that reads a tool's output needs an
   output contract first. Options to
   consider:
   - Don't swap them. A new major flow version points each step at the MCP tool and maps its inputs to the MCP
     tool's arguments. Nothing breaks now, and
     [ai-assist#2272](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/2272)
     reached the same conclusion. A custom flow keeps the native tool until
     [rule 5](#rules-that-apply-everywhere) removes it, and then the step breaks.
   - Translate when the pair swaps. Each pair maps the native tool's arguments and output to the MCP tool's, so
     custom flows keep working without a new version. Each pair needs its own map, and the output is the harder part,
     because later steps read it. Today the MCP server translates `id` and `project_id`
     ([`LegacyProjectArgument`](https://gitlab.com/gitlab-org/gitlab/-/blob/5447010839f05c7abb4a92798cc1f0219cb14a00/lib/gitlab/mcp/legacy_project_argument.rb)).
     On read-only work item tools, it also turns `id` into `work_item_iid`
     ([`WorkItemIdArgument`](https://gitlab.com/gitlab-org/gitlab/-/blob/5447010839f05c7abb4a92798cc1f0219cb14a00/lib/gitlab/mcp/work_item_id_argument.rb)).
1. **How do custom flows that set tool options move to MCP tools?** A custom flow in the AI Catalog can set tool
   options on any tool, and the flow schema's own example sets one on `create_merge_request_note`
   ([`flow_v2.json`](https://gitlab.com/gitlab-org/gitlab/-/blob/36e721d689b365aed28a554bd8a6477821d7b83c/app/validators/json_schemas/ai_catalog/flow_v2.json#L261)).
   Rule 2 keeps the native tool in those components, so they break when [rule 5](#rules-that-apply-everywhere)
   removes it. Options to consider:
   - Tell the flow's editors to move to the MCP tool once ADR-005's `ops` can set options on it, with a notice like
     the one for custom agents ([decision 005](decisions/005_remove_built_ins.md)).
   - Carry the options over in the swap where both tools have the same option, such as `internal`, and keep the
     native tool where they don't.
1. **Can a chat keep the same tools for its whole session?** A chat that resumes after the swap turns on or off sees
   different tools, and the model can tell the user its earlier call was a mistake
   ([DAP Chat](consumers/dap_chat.md#today)). DWS could save the tool it picked for each pair when the session starts,
   and reuse it when the session resumes. The catch is turning a pair off. Chats that saved the MCP tool would keep
   using it, and a chat can be resumed for up to 30 days, because Rails keeps its checkpoints that long
   ([`CHECKPOINT_RETENTION_DAYS`](https://gitlab.com/gitlab-org/gitlab/-/blob/36e721d689b365aed28a554bd8a6477821d7b83c/ee/app/models/ai/duo_workflows/checkpoint.rb#L5)).
   So the off switch would have to win over the saved choice.

## Threat model

Preliminary. The question this work changes is "which code runs when the model calls a GitLab tool, and under whose
rules".

Security boundaries:

- A server that Rails configures, such as our MCP server, is on the instance side. Rails sets `trusted` only on our
  MCP server, Orbit and the GitLab for Slack app's MCP server
  ([gitlab!269689](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269689)). Slack hosts that server, so its
  tools run outside GitLab. Being trusted still doesn't let them replace a native tool. A swap needs the tool's
  server to be our MCP server ([decision 003](decisions/003_origin_rule.md)), and Workhorse never forwards
  `com.gitlab/replaces` from Slack's server ([decision 002](decisions/002_pairs_in_meta.md)).
- Workhorse marks the tools a client sends as client-injected and clears `trusted` on them. With the contract change in
  [#635112](https://gitlab.com/gitlab-org/gitlab/-/work_items/635112) (confidential), it also sends each tool's server
  and origin.
- DWS reads a tool's server and origin only on a request that Workhorse handled, and counts every tool on any other
  request as coming from the client. DWS tells the two apart by the token: code that connects to DWS directly, such as
  a CI job, holds a token that DWS issued
  ([proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)).

| Threat | Mitigation |
|---|---|
| A client or another MCP server offers a tool with our tool's name, so DAP swaps a native tool for it | Swap only for exactly one tool with that name, whose server is our MCP server and whose origin isn't the client ([decision 003](decisions/003_origin_rule.md)). |
| A client or another MCP server sets `com.gitlab/replaces` on its own tool to hide a native tool | Workhorse forwards `com.gitlab/replaces` only from our MCP server, and clears it on client tools where it already clears `trusted`. DWS also reads it only on tools that pass [decision 003](decisions/003_origin_rule.md). |
| An admin denies the native tool, and the MCP tool bypasses the rule | A pair only exists when the native name is a listed MCP tool's name or an alias, so tool governance applies the same rule to the MCP tool. The MCP server adds `com.gitlab/replaces` only while `duo_mcp_tool_governance` is on. Rails withholds a denied MCP tool, and the native tool stays denied. A swap only runs where tool governance is active (rule 1). |
| A swap changes a read tool into one that needs approval, or the reverse | Read or write is part of the parity check. |
| A pair turns on before it passes the parity check | A pair turns on only when an MR sets it to `true` in `native_tool_swaps`, and a spec fails when a built-in tool name that an MCP tool answers to has no entry ([decision 011](decisions/011_turn_on_each_pair.md)). |
| A swap or fold widens what a saved agent can reach | Accepted only where tool governance covers it: rules on the old name apply to the whole new tool, and write calls still need approval unless an admin rule allows them ([decision 009](decisions/009_accept_widening_under_governance.md)). |
| Code that holds the workflow token, such as a remote flow running shell commands, calls a GitLab REST route directly and skips tool governance | Accepted for now. This isn't new: native tools call these routes with the same token today, so the token needs them until their pairs swap. [#638125](https://gitlab.com/gitlab-org/gitlab/-/work_items/638125) closes the same gap for the `mcp` scope, but not for `ai_workflows`. [#640476](https://gitlab.com/gitlab-org/gitlab/-/work_items/640476) narrows `ai_workflows` write access as native tools are removed. |

Application Security reviews this threat model.

### Which rules apply in a DAP session

- Native DWS tools follow the tool access policies that Rails resolves for the session. IDE, `chat` and
  `chat_partial` sessions are ungoverned while `duo_workflow_local_tool_governance`
  ([#613544](https://gitlab.com/gitlab-org/gitlab/-/issues/613544)) is off
  ([`GovernanceSurface`](https://gitlab.com/gitlab-org/gitlab/-/blob/852a771fd312e8eaa291ad85e111cecbe108b8e4/ee/app/services/ai/tool_rules/governance_surface.rb#L55-61)),
  and Rails then sends DWS no policies
  ([`tool_access_policies`](https://gitlab.com/gitlab-org/gitlab/-/blob/852a771fd312e8eaa291ad85e111cecbe108b8e4/ee/app/services/ai/duo_workflows/connection_config_service.rb#L267-270)).
- Rails withholds an MCP tool that the session's policies deny, so in a governed session both tools get the same rule.
- The MCP server also enforces Deny itself, while `duo_mcp_server_governance_rule_enforcement` is on
  ([`McpGovernance.governs?`](https://gitlab.com/gitlab-org/gitlab/-/blob/eb66099f2a19c1c498ab6e7824fbb4d0ceab55e4/ee/lib/ai/tool_rules/mcp_governance.rb#L15-17)).
  [gitlab!266221](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266221) removed its check on
  `duo_workflow_local_tool_governance`, and [gitlab!266252](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266252)
  picks the rule's column from the caller's token. So a Local Deny applies to an MCP tool in an IDE session, while the
  native tool there still has no rules.
- DWS swaps only where the session's policies make governance active
  ([`governance_active`](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/f0df201b253e14cb7441e912d2e36924fb2b483a/duo_workflow_service/workflows/abstract_workflow.py#L548-554)),
  so both tools in a swap get the same rules (rule 1).

## Who is consulted

The DRIs make the decisions. Application Security can block on the threat model. These groups are consulted:

- Agent Tools (MCP server)
- Duo Workflow Service maintainers
- Flow Components (flow registry configurations)
- AI Catalog
- AI Governance
- Workhorse maintainers
- Orbit (`@gitlab-org/orbit`)

## References

- [Epic &23947: MCP server as the SSoT for tools in DAP](https://gitlab.com/groups/gitlab-org/-/work_items/23947)
- [Issue #609451: Develop migration plan for migrating existing MCP and DAP tools](https://gitlab.com/gitlab-org/gitlab/-/work_items/609451)
- [Proposed ADR-005: MCP tools reach a flow only through explicit `tools:` selectors](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550) (not merged)
- [Duo Agent Platform decisions](../duo_workflow/_index.md)
- [GitLab MCP server tools](https://docs.gitlab.com/user/model_context_protocol/mcp_server_tools/)

---
title: "MCP server SSoT for DAP tools: DAP Chat"
description: "How DAP Chat moves from native tools to the MCP tools that replace them."
toc_hide: true
---

DAP Chat means the legacy `chat` workflow and the `agentic_chat` flow in the flow registry.

## Today

- Chat gets every MCP tool that registers. On GitLab.com, that's about 20 MCP tools that do the same job as a native
  tool in the same session.
- Only `search` is de-duplicated.
  [`NATIVE_TOOLS_REPLACED_BY_MCP_SERVER_TOOLS`](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/304bfc29079a0fbb3fce1eb0d97dd8be74808e19/duo_workflow_service/workflows/chat/workflow.py#L167-169)
  in the legacy `chat` workflow drops native `gitlab_issue_search`, `gitlab_blob_search` and
  `gitlab_merge_request_search` when the MCP `search` tool is enabled. It
  [reads the list of tools Rails enabled](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/304bfc29079a0fbb3fce1eb0d97dd8be74808e19/duo_workflow_service/workflows/chat/workflow.py#L1003-1021),
  not the tools that registered, so if the MCP server fails to start, Chat has no search tool at all. `agentic_chat`
  doesn't apply it.
- The list of tools Rails enables for Chat
  ([`gitlab_enabled_tools`](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/ee/app/services/ai/duo_workflows/mcp_config_service.rb#L68-73))
  holds only read tools
  ([`preapproved_tools_from_annotations`](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/ee/app/services/ai/duo_workflows/mcp_config_service.rb#L183-191)),
  so a write tool can never be de-duplicated this way.
- DWS processes the output of some native tools itself: diff exclusion for `list_merge_request_diffs` and
  `get_commit_diff`, and `gitlab_documentation_search`, which has no MCP equivalent yet.
- The `agentic_chat` flow config has `toolset: []` and relies on MCP tools being added automatically.
- A session that resumes after the `search` swap flips keeps working. This was tested in a GDK with Claude Sonnet 5.5
  on 2026-11-02, by turning **Allow external MCP tools** off and on between turns. The old calls stay in the history.
  When the model called the native tool that was gone, it got `Tool: 'gitlab_issue_search' not found` back from
  [`Toolset.validate_tool_call`](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/22eff5dacc4d95b0f0211b7a43dc8b9f6f06d928/duo_workflow_service/tools/toolset.py#L251-257)
  and switched to `gitlab_search`. Turning the swap off went the other way, without a failed call. In both
  directions the model told the user its earlier call had been a mistake, because that tool was no longer in its
  list. The chat panel doesn't show the rejected call.

## Plan

1. **Move the swap into the tools registry**, so every chat consumer uses one rule. DWS drops a native tool when a
   registered tool from our MCP server lists it in `com.gitlab/replaces`
   ([decision 002](../decisions/002_pairs_in_meta.md), [decision 003](../decisions/003_origin_rule.md)). The MCP
   server adds that field only for pairs set to `true` ([decision 011](../decisions/011_turn_on_each_pair.md)), and
   only while the swap flag is on ([decision 007](../decisions/007_rollout_flags.md)).
1. **Add the description line** "Replaces `get_job_logs`." to the MCP tool the model sees.
1. **Rerun the resumed-session test with the description line.** Before the first new pair turns on, check that a
   resumed session still switches to the MCP tool, and that the model no longer tells the user its earlier call was a
   mistake.
1. **Fix `search`.** Keep the existing map for GitLab versions that don't send `com.gitlab/replaces`, but drop native
   search tools only when the MCP `search` tool actually registered.
1. **Turn on each pair** when an MR sets it to `true` in `native_tool_swaps`
   ([decision 011](../decisions/011_turn_on_each_pair.md)), in the order of the [phases](../_index.md#phases). Pairs
   with output processing in DWS stay `false` until the MCP tool does the same processing.

The swap runs in `toolset:` and `tools:` components
([decision 010](../decisions/010_swap_in_toolset_and_tools_components.md)), so the shipped Chat configurations can
move to `tools:`, as the
[proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)
plans. Agentic Chat keeps the MCP tools that DWS adds automatically until its config moves.

---
title: "MCP server SSoT for DAP tools: AI Catalog custom agents"
description: "How custom agents in the AI Catalog move from built-in tools to the MCP tools that replace them."
toc_hide: true
---

A custom agent in the AI Catalog stores the tools it may use: built-in tools by ID, and MCP tools by name.

## Today

- The tool picker shows one merged list of built-in and MCP tools, so a capability can appear twice, for example
  `get_job_logs` ([built-in tool](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/ee/lib/ai/catalog/built_in_tool_definitions.rb#L129-134),
  [DWS tool](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/304bfc29079a0fbb3fce1eb0d97dd8be74808e19/duo_workflow_service/tools/job.py#L42))
  and `get_job` ([MCP tool](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/app/services/mcp/tools/jobs/get_job_service.rb)).
- The [`duo_agentic_chat_prefer_mcp_tools`](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/config/feature_flags/gitlab_com_derisk/duo_agentic_chat_prefer_mcp_tools.yml)
  flag ([rollout issue](https://gitlab.com/gitlab-org/gitlab/-/issues/598593)) hides some duplicates in the picker by
  comparing titles. It's off by default, ignores aliases, and changes nothing at runtime.
- When an agent selects a built-in tool whose name matches an MCP tool, Rails also delivers the MCP tool, so the agent
  gets both.
- The GraphQL create and update mutations are the only ways to save an agent. They accept any built-in tool ID.
- Rails rejects a change to a released agent version
  ([`validate_readonly`](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/ee/app/models/ai/catalog/item_version.rb#L170-175)).
  Migrations have rewritten released versions in SQL, but only for external agents that GitLab maintains, for example
  the [Codex model update](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/db/post_migrate/20260804093637_update_codex_agent_model_to_gpt53.rb).
  None has changed an agent that a user wrote. This plan doesn't rewrite saved versions.

## Plan

Rails maps each saved built-in tool to the MCP tool that replaces it, and DWS swaps them with the same code as Chat
([decision 005](../decisions/005_remove_built_ins.md)). Both are behind the swap flag
([decision 007](../decisions/007_rollout_flags.md)).

1. The picker stops listing a built-in tool once its pair is set to `true` and the swap flag and
   `duo_mcp_tool_governance` are on ([decision 011](../decisions/011_turn_on_each_pair.md)). It reads the pairs set
   to `true` from `native_tool_swaps`, whose keys are the MCP tool's built-in names and aliases
   ([decision 002](../decisions/002_pairs_in_meta.md)), so the title comparison and the
   `duo_agentic_chat_prefer_mcp_tools` flag can go.
1. A create or update request that names a replaced built-in tool ID still saves it, so API scripts keep working. The
   response includes a warning that names the MCP tool that replaces it. From then on the agent is handled like any
   other saved agent (item 3).
1. A saved version keeps the IDs it was saved with. When a session starts, Rails sends the MCP tool that replaces each
   saved built-in tool whose pair is set to `true`, next to the built-in tool. DWS then applies
   [rule 1](../_index.md#rules-that-apply-everywhere): the MCP tool if it arrived, otherwise the native tool. From the
   agent's next session, anyone who can edit the agent sees a notice about the replacement on the agent's page in the
   AI Catalog. Nobody has to accept it. Today Rails resolves aliases only for an agent's MCP tools, not its built-in
   tools, so this mapping is new.
1. The model sees the MCP tool's own name, `gitlab_get_job`, with "Replaces `get_job_logs`." added to its description
   ([decision 004](../decisions/004_tool_name.md)). An agent prompt that says "use `get_job_logs`" still
   points the model at the right tool.

## Rollout

Custom agents move after Chat.

## Open questions

1. **What does the notice on the agent's page look like?**
   - Is it an info message, for example a small window that opens when someone clicks into the tool, or a warning?
   - Does it stay until someone dismisses it, or until the agent is saved again?
1. **How do we handle input schemas that differ in a breaking way?** For each pair, the MCP tool's arguments can
   differ from the native tool's: renamed, removed or newly required arguments, or changed types or enums. Options:
   - Translate the call where it's possible, for example `id` to `project_id`, or `list_merge_request_diffs` to
     `get_merge_request` with `include: ["diffs"]`.
   - Return an error to the agent that names the new arguments. The model then retries, which costs tokens on every
     first call.
1. **How do we handle a fold that widens access?** An agent that selected `get_merge_request_conflicts` gets all of
   `get_merge_request`. [Decision 009](../decisions/009_accept_widening_under_governance.md) accepts this where
   tool governance covers it.

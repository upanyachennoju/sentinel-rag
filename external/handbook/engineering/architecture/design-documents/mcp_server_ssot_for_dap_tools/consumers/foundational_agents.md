---
title: "MCP server SSoT for DAP tools: foundational agents"
description: "How the agents that GitLab ships list the MCP replacements next to their native tools."
toc_hide: true
---

Foundational agents are the agents GitLab ships, such as Planner, Security Analyst, CI Expert, Data Analyst and
Onboarding. Some are defined in Rails, and some are AI Catalog items that Rails reads when a session starts.

## Today

They use native tools. An agent that has an AI Catalog item also gets the MCP tools its released version lists
([`foundational_agent_item_version`](https://gitlab.com/gitlab-org/gitlab/-/blob/cfe6dfa7ae987c50c48d6cc64b87985170a12e21/ee/app/services/ai/duo_workflows/mcp_config_service.rb#L142-157)).

## Plan

1. Add the MCP tool for each native tool whose pair is set to `true`
   ([decision 011](../decisions/011_turn_on_each_pair.md)) to the agent's MCP tool list, and keep the native tool.
1. The DWS swap from [DAP Chat](dap_chat.md) picks one per session: the MCP tool when it arrived from our MCP server,
   the native tool otherwise. Instances without MCP keep working as today. The swap runs in `toolset:` and `tools:`
   components ([decision 010](../decisions/010_swap_in_toolset_and_tools_components.md)), so the agents' configs
   can move to `tools:`, as the
   [proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)
   plans.
1. Don't rewrite the agents' prompts during the transition. The "Replaces" line in the MCP tool's description
   covers a prompt that names the native tool. List the prompts that name native tools, and update them when the
   native tools are removed.

Foundational agents turn on after the same pairs work in Chat.

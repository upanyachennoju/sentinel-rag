---
title: "MCP server SSoT for DAP tools ADR 002: Declare each native to MCP pair once, and carry it to DWS in `_meta`"
description: "A pair is a listed MCP tool whose name or alias is a built-in tool name, and DWS learns it from `com.gitlab/replaces` on the MCP tool."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

A native DWS tool and the MCP tool that replaces it, for example `get_job_logs` and `get_job`, form a pair. Three
places need to know the pairs: the AI Catalog picker, Rails when it builds an agent's tools, and DWS when it swaps
tools in a session. Today the only pair DWS knows is `search`, hard-coded in the legacy `chat` workflow, and it checks
the tools Rails enabled rather than the tools that arrived.

## Decision

- A pair is a listed MCP tool whose name or alias is the name of a built-in tool. Tool governance already finds
  these names the same way
  ([`catalog_identities_for`](https://gitlab.com/gitlab-org/gitlab/-/blob/18c49b16b974d50620daf7f5c7a88daf11e51df4/ee/lib/ai/tool_rules/governed_mcp_tools.rb#L55-59)),
  so the alias that makes governance apply to the MCP tool also declares the pair. A pair can't exist unless
  governance covers it. Each pair turns on separately, after its parity check
  ([decision 011](011_turn_on_each_pair.md)).
- Unlisted MCP tools intentionally don't count. An unlisted tool is waiting to fold into a broader tool, such as
  `create_issue` into `save_work_item`. Pairing a built-in tool with it would swap the native tool twice, once to the
  unlisted tool and again after the fold. The picker would also hide the built-in tool while the unlisted tool isn't
  offered either, so agent authors couldn't pick the capability at all. These pairs wait for their fold
  ([pairs page](../pairs.md#waits-on-a-fold)). Governance still covers unlisted tools, so every pair stays governed.
- The MCP server puts the pair on the MCP tool in `tools/list`, in `_meta`, next to the existing
  `com.gitlab/toolset` key:

  ```json
  "_meta": { "com.gitlab/toolset": "ci", "com.gitlab/replaces": ["get_job_logs"] }
  ```

  It lists only the pairs that are turned on ([decision 011](011_turn_on_each_pair.md)), and only while both the swap
  flag ([decision 007](007_rollout_flags.md)) and `duo_mcp_tool_governance` are on. Without `duo_mcp_tool_governance`,
  rules on native tool names don't reach MCP tools.
- Workhorse passes `com.gitlab/replaces` to DWS only for tools from our MCP server. Today it sends only the name,
  description, input schema and `trusted`, so this needs a new field in the contract between Workhorse and DWS. The
  field goes into the same contract change as [#635112](https://gitlab.com/gitlab-org/gitlab/-/work_items/635112)
  (confidential), which also sends each tool's server and origin ([decision 003](003_origin_rule.md)).
- Workhorse clears the field on tools the client sends, in the same place it already clears `trusted`, and never
  copies it from Orbit, Slack or AI Catalog MCP servers.
- DWS reads `com.gitlab/replaces` only on tools that pass [decision 003](003_origin_rule.md). An older Workhorse
  drops fields it doesn't know, so the field only arrives from a Workhorse with this contract change.

## Consequences

- The pair travels with the MCP tool, so DWS only sees it when that tool actually arrived. The pair and the check
  that the tool is present are the same signal.
- DWS needs no new list of its own, and no new header from Rails.
- External MCP clients see one more `_meta` key, which they can ignore.
- Custom agents use the same pair: Rails sends the MCP tool next to a saved built-in tool, and DWS swaps them
  ([decision 005](005_remove_built_ins.md)).

## Alternatives considered

| Alternative | Why not |
|---|---|
| A header from Rails listing the pairs | DWS would still have to check separately that each MCP tool arrived, and the header can name a tool that failed to start. |
| Put "Replaces `get_job_logs`" in the tool description | Every MCP client would see a line about a tool it doesn't have. |
| Keep a map in DWS | A second list to keep in sync with Rails, and it can't be turned on per pair from Rails. |
| A `replaced_by_mcp_tool` key on each built-in tool | Nothing checks that the key matches the aliases, and a pair could go live before governance covers the MCP tool. |

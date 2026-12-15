---
title: "MCP server SSoT for DAP tools ADR 010: DWS swaps tools in `toolset:` and `tools:` components"
description: "DWS swaps a native tool for its MCP replacement in both kinds of component, so a session without our MCP tool keeps the native tool."
status: accepted
creation-date: "2026-10-29"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

- Every shipped Chat and foundational agent config lists its tools under `toolset:` today.
- In a `toolset:` component of a `chat` or `chat-partial` flow, DWS adds every MCP tool that registers. A Chat
  session on GitLab.com gets both `get_job_logs` (native) and `gitlab_get_job` (MCP).
- Older GitLab versions, and instances where the rollout gates are off, don't deliver the MCP tool. Those sessions
  must keep the native tool.
- The [proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)
  adds a `tools:` key. A `tools:` component gets an MCP tool only when an entry selects it. A native tool and the MCP
  tool that replaces it count as one tool there: an entry names it once, under `server: gitlab`, by the native name.

## Decision

- The swap ([decision 002](002_pairs_in_meta.md), [decision 003](003_origin_rule.md)) runs in `toolset:` and
  `tools:` components, under the same conditions ([rule 1](../_index.md#rules-that-apply-everywhere)). So both kinds
  of component in one session get the same tool for a pair.
- In a `toolset:` component, DWS drops the native tool when our MCP tool arrived, and keeps it otherwise.
- In a `tools:` component, an entry that names the native tool gets the MCP tool when the pair swaps, and the native
  tool otherwise. A pattern such as `name: ["*"]` selects one tool per pair, never both.
- Shipped Chat and foundational agent configs can move to `tools:`, as ADR-005 plans. GitLab versions that don't send
  `origin` keep the `toolset:` configs, and they never swap ([decision 003](003_origin_rule.md)).
- This decision doesn't cover deterministic `tool_name:` steps. How they move to MCP tools is an open question
  ([fundamental design areas](../_index.md#fundamental-design-areas)).

## Consequences

- Chat and foundational agents can move to MCP tools now, and keep the swap when their configs move to `tools:`.
- A session that doesn't get our MCP tool keeps the native tool, in either kind of component.
- A flow author names the native tool and doesn't need to know whether GitLab implements it in DWS or in our MCP
  server.
- Where rule 1 lets a pair swap applies to both kinds of component, with no change here.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Swap only in `toolset:` components (the first version of this decision) | ADR-005 moves the shipped configs to `tools:`, so the swap would never run there. |
| Move each config to `tools:` and name the MCP tool, with no swap | A session where our MCP server doesn't arrive wouldn't get the tool. |
| A `tools:` component names both tools, and DWS drops one | Flow authors would need to track how GitLab implements each tool ([ai-assist!7550 review](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550#note_4157700881)). |

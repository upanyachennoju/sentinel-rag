---
title: "MCP server SSoT for DAP tools: flows"
description: "Why flows aren't in a phase yet, and what applies when they get our MCP tools."
toc_hide: true
---

Flows are foundational flows, which GitLab ships, and custom flows from the AI Catalog. Both run in the flow
registry. Legacy Python workflows are out of scope.

## Today

- Flows use native tools only, so nothing is duplicated.
- Rails doesn't send our MCP server to flows. It sends it only to agentic chat and to agents with their own tool
  list.
- Flow configurations can't name MCP tools.

## How MCP tools would run in a flow

Through Workhorse, the same way as in Chat ([decision 008](../decisions/008_flows_through_workhorse.md)). Since GitLab
18.7, a flow that runs in CI connects to DWS over the Workhorse websocket. Workhorse starts our MCP server's tools
from the configuration Rails sends, and runs calls to them itself. No new path is needed.

## Plan

Flows aren't in a phase. Under the
[proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550),
Rails sends our MCP server only to flows whose components use `tools:`. Phase B part 1 adds foundational flows to an
allow list as they move to `tools:`, and part 2 adds custom flows that use `tools:`. A flow that stays on `toolset:`
doesn't get our MCP server. Until ADR-005's phase C adds pairs, a `tools:` entry that names a tool gets the native
tool first, so the flow doesn't get both.

The [rules that apply everywhere](../_index.md#rules-that-apply-everywhere) hold. The swap runs in the flow's
`toolset:` and `tools:` components alike ([decision 010](../decisions/010_swap_in_toolset_and_tools_components.md)).

A deterministic step (`tool_name`) has no model to read an error, so a missing tool or an argument that doesn't fit
fails the run. How these steps move to MCP tools is an open question
([fundamental design areas](../_index.md#fundamental-design-areas)). If a step moves in a new flow version, it has to
be a major version. Rails asks for a range, such as `^3.0.0`, and DWS serves the highest version in it, so a minor
version would also reach older GitLab versions.

These are GitLab's deterministic steps that call a paired tool, as of 2026-11-09. The list will change. It's here to
show the kind of break.

| Flow | Step calls | Arguments it sends | MCP tool | Do the arguments fit? |
|---|---|---|---|---|
| `security_review` 2.0.0 | `get_merge_request` | `url` | `get_merge_request` | Yes |
| `security_review` 2.0.0 | `update_merge_request` | `url`, `add_labels`, `remove_labels` | `save_merge_request` | No. The MCP tool has no `url`, and it takes labels as arrays, not comma-separated strings. |
| `readiness_score` 1.0.0 | `get_work_item`, `update_work_item` | `url`, `readiness_score` | `get_work_item`, `save_work_item` | Yes |
| `readiness_score` 1.0.0, `workplan` 1.3.0 | `get_work_item_notes` | `url`, and `page_size` in `workplan` | `get_work_item` with notes, after the fold | No. It needs `include`, and `page_size` becomes `notes_first`. |
| `fix_pipeline` 1.0.4 | `get_pipeline_failing_jobs` | `url`, `exclude_allow_failure` | `get_pipeline` | No. The MCP tool has no `url` or `exclude_allow_failure`, and it needs `pipeline_id`. |
| `fix_pipeline` 1.0.4 | `list_merge_request_diffs` | `url` | `get_merge_request` with diffs, after the fold | No. It needs `include`. |

Even where the arguments fit, later steps read the tool's output, and the MCP tool's output has a different shape.

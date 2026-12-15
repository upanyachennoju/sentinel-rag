---
title: "MCP server SSoT for DAP tools: native and MCP tool pairs"
description: "The native DAP tools that an MCP tool can replace, grouped by how much work each pair needs."
toc_hide: true
---

The native DAP tools that an MCP tool can replace. Every pair still needs the parity check, including the input
schema, before it turns on. An MR sets a pair to `true` in the MCP tool's `native_tool_swaps` after its parity check
([decision 011](decisions/011_turn_on_each_pair.md)). [Decision 007](decisions/007_rollout_flags.md) says when the pair
goes live.

Both tools in each pair read or write the same GitLab data. The argument gaps column lists the native tool's arguments
that the MCP tool doesn't take. It's accurate as of 2026-11-09 and will change as the tools change.

When the model makes the call, it sees the MCP tool's arguments after the swap, so a gap only means it loses that
option. A deterministic step that sends the argument fails instead.

## Same name

The native tool and the MCP tool have the same name.

| Native tool | MCP tool | Argument gaps |
|---|---|---|
| `get_commit` | `get_commit` | `stats` |
| `get_merge_request` | `get_merge_request` | None |
| `get_project` | `get_project` | None. The MCP server converts the native tool's integer `project_id` to a string. |
| `get_repository_file` | `get_repository_file` | None |
| `get_work_item` | `get_work_item` | `types` |
| `list_commits` | `list_commits` | `all`, `trailers` and `page`. The MCP tool pages with a cursor. |
| `list_repository_tree` | `list_repository_tree` | `page` and `per_page`. The MCP tool pages with a cursor. |
| `list_vulnerabilities` | `list_vulnerabilities` | `per_page`, `page` and `fetch_all_pages`. The MCP tool uses `first` and `after`. |
| `list_work_items` | `list_work_items` | None |

## The native name is already an alias

The MCP tool already lists the native tool's name in `tool_aliases`.

| Native tools | MCP tool | Argument gaps |
|---|---|---|
| `create_merge_request`, `update_merge_request` | `save_merge_request` | `url`. The native label arguments are comma-separated strings, and the MCP tool takes arrays. |
| `create_merge_request_note`, `create_work_item_note` | `save_note` | `note_id`, which the MCP tool replaces with `discussion_id` and `method`. `create_work_item_note` also has `start_discussion`. |
| `create_work_item`, `update_work_item` | `save_work_item` | `hierarchy_widget.parent_id`, which is `parent_id` in the MCP tool, and `readiness_score_feedback` |
| `create_commit` | `add_commit` | `author_email` and `author_name`. The native tool creates a `duo-edit-<time>` branch when `branch` is missing, and the MCP tool requires `branch`. |
| `create_branch` | `add_branch` | None |
| `gitlab_merge_request_search` | `list_merge_requests` | `author_id`, `assignee_id`, `reviewer_id` and `scope: all`. The native tool calls the merge request list API, not search. |
| `create_vulnerability_issue`, `confirm_vulnerability`, `dismiss_vulnerability`, `revert_to_detected_vulnerability`, `update_vulnerability_severity` | `save_vulnerability` | The MCP tool requires `action`, and the aliases don't set it. `create_vulnerability_issue` and `update_vulnerability_severity` take a list in `vulnerability_ids`, and the MCP tool takes one `vulnerability_id`. |
| `attach_security_scan_profile` | `attach_scan_profile` | `mode` and `security_scan_profile_ids`. The MCP tool takes one `security_scan_profile_id`, and without `mode` the mutation runs `SET`, which removes the targets' other profiles of that scan type. The native tool also accepts IDs without `gid://`, such as `12` or `sast`. |

## Needs work first

Each of these becomes a pair when its native name is added to the MCP tool's aliases, after the work below.

| Native tool | MCP tool | What's missing | Argument gaps |
|---|---|---|---|
| `get_job_logs` | `get_job` | The alias is `get_job_log`, singular. `get_job_logs` needs to be added with the same default. | `url` |
| `get_pipeline_failing_jobs` | `get_pipeline` | Arguments and output to compare. | `url`, `merge_request_iid` and `exclude_allow_failure`. The MCP tool needs `pipeline_id`. |
| `get_current_user` | `get_user` | Arguments and output to compare. | None. The alias needs to set `me: true`. |
| `get_commit_diff` | `get_commit` | Arguments and output to compare. DWS applies diff exclusion to the native tool's output. | None |
| `gitlab_documentation_search` | `search_documentation` | The MCP tool isn't merged yet. Chat in DWS handles this tool separately today. | Not known until the MCP tool exists |
| `gitlab_issue_search`, `gitlab_blob_search`, `gitlab_commit_search`, `gitlab_group_project_search`, `gitlab_milestone_search`, `gitlab_note_search`, `gitlab_wiki_blob_search` and `gitlab__user_search` | `search` | Each scope needs checking. Legacy Chat already drops `gitlab_issue_search` and `gitlab_blob_search` for `search`. It drops `gitlab_merge_request_search` too, which this page pairs with `list_merge_requests` instead. | `id` and `search_type`, which are `project_id` or `group_id` in the MCP tool. The `issues` scope isn't in the MCP tool's list, which has `work_items`. The advanced blob search takes `api_url`. |

## Waits on a fold

When the MCP tool that matches a native tool is unlisted, it doesn't count as a pair yet
([decision 002](decisions/002_pairs_in_meta.md)). The pair forms when that tool folds into its replacement
([external MCP clients](consumers/external_mcp_clients.md)) and the native name becomes an alias of a listed tool.

The argument gaps here are against the unlisted MCP tool. The fold's alias has to cover them, along with any gaps
against the replacement.

| Native tool | Unlisted MCP tool | Replacement after the fold | Argument gaps |
|---|---|---|---|
| `create_issue` | `create_issue` | `save_work_item` | `due_date` and `issue_type` |
| `get_issue` | `get_issue` | `get_work_item` | None |
| `list_merge_request_diffs` | `get_merge_request_diffs`, with the native name as an alias | `get_merge_request` | None |
| `list_all_merge_request_notes` | `get_merge_request_notes`, with the native name as an alias | `get_merge_request` | None. The native tool fetches every page, and the MCP tool returns one page. |
| `get_work_item_notes` | `get_workitem_notes`, with the native name as an alias | `get_work_item` | `notes_filter`, `sort`, `page_size` and `pagination_cursor`. The MCP tool uses `first`, `last`, `after` and `before`. |

## Built-in tools with no native DWS code

- `get_merge_request_conflicts`: Rails delivers the unlisted MCP tool with the same name instead, so it only needs the
  fold.

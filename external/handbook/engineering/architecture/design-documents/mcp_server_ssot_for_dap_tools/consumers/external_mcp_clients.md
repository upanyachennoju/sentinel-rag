---
title: "MCP server SSoT for DAP tools: external MCP clients"
description: "What changes for clients that call the MCP server directly: replaced tools become aliases, and every old name keeps working."
toc_hide: true
---

External MCP clients, such as Claude Code, Cursor and IDE extensions, call the MCP server directly. For them, this
work changes one thing: tools that another tool replaces become aliases of it. Every old name keeps working.

## Today

The MCP server has 10 unlisted tools. They don't appear in `tools/list`, but a call to them still works. Nine of
them are replaced by a facet or a broader tool, and the code that serves them still exists:

| Unlisted tool | Replaced by | Arguments the old name implies |
|---|---|---|
| `get_merge_request_diffs` | `get_merge_request` | `include: ["diffs"]` |
| `get_merge_request_commits` | `get_merge_request` | `include: ["commits"]` |
| `get_merge_request_pipelines` | `get_merge_request` | `include: ["pipelines"]` |
| `get_merge_request_conflicts` | `get_merge_request` | `include: ["conflicts"]` |
| `get_merge_request_notes` | `get_merge_request` | `include: ["notes"]` |
| `get_pipeline_jobs` | `get_pipeline` | `include: ["jobs"]` |
| `get_workitem_notes` | `get_work_item` | `include: ["notes"]` |
| `get_issue` | `get_work_item` | none |
| `create_issue` | `save_work_item` | `type_name: "Issue"` |

The tenth, `manage_pipeline`, is narrowed rather than replaced, so it's out of scope.

The MCP server already supports aliases (`tool_aliases` on a tool), and `get_job` already treats a call to its alias
`get_job_log` as `include: ["log"]`. What's missing is a general way for an alias to set arguments and to rename
them.

## Plan

A replaced tool goes through these steps ([decision 001](../decisions/001_fold_into_alias.md)):

1. **Unlist** the old tool, which is done for these nine.
1. **Declare** what replaces it, with `replaced_by` on the tool: the replacement and the arguments the old name
   implies. This is the "deprecated" state: `unlisted` alone only hides a tool, and some tools are hidden for other
   reasons. `replaced_by` also says what to use instead, so errors, the AI Catalog picker, governance and the
   `tool_call` log can all name the replacement. They read this one declaration instead of the lists kept by hand
   today.
1. **Fold** the old tool into the replacement. Delete the old code, add the old name to the replacement's
   `tool_aliases`, and give the alias its argument defaults and renames. A call to the old name with the old
   arguments still works.
1. **Remove** the alias under the MCP server's deprecation policy
   ([#634007](https://gitlab.com/gitlab-org/gitlab/-/work_items/634007), confidential), once nothing calls it and no
   saved agent or flow version stores the name ([decision 001](../decisions/001_fold_into_alias.md)).

A fold keeps the old name working for every caller, including AI Catalog agents that saved it. An agent resolves its
saved names when a session starts, without calling the tool, so a name with no alias is dropped with no error that
anyone can read. That's why the alias, not an error message, is what keeps a rename safe for agents.

### Checks for each fold

1. The replacement covers the old tool's arguments, output and pagination.
1. A change in output gets the notice that the MCP server's deprecation policy asks for
   ([#634007](https://gitlab.com/gitlab-org/gitlab/-/work_items/634007), confidential).
1. Calling the old name with the old arguments succeeds, in a spec.
1. When the old tool had an argument the replacement names differently, the error for the old argument names the new
   one, in a spec.
1. Governance identity: an admin rule on the old name applies to the replacement. The strictest rule wins, so
   denying `get_merge_request_conflicts` denies all of `get_merge_request`
   ([decision 009](../decisions/009_accept_widening_under_governance.md)). Before the fold ships, `ai_tool_rules` is
   checked for the groups this would affect.
1. The user documentation lists the old name as an alias of the replacement, and the release notes mention it.
1. Prompts and skills that GitLab ships and that name the old tool are listed for an update.

### What changes in `tools/list`

Aliases stay out of `tools/list`, as today. The one change is that a tool that replaces a native DAP tool carries
`com.gitlab/replaces` in `_meta` once that pair goes live ([decision 002](../decisions/002_pairs_in_meta.md),
[decision 007](../decisions/007_rollout_flags.md), [decision 011](../decisions/011_turn_on_each_pair.md)). Other
clients can ignore it.

## Related work

- [Epic &24001](https://gitlab.com/groups/gitlab-org/-/work_items/24001): consistency work across the catalog, such
  as identifiers, pagination and enum casing. It uses the same aliases and unlisting as its deprecation path.

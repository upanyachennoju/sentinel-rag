---
title: "MCP server SSoT for DAP tools ADR 009: Accept wider access when governance covers it"
description: "When an MCP tool can do more than the native tool it replaces, the wider access is accepted only where tool governance covers it."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

Some MCP tools do more than the tool they replace:

- Native `create_merge_request` can only create a merge request. `save_merge_request` creates and updates.
- `create_work_item` and `update_work_item` fold into `save_work_item`.
- Five vulnerability tools, such as `dismiss_vulnerability`, fold into `save_vulnerability`, which does all five.
- Facet folds, such as `get_merge_request_conflicts` into `get_merge_request`, give the whole broader tool.

An agent that selected only `create_merge_request` can update merge requests after the swap. AI Catalog agents that
saved an MCP alias, such as `create_merge_request`, already get the whole `save_merge_request` today.

## Decision

Accept the wider access for a pair or a fold when tool governance covers it:

- The old name is an alias of the new tool. Tool governance treats each alias that is a catalog tool name as an
  identity of the new tool, so an Always Ask or Always Deny rule on `create_merge_request` applies to every call to
  `save_merge_request`.
- Write tools aren't pre-approved, so the user still approves each write call unless an admin rule allows it.
- Tool governance pre-approves an MCP tool only when every native name it covers resolves to Allow, counting default
  rules as well as explicit ones. An Always Allow on `create_merge_request` alone doesn't pre-approve
  `save_merge_request`, which also updates. The rule is tracked in
  [#638777](https://gitlab.com/gitlab-org/gitlab/-/work_items/638777) (confidential).
- A facet fold covers only reads of the same resource, with the same permission as the old tool.

## Consequences

- DWS swaps only where tool governance is active ([rule 1](../_index.md#rules-that-apply-everywhere)), so a wider
  tool only replaces a native tool where a rule can apply to it.
- A pair that widens access, such as `create_merge_request` and `save_merge_request`, turns on only after the
  pre-approval rule above ships ([#638777](https://gitlab.com/gitlab-org/gitlab/-/work_items/638777), confidential).
- An admin who denied only `create_merge_request` also denies updates through `save_merge_request`. That's narrower
  than before, not wider.
- A rule on a facet name, such as `get_merge_request_conflicts`, carries over to the whole `get_merge_request`.
  Governance applies the strictest rule across a tool's name and its aliases
  ([`explicit_permission_for`](https://gitlab.com/gitlab-org/gitlab/-/blob/18c49b16b974d50620daf7f5c7a88daf11e51df4/ee/app/services/ai/tool_rules/resolution_service.rb#L112-140)).
  That can block more than the admin meant, but it never allows a call that one of the rules denies, or skips an
  approval that one of them asks for.
- Before a fold ships, `ai_tool_rules` is checked for the groups it would affect.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Restrict the new tool's arguments per agent, so an agent that picked `create_merge_request` can only create | Not built. The model calls the new tool by its own name ([decision 004](004_tool_name.md)), so the restriction would need rules scoped to tool arguments in governance. |
| Keep widening pairs off until such a restriction exists | Leaves the duplicates in place for the write tools, which are most of the pairs, with no date for the restriction. Governance already covers them. |

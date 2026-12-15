---
title: "MCP server SSoT for DAP tools ADR 001: Fold a replaced MCP tool into an alias"
description: "A replaced MCP tool's code is deleted and its name becomes an alias of the replacement, so old names and arguments keep working."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

The MCP server has tools that another tool replaces, such as `get_merge_request_diffs`, which
`get_merge_request` with `include: ["diffs"]` replaces. The old tools are unlisted, but their code still runs. Callers
store their names: AI Catalog agents save MCP tool names, scripts call them, and prompts mention them. An agent
resolves its saved names when a session starts, without calling the tool, so a name that no longer resolves is
dropped with no error.

## Decision

A replaced tool becomes an alias of the tool that replaces it:

- The old code is deleted.
- The old name goes into the replacement's `tool_aliases`, with the arguments the old name implies and any argument
  renames.
- The tool declares what replaces it once, with `replaced_by`. Unlisting, governance identity and the picker read that
  declaration.
- A call to the old name with the old arguments returns the same result as before.

An alias logs each call. It's removed under the MCP server's deprecation policy, approved in
[#634007](https://gitlab.com/gitlab-org/gitlab/-/work_items/634007) (confidential), once nothing calls it and no saved
agent or flow version stores the name.

## Consequences

- No data migration. Saved agents and flows keep their names.
- One alias entry per old name is the cost of keeping it.
- An alias needs argument defaults and renames, which the MCP server doesn't support in general yet.
- Governance applies the strictest rule across the replacement's name and aliases, so a deny on a facet name denies
  the whole replacement ([decision 009](009_accept_widening_under_governance.md)).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Remove the old names | Breaks saved agents silently, unless a data migration rewrites released agent versions, which Rails otherwise rejects. |
| Keep the old code and unlist it | Two implementations of one capability, which is what this work removes. |
| A `deprecated` flag on the tool | `replaced_by` carries the same fact plus what to use instead. |

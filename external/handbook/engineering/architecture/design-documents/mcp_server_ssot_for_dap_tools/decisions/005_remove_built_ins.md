---
title: "MCP server SSoT for DAP tools ADR 005: Rails removes replaced native tools, and old names keep working"
description: "Rails stops offering a native tool once an MCP tool replaces it, and DWS keeps the Python tool while a supported GitLab version needs it."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

Built-in tools are the native DWS tools that AI Catalog agents select by ID. The goal is that DAP gets its GitLab
tools from the MCP server, so a built-in tool that an MCP tool replaces should stop being offered and later be
removed. Removing it must not break the agents and scripts that use it.

## Decision

- Rails stops listing a replaced built-in tool, so the picker never shows it.
- A saved agent keeps the built-in tool IDs it was saved with. When a session starts, Rails sends the MCP tool that
  replaces each one next to it, and DWS swaps them by the same rule as Chat ([decision 002](002_pairs_in_meta.md),
  [decision 003](003_origin_rule.md)).
- From the agent's next session, anyone who can edit the agent sees a notice about the replacement on the agent's
  page. An API request that saves a replaced ID gets a warning that names the replacement. Nobody has to accept it.
  How the notice looks is open ([custom agents open questions](../consumers/ai_catalog_custom_agents.md#open-questions)).
- DWS keeps the Python tool for as long as it serves a GitLab version that doesn't deliver the MCP tool.

## Consequences

- No saved agent version is rewritten.
- An agent whose owner never acts still moves to the MCP tool, so it doesn't stop the native tool from being removed.
- A session that doesn't get the MCP tool keeps the native tool, as in Chat.
- Each pair needs an input schema check: if the MCP tool's arguments differ from the native tool's in a way that
  breaks calls, the pair needs argument mapping before it can turn on.
- Removing the Python tool from DWS waits until no supported GitLab version needs it.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep built-in tools available alongside MCP tools | DAP keeps offering two tools for one job. |
| Swap the tool without telling the user | The agent's tools change without its owner knowing. |
| The owner accepts each replacement | An agent whose owner never acts would keep the native tool, so it could never be removed. The API also has no way to ask. |
| Rails swaps the tool before the session starts | Rails can't tell whether the MCP tool will arrive, so a session that doesn't get it has neither tool. |

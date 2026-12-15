---
title: "MCP server SSoT for DAP tools ADR 008: Flows run MCP tools through Workhorse"
description: "Flows run MCP tools through Workhorse, as Chat does, so no new path is built."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

Flows don't get MCP tools today. A comment in one flow config says MCP tools can't run in a server-side flow because
they run on the client. That was the result, but the reason is that Rails doesn't send our MCP server to flows.

## Decision

MCP tools in flows run through Workhorse, the same way as in Chat. No new path is built.

## Consequences

- Since GitLab 18.7, a flow that runs in CI connects to DWS over the Workhorse websocket. Workhorse starts the MCP
  tools from the configuration Rails sends, and runs calls to them itself. It passes only tools it doesn't know to the
  client.
- What's missing is outside this plan: Rails doesn't send our MCP server to flows, and flow configurations can't name MCP
  tools. The [proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)
  covers both, and isn't merged.
- GitLab 18.6 and earlier connect from CI to DWS directly, so flows there get no MCP tools. The pairs
  in `_meta` need a newer GitLab version anyway.

## Alternatives considered

| Alternative | Why not |
|---|---|
| DWS calls the MCP server directly with the workflow token | A second path for the same calls, outside the Workhorse controls that apply to Chat. |

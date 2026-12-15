---
title: "MCP server SSoT for DAP tools ADR 004: The model sees the MCP tool's own name"
description: "After a swap, the model calls the MCP tool by its own name, and its description says which native tool it replaces."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

After a swap, the model calls the MCP tool. Prompts that GitLab ships and prompts that users write may still name
the native tool, for example "use `get_job_logs`". The MCP server resolves aliases on `tools/call`, but `tools/list`
leaves aliases out, and Workhorse routes only the names it saw in `tools/list`.

## Decision

The model sees the MCP tool under its own name, `gitlab_get_job`. DWS adds "Replaces `get_job_logs`." to the
description it gives the model, built from `com.gitlab/replaces`.

## Consequences

- Prompts that name the native tool still point the model at the right tool, so no prompt needs to change during the
  transition.
- The line is added by DWS, so other MCP clients never see it.
- When the native tool is removed, the prompts GitLab ships are updated to the new name.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Show the MCP tool under the native name | `tools/list` would have to list aliases per session, and chat consumers also add every registered MCP tool, so the model could see both names. |
| Rewrite prompts first | Saved agent versions can't be edited, and users' prompts aren't ours to change. |

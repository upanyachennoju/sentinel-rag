---
title: "MCP server SSoT for DAP tools ADR 003: Only one tool from our MCP server can replace a native tool"
description: "DWS replaces a native tool only with exactly one tool from our MCP server, so no other server or client can hide a native tool."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

DWS receives MCP tools from several sources. A swap removes a native tool that GitLab implements, so the tool that
replaces it must come from our MCP server. Today DWS can only tell whether a tool is `trusted` and whether it's
client-injected. Rails sets `trusted` on our MCP server, Orbit and the GitLab for Slack app's MCP server.

## Decision

Workhorse sends each tool's server and origin to DWS, in the contract change from
[#635112](https://gitlab.com/gitlab-org/gitlab/-/work_items/635112) (confidential), which this plan builds. DWS swaps a
native tool for an MCP tool only when all of these are true:

- Exactly one tool with that name arrived. DWS counts the tools as they arrive, before it registers them.
- Its server is our MCP server.
- Its origin isn't the client.
- It lists the native tool in `com.gitlab/replaces`.

Otherwise the native tool stays.

## Consequences

- A client or another server can't get a native tool removed by offering a tool with the same name.
- A GitLab version without the contract change sends neither the new fields nor `com.gitlab/replaces`, so no swap
  happens there.
- On a request that Workhorse didn't handle, DWS counts every tool as coming from the client, so no swap happens
  there. DWS tells these requests apart by their token: code that connects to DWS directly holds a token that DWS
  issued ([proposed ADR-005](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7550)).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Swap on the name alone | A name alone doesn't prove which server a tool came from. |
| Use `trusted` and the `gitlab_` name | `trusted` also covers Orbit and Slack, so the rule would depend on the name to rule them out. |

## References

- [#635112](https://gitlab.com/gitlab-org/gitlab/-/work_items/635112) (confidential)
- [Related issue (confidential)](https://gitlab.com/gitlab-org/gitlab/-/work_items/636570)

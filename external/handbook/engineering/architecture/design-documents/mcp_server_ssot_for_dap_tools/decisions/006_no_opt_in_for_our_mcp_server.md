---
title: "MCP server SSoT for DAP tools ADR 006: Our MCP server doesn't sit behind the MCP opt-in switches"
description: "As the first phase, the external MCP tools setting and the `mcp_client` flag stop blocking our MCP server's tools."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

Our MCP server's tools reach a DAP session only when the `mcp_client` feature flag
([rollout issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/572340)) is on for the user, which Rails checks, and
the top-level group has
[**Allow external MCP tools**](https://docs.gitlab.com/user/gitlab_duo/model_context_protocol/mcp_clients/#allow-external-mcp-tools)
(`duo_workflow_mcp_enabled`) turned on, which DWS checks. Both are off by default. The group setting was added for
third-party MCP servers that users configure in their IDE, before our MCP server's tools reached DAP. When it's off,
DWS [withholds every MCP tool](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/dcd33763fe2b27928095cd630f7516560fdb8fa4/duo_workflow_service/workflows/abstract_workflow.py#L685-710)
from the session. It still lets through the Duo CLI's own tools, and trusted tools from Orbit and the GitLab for
Slack app's MCP server.

[ai-assist!7058](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7058)
exempted Orbit, because a first-party MCP server shouldn't need the setting
([knowledge-graph#1036](https://gitlab.com/gitlab-org/orbit/knowledge-graph/-/work_items/1036)). It kept our MCP server
behind the setting without giving a reason. The Duo CLI's own MCP server had the same problem
([gitlab-lsp#3106](https://gitlab.com/gitlab-org/editor-extensions/gitlab-lsp/-/work_items/3106)), and
[ai-assist!7500](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7500)
exempted its tools too.
[ai-assist!7936](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/7936)
then exempted the GitLab for Slack app's MCP server. That leaves our MCP server behind the setting.

While the setting gates our MCP server, a group with it off never gets an MCP replacement, so its native tools can
never be removed.

## Decision

This is the first phase of the plan. No code removes a native tool until it ships:

- DWS exempts trusted tools from our MCP server from **Allow external MCP tools**, as it does for Orbit and the
  GitLab for Slack app's MCP server.
- `mcp_client` is on by default, or no longer applies to our MCP server.
- Phase 1 ships only where `duo_workflow_local_tool_governance`
  ([#613544](https://gitlab.com/gitlab-org/gitlab/-/issues/613544)) is on, so admins can limit our tools in every
  session before groups get them. Hosted DWS serves every instance, so DWS applies the exemption only in sessions
  where tool governance is active, the same check it makes before a swap
  ([decision 007](007_rollout_flags.md)). Rails turns `mcp_client` on by default only once
  `duo_workflow_local_tool_governance` is on by default.

The setting keeps applying to every other MCP server, such as servers that users configure in their IDE or add
through the AI Catalog. Orbit, the Duo CLI's own server and the GitLab for Slack app's MCP server stay exempt.

## Consequences

- In sessions where tool governance is active, groups with the setting off get all of our MCP server's tools,
  including tools that don't replace a native tool. An admin who wants to block them uses [tool governance](https://docs.gitlab.com/user/ai-governance/tool-governance/).
- Like the Orbit and Slack exemptions, this applies only on GitLab versions where Workhorse
  [clears `trusted` on tools a client sends](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257045). Older
  versions keep the native tools, which [rule 5](../_index.md#rules-that-apply-everywhere) already covers.
- Until both are done, the swap flag stays off by default
  ([decision 007](007_rollout_flags.md)).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep both switches and keep native tools for groups that have them off | Native tools could then never be removed. |
| Exempt only the MCP tools that replace a native tool | The setting would still hide the rest of our MCP server, which isn't external either. |

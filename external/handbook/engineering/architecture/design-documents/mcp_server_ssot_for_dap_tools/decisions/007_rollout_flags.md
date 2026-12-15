---
title: "MCP server SSoT for DAP tools ADR 007: One feature flag for the native tool swap"
description: "One feature flag turns the native tool swap on and off, and DWS turns off a single bad pair."
status: accepted
creation-date: "2026-10-28"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

Every consumer uses the same DWS swap, which keeps the native tool when the MCP tool doesn't arrive
([rule 1](../_index.md#rules-that-apply-everywhere), [decision 005](005_remove_built_ins.md)). While the Python tools
still exist, a session that doesn't swap works as it does today.

## Decision

- The flag rolls out only where `duo_workflow_local_tool_governance`
  ([#613544](https://gitlab.com/gitlab-org/gitlab/-/issues/613544)) is on. The DWS check in the next bullet makes sure
  every session that swaps is governed ([rule 1](../_index.md#rules-that-apply-everywhere)).
- One feature flag turns the swap on and off. The MCP server adds `com.gitlab/replaces`
  ([decision 002](002_pairs_in_meta.md)) only while the flag is on, so DWS needs no flag of its own. It swaps when the
  field arrives and the session's tool governance is active ([rule 1](../_index.md#rules-that-apply-everywhere)),
  because the flag and `duo_workflow_local_tool_governance` can roll out to different people.
- The flag swaps only the pairs set to `true` in `native_tool_swaps` ([decision 011](011_turn_on_each_pair.md)). A
  pair set to `true` is used only while the swap flag and `duo_mcp_tool_governance` are on. On GitLab.com, it goes
  live when the MR that sets it deploys if both are on, and otherwise when they turn on. Self-managed and Dedicated
  instances get it in the first GitLab release that includes the MR, if both are on there.
- To turn off one bad pair, DWS ignores `com.gitlab/replaces` for that native tool, so it stops leaving the native
  tool out. From the next turn, sessions have both tools again, as Chat does today. Hosted DWS
  [deploys on every merge to `main`](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/22eff5dacc4d95b0f0211b7a43dc8b9f6f06d928/.gitlab-ci.yml#L153-160),
  so this reaches self-managed and Dedicated instances that use it without a GitLab release.
- The flag stays off by default until the [rollout gates](../_index.md#rollout-gates) stop applying to our MCP server
  ([decision 006](006_no_opt_in_for_our_mcp_server.md)).

## Consequences

- One flag, with one rollout issue and one cleanup MR.
- A consumer can't be turned off on its own. The consumers turn on as their work lands: Chat first, custom agents once
  the Rails mapping ships, and foundational agents once their configurations list the MCP tools. A custom agent that
  selected a built-in tool with the same name as an MCP tool switches with Chat, because Rails already sends it both
  tools.
- Self-hosted DWS only gets a per-pair fix when it upgrades.
- After [rule 5](../_index.md#rules-that-apply-everywhere) removes a Python tool, its pair can't be switched back, and
  doesn't need to be.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A flag per consumer and a flag per pair | About 33 flags, each with a rollout issue and a cleanup MR. The consumer flags existed because custom agents had their own Rails swap and DWS had to tell the consumers apart. Moving the swap into DWS removed both reasons. |
| A flag per consumer and a flag per pair group | About 15 flags. They keep the option of turning off one consumer on its own, which the plan doesn't need. |
| Removing the alias as the only off switch | The alias also keeps the old name working for other callers, and a revert reaches self-managed and Dedicated instances only in a release. |

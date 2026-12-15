---
title: "Downstream consumers"
description: "How Duo Developer and other agents consume the Workplan for execution and validation."
status: ongoing
maturity: still defining
creation-date: "2026-04-16"
authors: [ "@fredericcaplette" ]
owning-stage: "~devops::plan"
toc_hide: true
---

Read more about SDD in [Spec-Driven Development](_index.md).

**Maturity: Still defining**

## Summary

The Workplan's value comes from being consumed by downstream agents. This page covers how Duo Developer implements a Workplan, and how validation against the Workplan could work later.

## Duo Developer handoff

When a Workplan exists, a user selects **Implement** on the Implementation widget or in the Workplan panel. This starts the Duo Developer flow (`developer/v1`) asynchronously, without opening Duo Chat ([issue 628801](https://gitlab.com/gitlab-org/gitlab/-/work_items/628801)).

A user can also select **Implement** in the **Plan** dropdown on a work item without a Workplan. This starts the Developer flow with the work item as context, using the same availability checks as the header **Implement** button, and does not turn on planning ([merge request 264754](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/264754)).

Duo Developer treats the Workplan as the primary specification. It uses the work item description and comments only for additional context. It also treats every point in the [readiness](readiness.md) feedback, including non-blocking ones, as a finding to resolve. For each point, it either resolves it or explains in the merge request description why it did not ([merge request 265980](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/265980)).

Prerequisites: Duo Agent Platform remote flows must be enabled. When the Developer flow is not configured, the **Implement** button is disabled with a tooltip ([issue 629904](https://gitlab.com/gitlab-org/gitlab/-/work_items/629904)).

The **Implement** button is hidden on closed work items in both the widget and the Workplan panel ([merge request 261747](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261747)). Starting the Developer flow also requires the CI flow permission. **Implement** is hidden from users who can't start CI flows, because the shared GitLab Duo flow action checks `createDuoWorkflowForCiAllowed` ([issue 644266](https://gitlab.com/gitlab-org/gitlab/-/work_items/644266)).

To prevent parallel implementations, **Implement** is hidden in the widget and the Workplan panel as soon as the work item has a Developer flow session, and comes back when that session is canceled. It also stays hidden while the sessions load or when loading them fails ([merge request 267709](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267709)).

The Implementation widget shows the implementation state ([issue 628976](https://gitlab.com/gitlab-org/gitlab/-/work_items/628976)). The `workplan_implementation_states` feature flag was removed, so the states show wherever the widget shows ([merge request 276582](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/276582)). The Workplan segment reads **Implementation in progress**, **Implementation failed**, **Implementation canceled**, or **Implementation complete** ([merge request 271514](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271514)). A Build segment shows the Build state, a session button while Duo works, and a link to the merge request ([merge request 271516](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271516)). A failed implementation offers **Try again** to the user who started the session. When **Try again** isn't available, **Implement** comes back, in addition to the canceled case above ([merge request 274113](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274113)).

**Update implementation** asks Duo Developer to update the existing merge requests after the Workplan changed. It is in a menu next to the Build segment. The menu shows when an open merge request is **Ready for review** or **In review**, no session is running, and the Workplan changed after the latest Developer flow session started. Duo pushes to the source branches of the open merge requests, and opens a new merge request for changes to work that is already merged ([merge request 274656](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274656), [merge request 274330](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274330)).

The backend computes the Build state. The AI session widget exposes the experimental `buildState`, `buildSession`, and `buildMergeRequests` fields, built only from the sessions and merge requests the user can read. A paused session counts as ended, and a locked merge request counts as open ([merge request 271740](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/271740)). The widget reads them in one request per work item instead of one per session ([merge request 277056](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/277056)). Refreshing the Build state when only its merge requests change is tracked in [issue 640372](https://gitlab.com/gitlab-org/gitlab/-/work_items/640372).

A Developer flow session started by a mention on a work item with a Workplan gets the Workplan in its goal, as an assign trigger already does. Duo follows the Workplan only when the request is to implement the work item. Otherwise, it uses it as context. A large Workplan uses the same inline limit and fetch fallback as the assign trigger ([merge request 275852](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/275852)). How much of the goal an inlined Workplan may take from the conversation is open in [issue 644540](https://gitlab.com/gitlab-org/gitlab/-/work_items/644540).

## Duo Review validation (deferred)

The Duo Review agent could validate merge request changes against the originating Workplan, using it as evaluation criteria. This depends on the [work item to merge request relationship](wi_mr_relationship.md). It is not part of the current epic.

Epic: [Workstream 1: MR spec enforcement](https://gitlab.com/groups/gitlab-org/-/work_items/21514)

## Merge check in MR (deferred)

Validating the Workplan at merge time as a merge check is not part of the current epic. It may be covered by the [Code Review Lifecycle Transformation](https://docs.google.com/document/d/1BsdLonLqNyB0QSdEiUaJJ5GNQLkr-gKx_uQNTApdfCA/edit?tab=t.0) initiative instead of SDD.

## API surface

Downstream agents read the Workplan through the work item GraphQL API and the MCP work item tools. See [Workplan](workplan.md#api-surface).

## Structured vs raw Markdown

Downstream agents consume the Workplan as raw Markdown. If the Workplan evolves to a richer structure, such as sections, acceptance criteria, or test cases, serialization and backward compatibility will need to be addressed.

## Decisions

| Date | Decision | Who |
| ---- | -------- | --- |
| 2026-04-17 | The Workplan format consumed by downstream agents is **Markdown** (not YAML or structured JSON). Markdown is human-readable, already the common format of GitLab descriptions, and avoids serialization overhead for consumers. | @fredericcaplette |
| 2026-09-23 | **Implement** runs Duo Developer asynchronously instead of opening Duo Chat. | WS-7 |

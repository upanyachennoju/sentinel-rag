---
title: "Work item to merge request relationship"
description: "Design for the bidirectional link between work items and merge requests required by SDD."
status: ongoing
maturity: not for now
creation-date: "2026-04-16"
authors: [ "@fredericcaplette" ]
owning-stage: "~devops::plan"
toc_hide: true
---

Read more about SDD in [Spec-Driven Development](_index.md).

**Maturity: Not for now**

This design is deferred. It is not part of the current [parent epic](https://gitlab.com/groups/gitlab-org/-/work_items/22445). It is kept for when Duo Review validation or merge checks against the Workplan are picked up.

## Summary

SDD requires a first-class, bidirectional relationship between work items and merge requests. The Workplan lives on the work item. Duo Developer and Duo Review operate on the merge request. Without a strong link, downstream agents cannot reliably find the Workplan they should follow or validate against.

## Current state

Today the work item to merge request link is loose:

- **Closing references**: A merge request description containing `Closes #123` adds a closing reference.
- **Mentioned reference**: When a comment links to an issue, it adds a `Mentioned` reference.
- **No programmatic lookup**: There is no reliable API to ask "given this merge request, what is the originating work item and its Workplan?"

In the current iteration, the Duo Developer handoff from a work item links the merge request through the work item's **Development** section. Showing the merge request status on the Implementation widget is part of [WS-2](https://gitlab.com/groups/gitlab-org/-/work_items/22703).

## What SDD needs

1. **Duo Developer** starts a coding session from a work item. The resulting merge request must be automatically linked back to that work item.
1. **Duo Review** receives a merge request and needs to fetch the originating Workplan. It must be able to traverse merge request, linked work item, and Workplan in a single, deterministic path.
1. **Merge checks** may eventually validate the merge request against the Workplan. This requires the link to be queryable on the merge request page.

## Proposed approach

Strengthen the existing work item to merge request association so it is:

- **Automatic**: When Duo Developer creates a merge request from a work item, the link is created as part of the flow.
- **Explicit**: The relationship can be created or removed through the API and the UI.
- **Bidirectional**: Queryable from both the work item side (`workItem.mergeRequests`) and the merge request side (`mergeRequest.workItems`).
- **Typed**: Distinguishable from other merge request references, for example "created by agent from this plan" and "manually linked".

The exact data model (extending the existing `MergeRequestsClosingIssues` table, a new association table, or work item links) is TBD.

## Downstream impact

- [Downstream consumers](downstream_consumers.md): Duo Review validation and merge checks depend on this link.

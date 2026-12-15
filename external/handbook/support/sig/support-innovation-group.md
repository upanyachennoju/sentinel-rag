---
title: Support Innovation Group (SIG) Workflow and Approval Process
description: This page describes the Support Innovation Group (SIG) workflow and approval process for submitting, reviewing, and approving ideas.
---

## Overview

Ideas are submitted as an RFC (Request for Comments) under STM (Support Team Meta) work items using the RFC template and may propose a completely new tool or process, or improvements to an existing one. MRs are included in this scope if they contain updates to the process.

Every idea passes through an initial SIG review, an investment assessment, and a scope-driven approval path before moving to implementation planning. The approval path depends on scope: global or substantially-changing ideas require global senior leader sign-off; regional ideas require regional leaders approval with global leaders notified.

## SIG Work Item Intake & Lifecycle Process

All Support change requests, projects, and AI tooling work **start with SIG (Support Innovation Group)**.

## Intake

- Requests are submitted through the **Support intake request**.
- Every work item must include:
  - **Requirements**
  - **Impact to Support**
  - **RFC** (where needed)
- The **SIG lead** assigns and tags each request by type: `SIG`, `Change`, `Project`, or `AI Tooling`.

## Lifecycle and Tags

| Stage | Tag | What happens |
|---|---|---|
| New request | `SIG_New`, `SIG_Decision_Needed` | Request is confirmed fully ready for Leadership review and prioritization. |
| Approved | `Triage` | Leadership approves moving forward; request moves to Triage. Leadership is then asked to **Prioritize**. |
| Prioritized | `SIG_In_Process` | Once prioritized by Leadership, request moves to In Process. |
| Rejected | `Blocked` | Request moves to Blocked and the SIG team notifies the requestor. |
| Ready for testing | `Validated_Move_Forward` | FR created and CSS notified that the item is ready for testing. |
| Testing complete | `Validated_Ready_For_Release` | Item is mapped to a Release with CSS. |

## Stage Details

### 1. Review and Decision

1. The request is tagged `SIG_New` and `SIG_Decision_Needed`.
2. Leadership reviews and is asked to **Approve or Reject** the proposed change/project.
   - **Approved:** the request moves to **Triage** (tag: `Triage`). Leadership is then asked to **Prioritize** so work can move ahead.
   - **Rejected:** the request moves to **Blocked** (tag: `Blocked`) and the SIG team notifies the requestor.

### 2. In Process

Once Leadership prioritizes the request, it moves to **In Process** (tag: `SIG_In_Process`).

- A SIG team member is assigned and works with the **Requestor**, who is the **DRI** of the request.
- A timeline is assessed, and a solution is evaluated with **CSS** (Feature Request).
- The SIG team lead works with CSS to plan the work item onto the **CSS Roadmap** (Capacity Planning).
- Dates and timelines are aligned to the work item so Leadership is aware of the path forward.

### 3. Progression and Handoff to CSS

1. The SIG team member and DRI progress the work item.
2. When the request is ready, the SIG team member creates an **FR** (copying the DRI).
3. CSS is notified that the work item is ready for **testing**.
4. The work item is tagged `Validated_Move_Forward`.

### 4. Testing and Release

1. CSS notifies the SIG team that the work item is ready for testing.
2. Once testing is completed, the item is tagged `Validated_Ready_For_Release`.
3. The work item is mapped to a **Release** with CSS.

### 5. Communication

The SIG team communicates the release to all of Support via **Slack** and **SWIR**.

## Flow Summary

```text
Support Intake Request
        ↓
SIG Lead assigns & tags (SIG / Change / Project / Tooling)
        ↓
SIG_New + SIG_Decision_Needed
        ↓
Leadership: Approve or Reject
   ├── Rejected → Blocked → SIG notifies requestor
   └── Approved → Triage → Leadership Prioritizes
                      ↓
               SIG_In_Process
   (SIG member + DRI; timeline, CSS roadmap & capacity planning)
                      ↓
        FR created (copy DRI), CSS notified
                      ↓
            Validated_Move_Forward
                      ↓
               CSS Testing
                      ↓
        Validated_Ready_For_Release
                      ↓
           Mapped to Release with CSS
                      ↓
     Communicated to Support (Slack, SWIR)
```

### SIG Lifecycle

![SIG Lifecycle: an end-to-end view of the SIG process from idea submission through approval to implementation planning](/images/support/assets/sig_lifecycle.png)

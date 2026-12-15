---
title: "Governed Change: From Intent to Consistent System"
description: "Design for a governed change lifecycle in which durable knowledge updates carry the same completion obligation as implementation, across one or several repositories."
status: proposed
creation-date: "2026-09-15"
authors: [ "@dmishunov" ]
coaches: [ "@eduardobonet" ]
dris: [ ]
owning-stage: "~devops::ai-powered"
participating-stages: []
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

<!-- This renders the design document header on the detail page, so don't remove it-->
{{< engineering/design-document-header >}}

## Table of Contents

- [Summary](#summary)
- [Motivation](#motivation)
  - [Goals](#goals)
  - [Non-Goals](#non-goals)
- [1. How the lifecycle fits together](#1-how-the-lifecycle-fits-together)
  - [1.1 Worked example](#11-worked-example)
- [2. Terminology and principles](#2-terminology-and-principles)
- [3. Artifacts and authority](#3-artifacts-and-authority)
- [4. Authority discovery and change governance](#4-authority-discovery-and-change-governance)
- [5. Manifest contracts and examples](#5-manifest-contracts-and-examples)
- [6. Planning and execution](#6-planning-and-execution)
- [7. Review and governance amendment](#7-review-and-governance-amendment)
- [8. Consistency validation](#8-consistency-validation)
- [9. Multi-repository coordination](#9-multi-repository-coordination)
- [10. Completion and durable knowledge](#10-completion-and-durable-knowledge)
  - [10.1 Completion conditions](#101-completion-conditions)
  - [10.2 Initial System-spec seeding](#102-initial-system-spec-seeding)
  - [10.3 System-spec maintenance and consolidation](#103-system-spec-maintenance-and-consolidation)
  - [10.4 Adoption modes](#104-adoption-modes)
- [11. Implementation boundaries](#11-implementation-boundaries)
- [Relationship to the DAP Software Factory](#relationship-to-the-dap-software-factory)
- [Alternative Solutions](#alternative-solutions)
- [Links](#links)

## Summary

**This document defines a change lifecycle that treats durable knowledge as part of a change, not as follow-up work.** A change is finished when its code, its tests, the specifications, the architecture documents, and the decision records agree about the system that now exists.

**The problem: drift.** Durable knowledge guides the next change. When the implementation moves and the knowledge does not, later changes are planned against a system that no longer exists. A documentation task queued for later does not close that gap, because it competes with feature work and loses.

**The proposal.** The suggested lifecycle discovers the knowledge that governs a change. It decides which artifacts must change. It plans the work, and it validates the result. A change owes knowledge updates, and those updates carry the same obligation as the code: the same plan covers them, the same review checks them, and the same validation applies. The change is not complete until they land.

**What this means for a team.**

- Every change starts by reading the documents that govern it, and ends by updating the ones it made wrong. Knowledge work is never queued for later.
- An agent or a person who goes beyond the planned scope needs an explicit approval, recorded in the plan.
- A change across several repositories is one unit. It completes when the last MR merges, and only after a check against the merged result.

**The cost is real.** Each change carries its own knowledge work. A rejected scope expansion, exhausted review, or a failed consistency check stops the change and waits for a human.

**The effect.** Coverage grows from the behavior each change touches, as a by-product of ordinary work. Adoption therefore needs no upfront project to specify the whole system. Each governed change leaves the next one more reviewed obligation and less to infer from code.

**What this document defines.** The workflow, the artifact responsibilities, and the completion rules, for changes in one repository and across several. This document does not define the delivery loop that executes a change. It wraps such a loop, as [Relationship to the DAP Software Factory](#relationship-to-the-dap-software-factory) describes. The lifecycle runs through merge. This document does not assert implementation or deployment status. [Section 11](#11-implementation-boundaries) bounds the choices that still need a specification.

## Motivation

Durable knowledge is useful only while it is true. An architecture document can describe boundaries the system no longer has. A specification can describe behavior the code stopped honoring. Both are worse than no document, because humans and agents plan against them in good faith.

Maintenance as a separate, later activity has a predictable failure mode. The implementation merges. The follow-up documentation task does not. The divergence then compounds until someone builds on top of it.

That pressure grows as more changes are planned and executed by agents, because durable knowledge is the context they read. Its accuracy is no longer team hygiene. It is an input to correctness.

The claim is testable. As coverage of an affected part of the system rises, the cost of discovering what governs a change must fall, and the resulting plans must hold up better under review. Both are measurable: instrument discovery cost and review outcomes for each change. A lifecycle that does not show the effect is not delivering its main benefit.

### Goals

- Give required knowledge updates the same completion obligation as implementation. A change cannot complete if its specifications, architecture, or decision records are left behind.
- Keep the knowledge that governs a change separate from the knowledge that must change, so that context can constrain the work without causing unnecessary edits.
- Resolve deviations explicitly. Corrective findings go to a bounded review loop. Scope expansion needs governance approval, recorded in the plan.
- Validate the result against the intent, the specifications, and the architectural direction. Validate it before publication, and again against the state that merges.
- Make adoption possible without an upfront project to specify the whole system. Seed coverage from the behavior each change touches.
- Make durable knowledge accumulate as a by-product of governed change, so that later discovery reads reviewed obligation instead of re-deriving it from code.
- Treat a change that spans several repositories as one unit of completion.

[Section 10.1](#101-completion-conditions) restates these goals as the conditions a change must satisfy before it counts as complete. Those conditions are the test of whether the design works.

### Non-Goals

- Deployment and release management. The lifecycle ends at merge. A merge does not show that a change is deployed or active in production.
- A particular AI model, agent framework, or validation engine.
- Scheduling and coordination between concurrent execution streams.
- Automated consistency repair.
- Atomic merges across repositories, which are not available. [Section 9.3](#93-validation-timing-and-final-verification) describes the consequences.
- The implementation mechanisms bounded in [Section 11](#11-implementation-boundaries). Each needs its own specification.

## 1. How the lifecycle fits together

The diagram shows the knowledge cycle: a change reads durable knowledge, produces code and knowledge updates, and the merged result becomes the knowledge that the next change reads. [Section 2](#2-terminology-and-principles) defines the terms that the diagram uses. Review, validation, and the merge order are one node here. The sections below expand them, each with its own diagram.

```mermaid
flowchart TB
    subgraph INTENT["Change intent"]
        WI["Change-spec (Work Item Description)"]
    end

    subgraph KNOWLEDGE["Durable system knowledge"]
        SPEC["System-spec"]
        ADD["Architecture Design Document"]
        ADR["Architecture Decision Records"]
    end

    subgraph EXECUTION["Change planning"]
        DISC["authority-discovery"]
        GOV["change-governance"]
        PLAN["Workplan, including Change Set"]
    end

    subgraph RESULT["Resulting system"]
        CODE["Code and tests"]
        UKNOW["New or updated System-spec, ADD, ADR"]
    end

    WI --> DISC
    SPEC -.->|Behavioral constraints| DISC
    ADD -.->|Architectural constraints| DISC
    ADR -.->|Decision context| DISC

    DISC -->|Authority Context Manifest| GOV
    GOV --> PLAN
    PLAN --> |If required by Change Set| CODE
    PLAN --> |If required by Change Set| UKNOW
    CODE --> GATE["Review, validation, merge"]
    UKNOW --> GATE
    GATE -->|Updates| SPEC
    GATE -->|Updates| ADD
    GATE -->|Updates| ADR
    RESULT -.->|Implementation context| DISC
```

**Reading the diagram.**

- Solid arrows show the main flow or an output.
- Dashed arrows show context rather than a step. Discovery reads the durable knowledge as context. Later changes read the resulting repository as implementation context.
- An arrow to an artifact is not a mandatory creation step. A change updates the artifacts its Change Set requires.
- Each group matches a subsection of [Section 3](#3-artifacts-and-authority).

### 1.1 Worked example

The example follows one change through the diagram. Each step names the section that defines it. [Section 5](#5-manifest-contracts-and-examples) shows the manifests of this example. The scenario is illustrative.

In this scenario, `product/foo#12345` changes context-policy evaluation, and it changes a significant decision about where that evaluation happens. The change stays within the ADD's architectural direction, so the ADD provides context and needs no edit.

1. **Describe intent.** Record desired behavior, scope, and acceptance criteria in the Work Item. This serves as the Change-spec. See [Section 3.1](#31-change-spec-work-item-description).
2. **Discover authority.** Identify the policy System-spec, context-management ADD, evaluation-location ADR, and a superseded ADR retained for history. See [Section 4.1](#41-authority-discovery).
3. **Govern the change.** Read those candidates and select implementation, the System-spec, and the affected decision record for the Change Set. Determine the required ADR creation or supersession action. See [Section 4.2](#42-change-governance).
4. **Plan and execute internally.** Specify actions, validation, and merge order in the Workplan. Produce the proposed changes in the participating repository checkouts in the CI workspace. See [Section 6](#6-planning-and-execution).
5. **Review the aggregate candidate.** The original executor addresses findings from the internal review loop. Unresolved findings escalate. If review finds proposed changes beyond the governed scope, `governance-amendment` either approves them and updates the Workplan, or rejects them and escalates. See [Section 7](#7-review-and-governance-amendment).
6. **Run internal consistency.** Check outcome, local, and architectural consistency before publication. Failure escalates; success permits publication. See [Section 8](#8-consistency-validation).
7. **Publish and independently review MRs.** Push the branches, open the MRs, and enrich the Change Set with `product/foo!100`, `governance/specs!45`, and `architecture!77`. Under code-last ordering, MR 100 is the coordinator. Complete independent MR review and get MRs 45 and 77 merged. See [Section 9](#9-multi-repository-coordination).
8. **Run final consistency.** In MR 100, check the actual integrated System-spec and ADR changes together with the proposed code/tests and applicable unchanged authority. Failure escalates and leaves MR 100 unmerged. See [Section 9.3](#93-validation-timing-and-final-verification).
9. **Complete the Change Set.** After final consistency passes, merge MR 100. All participating changes have now completed. See [Section 10.1](#101-completion-conditions).

The resulting System-spec and the applicable decision records are durable context for the next change. The Change-spec and Workplan keep the intent, the approved scope, and the participating MR references as the historical record.

## 2. Terminology and principles

This document uses these terms:

| Term | Meaning |
| --- | --- |
| Work Item | The GitLab artifact (either issue or task) containing the intent for a change. |
| Change-spec, Short-lived spec | Work Item's Description. A collaborative short-lived Specification. States what should change and why. It holds the scope and the acceptance criteria. It is the reference for the outcome while the change is active, and history after the change completes. |
| Workplan | The plan for how the change is implemented. It covers code, migrations, knowledge updates, validation, and merge order. It lives with the Change-spec on the Work Item. |
| Change Set | The part of the Workplan that lists the artifacts that must change. It gains MR references after the MRs open. It is the unit of completion. |
| System-spec, long-lived spec | A long-lived Specification. States what must be true now, within its stated coverage. System-specs live in git and benefit from the built-in change-history. |
| ADD | An Architecture Design Document. States where the architecture is going. |
| ADR | An Architecture Decision Record. States why a significant decision was made. |
| Durable knowledge | The documents that outlive changes and govern future ones: System-specs, ADDs, and ADRs. |
| Candidate | The proposed changes together with the unchanged context (code, Durable knowledge, etc.) that still applies. Review and validation always read a candidate, never the code alone. |
| Resulting system | The integrated repository state under validation. |
| Executor | The agent or person that performs the planned work and addresses review findings. |
| Execution stream | One execution instance, with its own workspace. |
| Coordinator MR | The last MR to merge in a change. It hosts the final consistency check. With one MR, that MR is its own coordinator. |
| Escalation | A blocked state that waits for a human. It is recorded as a comment on the Work Item. It is not a failure, and it is not an automatic retry. |

Five principles govern the design:

1. **Intent remains the outcome reference.** The Work Item's intent scope and acceptance criteria guide planning and validation under execution. Completed Change-specs and Workplans are historical records.
2. **Durable knowledge governs future work.** Active specifications, architectural direction, and decision records provide continuing context for future work.
3. **Governing context and required changes are distinct.** An artifact can govern a change without being modified by it. Discovery therefore finds more artifacts than the Change Set contains.
4. **Deviations must be resolved explicitly.** The original executor addresses intent and implementation findings in internal review. Scope expansion needs governance approval and an updated record in the Workplan.
5. **The Change Set is the unit of completion.** Every participating change and every validation obligation must be satisfied.

See [Section 3](#3-artifacts-and-authority) for artifact responsibilities and [Section 10.1](#101-completion-conditions) for the completion conditions.

## 3. Artifacts and authority

### 3.1 Change-spec: Work Item Description

The Change-spec answers **"What should change and why?"** It records the requested outcome, the scope, the rationale, and the acceptance criteria. People can collaborate on it as a short-lived specification of the intent.

During the change, it is the reference for outcome validation. After completion, the Change-spec explains what was intended. The resulting durable system knowledge describes current behavior.

### 3.2 Durable system knowledge

| Artifact | Question | Responsibility | Location | Update rule |
| --- | --- | --- | --- | --- |
| System-spec | What must be true now? | Current behavior and invariants within explicit coverage | Within an implementation project or in a separate repository shared across projects | Create or extend for missing coverage of affected behavior; update when governed behavior or invariants change |
| Architecture Design Document, or ADD | Where are we going? | Architectural direction and constraints | Within an implementation project or in a shared architecture repository | Update when architecture changes |
| Architecture Decision Record, or ADR | Why did we decide this? | Rationale for significant decisions | Next to the relevant ADD or System-spec | Add or supersede when significant decisions change |

An ADD can state intended direction. An **active System-spec** describes the _current_ behavioral contract for the system state it covers. A **candidate System-spec** describes the _proposed_ contract.

Validation uses the architectural constraints and planned transitions that apply. It must not assume that every future architectural objective is already implemented.

An ADR explains a decision. It does not replace the System-spec or the ADD that describes the resulting behavior or architecture.

ADRs provide decision context for System-specs and ADDs. Active records govern the decisions that apply. Superseded records can explain history. Discovery finding a superseded record does not make it a current requirement.

Lifecycle status has more values than active and superseded. An ADR can also be rejected or reversed, and an ADD can be abandoned. Such a record can still govern a change. For example, a rejected ADR can stop a change from proposing the rejected approach again. The status records where the artifact is in its lifecycle. Whether the artifact governs a change is a judgment for that change, recorded as its relevance ([Section 5.1](#51-field-meanings)).

### 3.3 Change planning: Work Item Workplan

The Workplan answers **"How will we implement it?"** It covers the implementation, the migrations, the required updates to durable artifacts, and the validation. If the change needs several MRs, the Workplan also states the merge order.

The Change Set is part of the Workplan. It identifies the artifacts that must change and records approved scope amendments. It gains MR references after internal validation passes and the MRs are published. [Section 5](#5-manifest-contracts-and-examples) defines that lifecycle.

### 3.4 Resulting system: Code, tests, and change history

Code implements behavior. Tests provide evidence about that behavior. Both are inputs to discovery and part of the candidate result checked for consistency.

The Change-spec and Workplan are references only while the change is active. After the change completes, they record what was intended, not how the system behaves. The current system behavior is described by Durable system knowledge.

### 3.5 Authority horizon

Two kinds of record outlive the work that produced them:

| Record | Horizon | Authority over future work |
| --- | --- | --- |
| Change records: the Change-spec, the Workplan, and the participating MRs | Outlive the run, and remain as history once the change completes | None, as [Section 3.4](#34-resulting-system-code-tests-and-change-history) describes |
| Durable knowledge: System-specs, ADDs, and ADRs | Outlive every change that touched them | Authoritative, within their stated coverage |

The distinction decides where knowledge for later changes must live. An observation on a Work Item is not durable knowledge. The Change-spec becomes history when the change completes, so later changes do not read it. Discovery reads durable knowledge because only that tier keeps its authority. [Section 10.2](#102-initial-system-spec-seeding) covers a change that touches behavior no System-spec covers.

## 4. Authority discovery and change governance

Context gathering has two stages. Their responsibilities stay distinct, even when both run inside the same planning process.

| Stage | Question | Reads | Produces |
| --- | --- | --- | --- |
| `authority-discovery` | What knowledge governs this change? | Change-spec links, artifact metadata and relationships, status and supersession, existing system context | Authority Context Manifest (See [Section 5.2](#52-authority-context-manifest)) |
| `change-governance` | What artifacts must change? | Change-spec and the actual contents of candidate governing artifacts | Change Set (See [Section 5.3](#53-change-set-after-governance)), applicable governing context, and merge-order requirements |

### 4.1 Authority discovery

Discovery reads frontmatter metadata, explicit Change-spec links, artifact IDs and relationships, and lifecycle status. It locates candidate authority. It _does not_ read every artifact in full.

The Authority Context Manifest records why each candidate is relevant: `required`, `architectural-context`, `conditional`, or `historical`. [Section 5.1](#51-field-meanings) defines each value. A relationship search capability can support this stage. This document does not require a specific search product.

Discovery judges only the relevance, the reason, and any condition of each candidate. The identity and lifecycle fields (`id`, `type`, `project`, `path`, and `status`) come from the artifact's own metadata, never from inference. An artifact that the Change-spec links explicitly is always in the manifest.

Discovery is deliberately coarse. It must keep the provenance and lifecycle distinctions that governance needs to assess a candidate.

### 4.2 Change governance

Governance reads the contents of each candidate in the Authority Context Manifest. It decides which candidates constrain the change, and which ones must be modified. If that reading reveals authority that discovery may have missed, governance returns to discovery for more context. Discovery reads only metadata, so governance can also read that metadata itself. The return is a capability, not a loop that a runtime must build into its control flow.

Either way, governance records each artifact that it adds, and why the artifact may govern the change. A reader can then tell it from the artifacts that discovery found. A runtime that builds the return as a loop sets a limit on the number of returns. At the limit, governance completes the Change Set with the authority it has, and records the unresolved candidates in the Workplan.

If no System-spec covers the affected behavior, governance adds a scoped System-spec to the Change Set, as a new document or as an extension. Missing coverage is a planning decision. It is not a requirement to reconstruct the whole system before the work can start.

Governance therefore runs even when the Authority Context Manifest is empty. In a project that has no durable knowledge yet, the first governed change seeds the first System-spec.

Use an existing System-spec when its scope fits the behavior. Create a new System-spec only when no suitable artifact exists. This applies to changed behavior and to preserved behavior that the change touches. [Section 10.2](#102-initial-system-spec-seeding) defines the seeding and scope rules.

Its outputs must let planning distinguish:

- Artifacts that govern the change and remain unchanged.
- Artifacts that need updates or creation.
- Significant decisions that need new or superseding records.
- Repository changes and any safe ordering constraints.

The Change Set lists the artifacts that must change. Context that is not in the Change Set might still constrain the work.

The Change Set is not a prediction that has to hold. [Section 7](#7-review-and-governance-amendment) covers scope that execution discovers, and governance amends the Change Set to record it. [Section 6](#6-planning-and-execution) covers planning.

## 5. Manifest contracts and examples

The Authority Context Manifest and the Change Set Manifest share the `artifacts` collection name and the identity fields. Their purpose differs:

| Manifest | Represents | Producer | Consumer |
| --- | --- | --- | --- |
| Authority Context Manifest | Knowledge relevant to governing a change, including conditional and historical context | `authority-discovery` | `change-governance` |
| Change Set Manifest, shortened to Change Set | Artifacts that must change to complete the intent | `change-governance`; later enriched during execution | Planning, execution, review, coordination, and validation |

A Change Set can include implementation, and it can include new artifacts that the authority manifest does not list. The Change Set is therefore not a filtered copy of the Authority Context Manifest. Read more in [Section 7](#7-review-and-governance-amendment).

Both manifests are part of the change record. Review and consistency validation read the applicable authority later, and an execution workspace does not outlive its run. The Authority Context Manifest therefore stays with the Work Item, like the Workplan that holds the Change Set.

### 5.1 Field meanings

| Field | Meaning |
| --- | --- |
| `work_item` | Reference to the Work Item whose intent is being addressed. A full reference names its project, such as `product/foo#12345` |
| `id` | Logical artifact identifier; retained across the two manifests when referring to the same artifact. It stays the same when the artifact is moved or renamed |
| `type` | Artifact kind; the examples use `spec`, `add`, `adr`, and the implementation grouping `code-tests` |
| `project` | Project containing the artifact or implementation |
| `path` | Artifact path within that project, where applicable |
| `status` | Lifecycle status, copied from the artifact's metadata. Values depend on the artifact type; examples include `active`, `superseded`, `rejected`, and `reversed` |
| `relevance` | Relationship to the change: `required`, `architectural-context`, `conditional`, or `historical`. The next table defines each value |
| `reason` | Explanation of relevance. Every Authority Context Manifest entry has one, so that governance and review can see why each artifact was considered. In the Change Set, it says what about the artifact must change, so that planning can state the action |
| `condition` | Condition under which a conditional authority entry applies |
| `mr` | Merge request ID within `project`. Added after MR creation |

The relevance values:

| Relevance | Meaning |
| --- | --- |
| `required` | The artifact states behavior, an invariant, or a decision that the change must satisfy, or that the change must update |
| `architectural-context` | The artifact states an architectural direction or a constraint that the change must fit, but the change does not alter what the artifact describes |
| `conditional` | The artifact governs the change only if a condition holds. `condition` states that condition |
| `historical` | The artifact explains history, not a current requirement. A superseded artifact is always historical |

Relevance does not decide whether an artifact changes. Governance decides that, so a `required` artifact can stay unchanged.

YAML and JSON are two encodings of the same information. The examples define the payload. Schema validation and extension fields are implementation details; [Section 11](#11-implementation-boundaries) lists them.

The examples do not imply one MR per artifact. Several artifacts in one project can share an MR.

### 5.2 Authority Context Manifest

```yaml
authority_context:
  work_item: product/foo#12345

  artifacts:
    - id: ai-context-policy
      type: spec
      project: governance/specs
      path: specs/context-policy.md
      status: active
      relevance: required
      reason: owns ai-context/rule-precedence

    - id: ai-context-management
      type: add
      project: architecture
      path: adds/context-management.md
      status: active
      relevance: architectural-context
      reason: owns client/backend policy boundary

    - id: policy-evaluation-location
      type: adr
      project: architecture
      path: adrs/policy-evaluation.md
      status: active
      relevance: conditional
      reason: owns where policy evaluation runs
      condition: boundary-changes

    - id: server-side-policy-v1
      type: adr
      project: architecture
      path: adrs/server-side-policy-v1.md
      status: superseded
      relevance: historical
      reason: first evaluation-location decision, now superseded
```

Governance must assess the conditional ADR if the boundary changes. The superseded ADR is listed for history, not as current authority.

### 5.3 Change Set after governance

```yaml
change_set:
  work_item: product/foo#12345

  artifacts:
    - id: implementation
      type: code-tests
      project: product/foo
      reason: implements the new context-policy evaluation

    - id: ai-context-policy
      type: spec
      project: governance/specs
      path: specs/context-policy.md
      reason: rule precedence changes with the new evaluation

    - id: policy-evaluation-location
      type: adr
      project: architecture
      path: adrs/policy-evaluation.md
      reason: the decision about where evaluation runs changes
```

In this example of the Change Set Manifest there is no ADD entry, as defined in the Authority Context Manifest example above. This means that ADD stays governing context and needs no edit. The historical (`superseded`) ADR also stays outside the Change Set. Governance has selected three artifacts for change: the implementation, the System-spec, and the evaluation-location decision record. Two of these entries come from the Authority Context Manifest and were confirmed as relevant. The `implementation` entry comes from the execution context (representing the current project the manifest is generated for) rather than from discovery. That entry carries no path because the affected files are a planning outcome.

**Why the `implementation` entry isn't part of the Authority Context Manifest?** The `code-tests` entries represent code and code is never authority. Hence it's not part of the Authority Context Manifest.

When a significant decision changes, the action is to add or supersede an ADR, as [Section 3.2](#32-durable-system-knowledge) describes. A manifest entry names the affected artifact. It does not say whether to create, update, or supersede a file. The Workplan states that action.

**Applicable governing context.** Governance also records the candidates that constrain the change and stay unchanged. In the example above, that is the ADD. Each entry keeps the identity fields and the `status`, with a `reason` that says what the artifact requires of the change. An artifact that is not in force, such as a rejected ADR, is a limit: the change must not bring back what it describes. Planning reads this context with the Change Set. Review and consistency validation read it later, so it stays with the Work Item, like both manifests.

### 5.4 Change Set after MR creation

```yaml
change_set:
  work_item: product/foo#12345

  artifacts:
    - id: implementation
      type: code-tests
      project: product/foo
      reason: implements the new context-policy evaluation
      mr: 100

    - id: ai-context-policy
      type: spec
      project: governance/specs
      path: specs/context-policy.md
      reason: rule precedence changes with the new evaluation
      mr: 45

    - id: policy-evaluation-location
      type: adr
      project: architecture
      path: adrs/policy-evaluation.md
      reason: the decision about where evaluation runs changes
      mr: 77
```

The project and MR ID together locate a participating change. Recording those IDs against the artifacts already in the Change Set is MR enrichment. It happens after internal review and the first consistency check pass, as described in [Section 9.3](#93-validation-timing-and-final-verification). Each participating MR also links back to the Work Item and Workplan. Enrichment records where each approved change lives. It does not add, remove, or re-scope artifacts. Changing the governed scope follows [Section 7](#7-review-and-governance-amendment).

The Workplan also records the merge order and the coordinator. These examples do not prescribe how to serialize either.

## 6. Planning and execution

Planning turns the Change-spec, applicable governing context, and Change Set into executable work - the Workplan.

The Workplan covers four things: the action for each affected artifact, the implementation and its migrations, the tests and validation, and a safe MR order where one is needed. Durable knowledge updates are part of the planned change.

Execution produces a candidate result containing:

| Output | Purpose | When required |
| --- | --- | --- |
| Code | Implement the intended behavior | When implementation changes |
| Tests | Demonstrate relevant behavior and invariants | As required to validate the change |
| New or updated System-spec | Describe resulting behavior and invariants within explicit coverage | When affected behavior has no suitable coverage, or when specified behavior changes |
| Updated ADD | Describe resulting architectural direction or constraints | When architecture changes |
| New or superseding ADRs | Record significant decision rationale | When significant decisions change |

A new or updated System-spec is checked against the proposed code and tests, including the preserved behavior it covers. Constraints the change does not affect continue to apply.

A Durable knowledge-only change, such as System-spec consolidation, can leave the code and tests unchanged. It still uses them as validation evidence.

Four things must run in the CI flow before any branch is pushed and before any MR is opened: execution, internal review, any required governance amendment, and the first `change-consistency` invocation.

Each execution stream has its own workspace as described in [Section 9.1](#91-execution-context-and-candidate-state). The workspace holds the participating repository checkouts and their proposed changes. At this point there are no MR heads and no MR IDs.

After internal validation passes, the workflow publishes the changes as MRs and records their IDs in the Change Set. [Section 9](#9-multi-repository-coordination) describes what follows: independent MR review, the dependency merges, and final verification.

## 7. Review and governance amendment

Review answers two questions: was the intent implemented, and was it implemented correctly. It reads the aggregate proposed change across every participating project. It compares the implementation and knowledge artifacts against the Change-spec, the applicable authority, and the Workplan (with the Change Set as part of it).

The exact architecture of the internal review loop is beyond the scope of this architecture design and is deferred to the [DAP Software Factory](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20892). What this design adds to that architecture is handling of the deviation from intent. Such deviations should become one of the primary checks.

### 7.1 Deviation handling

| Finding | Example | Handling |
| --- | --- | --- |
| Internal implementation choice | A different internal abstraction is used | Acceptable without amendment if scope, intent, and governing constraints remain satisfied |
| Intent or implementation defect | The result fails an acceptance criterion or implements it incorrectly | Original executor addresses it within the internal review loop |
| Scope expansion | A shared API contract changes but was absent from the Workplan | [Governance amendment](#72-governance-amendment) approves the proposed expansion or escalates |
| Additional durable knowledge affected | Implementation also affects System-spec B | [Governance amendment](#72-governance-amendment) approves the proposed expansion or escalates |
| Unresolved review findings | Findings remain after the configured number of internal review rounds (N) | Escalate to human |

Scope review and consistency validation are separate obligations. A candidate can be internally consistent and still introduce changes beyond its governed scope.

```mermaid
flowchart TD
    R["Internal review: up to N rounds"] -->|Corrective findings resolved| S{"Within governed scope?"}
    R -->|Findings unresolved after N rounds| H["Escalate to human"]
    S -->|Yes| C["change-consistency: internal candidate"]
    S -->|No| A["governance-amendment"]
    A -->|Approved| C
    A -->|Rejected| H
    A -.->|Record approved scope| W["Workplan, including Change Set"]
    C -->|Fail| H
    C -->|Pass| P["Publish and review MRs; merge dependencies"]
```

This is the review part of the [lifecycle diagram](#1-how-the-lifecycle-fits-together). Intent checks and executor corrections stay inside Review. There is no separate intent decision branch.

### 7.2 Governance amendment

Review invokes `governance-amendment` when the proposed changes exceed the governed scope. Those changes already exist in the context of the workspace for all participating projects, so the stage can inspect them. The stage then approves the expansion, or rejects it and escalates to a human.

On approval, the stage records the accepted scope in the Workplan and its Change Set. It runs in the repository that holds the Work Item with the Workplan, so the record stays at the source of the intent. It also updates the authority references that the approved expansion requires.

The success condition is **Approved**. The approval from `governance-amendment` doesn't mean review approval. It also does not establish that the candidate is correct. This stage is only about approval or rejection of the intent's scope deviation. Approval does not start another planning or implementation cycle. The accepted candidate goes directly to `change-consistency`.

A rejected expansion goes to **Escalate to human**. An unmet acceptance criterion is an internal review finding. Approving additional scope does not change the intended outcome.

[Section 11](#11-implementation-boundaries) leaves open who may approve an amendment. The requirement to record the approved scope in the Workplan is part of this workflow.

### 7.3 Human escalation and traceability

Three outcomes share one human-escalation destination: a rejected scope expansion, unresolved internal review findings, and a failure of either consistency invocation.

Every escalation must be recorded in a comment on the Work Item, so that the reason and the affected stage are visible. The human resolution must also leave a record there. Approved scope changes must appear in the Workplan and Change Set.

Escalation is a blocked state. It is not successful completion, and it is not an automatic retry. This document does not prescribe how a human resolves the issue, or how automation resumes; [Section 11](#11-implementation-boundaries) leaves that protocol open. The completion requirements in [Section 10.1](#101-completion-conditions) still apply.

## 8. Consistency validation

`change-consistency` verifies the combined candidate result against three obligations:

| Check | Question | Compared elements |
| --- | --- | --- |
| Outcome consistency | Did we build the requested thing? | Change-spec and resulting system |
| Local consistency | Does the code agree with the System-spec? | Candidate System-spec, tests, and code |
| Architectural consistency | Does the implementation fit applicable architectural direction and decisions? | Candidate ADDs, ADRs, system boundaries, and code |

"Candidate" means the proposed version of an artifact that changes, and the existing version of one that does not. Active and superseded decisions keep their distinct meanings.

`change-consistency` validation covers the governed change and the interactions it affects. It does not cover every behavior in a system that is not fully documented.

```mermaid
flowchart TD
    W["Change-spec"] <-->|Outcome| R["Candidate resulting system"]
    R --- C["Candidate code"]
    S["Candidate System-spec"] <-->|Local| T["Candidate tests"]
    T <--> C
    S <--> C
    A["Candidate ADD"] <--> D["Applicable ADRs"]
    D <--> B["System boundaries"]
    B <-->|Architectural| C
```

The workflow invokes this same check twice:

| Invocation | Where and when | Candidate |
| --- | --- | --- |
| Internal consistency | In the CI flow, after internal review and any governance approval, before pushing branches and opening MRs | Aggregate proposed changes in the temporary workspace, plus unchanged governing context |
| Final consistency | In the coordinator MR, after all dependency MRs have merged and before the coordinator merges | Actual integrated dependency changes combined with the coordinator's proposed changes and applicable governing context |

The _internal consistency invocation_ verifies the candidate that the bounded review cycle produced. Outcome consistency stays part of the check even though Review already checks intent. The check verifies the aggregate candidate. It does not take over the review loop's responsibility to address defects.

The _final consistency invocation_ verifies what will actually be completed. Two things can make that state differ from the internally reviewed candidate: independent MR review, and other changes that merged in the meantime.

Both invocations produce a verdict. Neither merges. A verdict is evidence for a privileged, deterministic actor, which decides whether the verdict still holds and then acts. The runtime defines that actor and how the verdict reaches it; see [Relationship to the DAP Software Factory](#relationship-to-the-dap-software-factory).

These are validation obligations. They are not a claim that an automated verdict proves correctness. The Workplan identifies the relevant tests and other review evidence. The implementation must define how to evaluate each obligation, and what evidence counts as a pass.

**A failure of either invocation goes to the same Escalate to human destination** used by a rejected governance amendment and by exhausted internal review. An internal consistency invocation failure blocks MR publication. A final consistency invocation failure blocks the coordinator merge, and so blocks Change Set completion. Automated consistency repair is deferred to a future design decision.

Escalation must be positively signalled. A gate that depends on someone noticing a failure is not a gate. A failed obligation must therefore do one of two things: refuse explicitly, or leave its verdict artifact present for a later step to find. Whether a runtime can signal failure another way is a property of that runtime. This lifecycle does not assume it.

See [Section 9.3](#93-validation-timing-and-final-verification) for the full sequence.

## 9. Multi-repository coordination

Durable system knowledge must be updated by the change that affects it. Implementation, System-specs, ADDs, and ADRs can live in different repositories. Coordination keeps those updates inside one Change Set, which is tracked, reviewed, and validated together.

The lifecycle keeps its distinct artifact outputs. Repository mechanics support execution and validation. They do not replace Review, and they do not make local review wait for an MR.

### 9.1 Execution context and candidate state

The workflow starts in the project that hosts the Work Item. That project's repository and Workplan are the execution context, and it is usually the implementation project. `governance-amendment` records the accepted scope in that same Workplan when/if adjustments are needed.

Each execution stream gets its own temporary workspace. In practice, this means that a dedicated folder should be set up under CI execution with all required repository checkouts. The workspace with proposed changes is available during internal execution and review.

| Example directory | Internal candidate content before publication |
| --- | --- |
| `/workspace/code/` | Implementation repository checkout with proposed code and test changes |
| `/workspace/specs/` | Specification repository checkout with proposed System-spec changes |
| `/workspace/architecture/` | Architecture repository checkout with proposed ADD/ADR changes |

The directory names are examples. The requirement is to assemble every participating proposed change, plus the unchanged governing context that applies. Review and consistency validation then assess the system those changes would produce _together_ instead of one-by-one.

These checkouts are **not MR heads**. No branch has been pushed, and no MR has been opened. The initial Change Set names the affected artifacts and projects, without MR IDs.

At final consistency verification the inputs have changed. The dependencies have merged, and the coordinator MR is still open. Validation uses the integrated result of those dependencies, plus the coordinator MR's proposed changes. Green pipelines on each MR do not establish that the aggregate state is consistent.

### 9.2 Merge order and coordinator

The **coordinator MR is the last MR to merge**. It hosts the final `change-consistency` invocation. It does not host the internal consistency invocation, which runs before any MR exists.

Governance determines a safe merge order, the Workplan records it, and MR dependencies enforce it.

| Path | Ordering | Coordinator |
| --- | --- | --- |
| Code-last | Required knowledge MRs merge before the code/tests MR | Code/tests MR |
| Code-first or another governed order | Participating changes follow the order selected by governance | Whichever MR merges last |
| One participating MR | No inter-MR dependencies | That MR |

A safe order must account for the intermediate states. One change can defer its code; another needs the code to land first. The coordinator role follows the chosen order, so it can belong to a repository other than the one that hosts the Work Item.

A System-spec that merges before its implementation is the clearest case. Nobody must read it as behavior the integrated system already has, so the Workplan must make the pending transition clear. How to represent when such knowledge becomes applicable is a merge-safety implementation decision. Choosing a coordinator does not solve it.

For the code-last example in [Section 5.4](#54-change-set-after-mr-creation), the post-publication dependency structure is:

```mermaid
flowchart TD
    S["System-spec MR 45"] -->|Reviewed and merged| READY["All dependencies merged; MR 100 ready"]
    A["ADR MR 77"] -->|Reviewed and merged| READY
    C["Code/tests MR 100: coordinator"] -->|Independent review complete| READY
    READY --> F["change-consistency in MR 100"]
    F -->|Pass| M["Merge MR 100; complete Change Set"]
    F -->|Fail| H["Escalate to human"]
```

This is the post-publication part of the [lifecycle diagram](#1-how-the-lifecycle-fits-together). Internal review and the first consistency invocation have already passed. MR 100 stays unmerged until final consistency passes.

### 9.3 Validation timing and final verification

The lifecycle has three phases:

| Phase | Processing | Exit |
| --- | --- | --- |
| Internal CI phase | Assemble proposed changes across repositories; run up to N internal review rounds with executor corrections; obtain governance approval for scope expansion; run the first `change-consistency` check | Internal review resolved, scope accepted and recorded, consistency passed |
| MR publication and review | Push branches, open participating MRs, record their IDs in the Workplan, run independent MR review, and get dependency MRs merged in the governed order | Dependencies merged; coordinator independently reviewed and ready for its final check |
| Final coordinator phase | Run the second `change-consistency` check against integrated dependencies and the coordinator's proposed changes | Pass permits coordinator merge and Change Set completion; failure escalates |

**Publish and review MRs; merge dependencies** is one operational block in the architecture diagram. This section describes its mechanics, so the diagram does not need several more main-path nodes.

The internal (pre-MR) and independent MR review loops are distinct. Both loops are bounded by a configurable number of rounds (N), and this document does not fix that number for either. For the independent MR loop, users can set any number of rounds, and three is the default when the configuration does not specify one. The internal loop is not yet well-defined, so this document only requires that it is bounded and that unresolved findings escalate to a human at the limit. The DAP Software Factory defines the loop itself. A runtime's own review stage is the independent loop; see [Relationship to the DAP Software Factory](#relationship-to-the-dap-software-factory).

If independent review changes the candidate, the result must still satisfy the intent and the governed scope recorded in the Workplan. Independent review does not authorize scope expansion. Additional scope still needs the governance approval and record described in [Section 7.2](#72-governance-amendment). How MR automation handles that is an implementation detail.

Final verification starts only when two conditions hold: every required dependency MR has merged, and the coordinator is ready to merge. Its evidence must match the state being completed. Any change after verification needs a reassessment before that evidence can be used.

With one participating MR there are no dependencies to wait for. Independent MR review still runs before the second consistency check, and that MR is its own coordinator.

Merging across repositories is not atomic. If final consistency fails, the dependency MRs may already have merged. Escalation blocks the coordinator merge. It does not undo the earlier merges. [Section 11](#11-implementation-boundaries) bounds recovery and any future automated handling.

## 10. Completion and durable knowledge

### 10.1 Completion conditions

A change is complete only when all of these conditions hold:

1. The resulting system satisfies the Change-spec's intended outcome and acceptance criteria. [Section 6](#6-planning-and-execution)
1. Internal review findings are resolved, in the bounded process or through human resolution after escalation. [Section 7](#7-review-and-governance-amendment)
1. Execution stayed within the governed scope, or the expansion was approved and recorded in the Workplan and its Change Set. [Section 7.2](#72-governance-amendment)
1. The internal `change-consistency` check passed before publication. [Section 8](#8-consistency-validation)
1. Independent MR review is complete and every required dependency MR has merged. [Section 9.3](#93-validation-timing-and-final-verification)
1. The final `change-consistency` check passed for the state being completed. [Section 8](#8-consistency-validation)
1. The coordinator has merged, completing every participating change in the governed order. [Section 9.2](#92-merge-order-and-coordinator)

These conditions are this document's bar, not a runtime's. A runtime plugged into this lifecycle has to be configured to run through to an exit that satisfies them. One that stops at reviewed merge requests leaves the Change Set incomplete, whatever its own report says.

Completion means the full Change Set has landed, knowledge updates included. [Section 9.2](#92-merge-order-and-coordinator) covers what applies during the intermediate states.

### 10.2 Initial System-spec seeding

Adoption does not require an upfront project to specify the whole system. Durable knowledge grows through ordinary governed changes, starting with the behavior each change touches.

In this section, **Change-spec** means the Work Item Description. **System-spec** means the long-lived behavioral Specification defined in [Section 3.2](#32-durable-system-knowledge).

**Seed a System-spec from the Change-spec. Do not promote it directly.** A Change-spec describes a transition, such as "Change X to Y", and it keeps its historical rationale. The System-spec describes the resulting contract: "Y must remain true".

The System-spec content comes from three sources: the intent, the relevant implementation and tests, and the reviewed outcome. Transition history stays in the Work Item and Workplan. Rationale for a significant decision belongs in an ADR.

Artifact responsibilities still apply. Take "Refactor Vue component X to use Pinia instead of Vuex". It needs an ADD update if it changes architectural constraints. It needs a new or superseding ADR if it records a significant decision. It does not automatically need both.

A System-spec captures behavioral obligations, such as whether a selection survives navigation. A library choice alone is not a behavioral contract.

**Preserved behavior can justify a new System-spec when no suitable coverage exists.** A behavioral change is not a prerequisite for seeding.

**Make missing coverage an explicit governance decision.** When a change touches behavior that no suitable specification covers, add a scoped System-spec to the Change Set, as a new document or as an extension. This is the same governance and execution path that a mature system uses. The [lifecycle diagram](#1-how-the-lifecycle-fits-together) needs no separate seeding branch.

**Scoped** means an explicit, coherent boundary of behavioral coverage that the change can establish and validate. It includes the preserved behavior and the interactions that the change needs. It does not require the reconstruction of unrelated parts of the system.

Broader coverage needs a reason recorded in the Workplan. Expansion discovered during execution follows [Section 7](#7-review-and-governance-amendment).

| Change | Appropriate coverage | Unsupported expansion |
| --- | --- | --- |
| Change project export cancellation | Cancellation eligibility, outcomes, and relevant interactions with export state | Reconstructing the entire export system's specification and architecture |
| Migrate component X from Vuex to Pinia | X's relevant state behavior and invariants, where coverage is missing | Claiming all Vue components use Pinia or share X's behavior |

The candidate System-spec describes the proposed resulting state. It is validated with the corresponding implementation and tests.

It must separate reviewed behavioral obligations from incidental implementation behavior. Extracting something from code does not make it a requirement.

When knowledge and implementation merge separately, the governed order must account for the transition, as [Section 9.2](#92-merge-order-and-coordinator) describes.

**Findings about the system belong in durable knowledge, not on the change.** Discovery over an incompletely specified system produces observations that later changes need. On the Work Item alone, those observations become history as soon as the change completes; see [Section 3.5](#35-authority-horizon).

An observation that describes behavior the change touches, and that no other System-spec covers, is seeded as scoped coverage through the path above. This is how coverage accumulates instead of being re-derived on every run.

**Extend an existing System-spec when its scope fits.** Governance decides on reuse and extension before anyone creates an overlapping artifact. Create a separate spec in two cases: the behavior has a distinct contract, or extending the existing document would obscure its scope.

As coverage matures, fewer changes need a new System-spec. Changes to behavior that is already specified still need an update. A Change Set can omit System-spec modifications when suitable coverage exists and is still correct.

### 10.3 System-spec maintenance and consolidation

An AI-assisted maintenance job runs periodically. It examines the System-specs created or modified since its last successful run, and compares them with the existing System-specs that are relevant.

The job matters most during initial seeding, when fragmented coverage and concurrent work produce overlapping documents. It applies wherever System-specs are hosted, including a separate handbook repository. As governance reuses and extends existing System-specs, this maintenance load should fall.

Consolidation requires evidence of a shared behavioral contract. Three things are not evidence: similar wording, the same library, and changes to neighboring components. Migrating both X and Y to Pinia does not establish a system-wide rule, and it does not prove that their state behavior is the same.

A consolidated System-spec can cover X and Y and still keep component-specific rules and exceptions. A broader generalization needs evidence for that broader scope.

The job proposes consolidation through the governed workflow. A maintenance Work Item states the intended reorganization. Its Change Set identifies the consolidated System-spec, the superseded artifacts, and the affected references.

Review checks that the obligations, exceptions, and coverage are preserved. Consistency validation checks the resulting knowledge against the relevant code, tests, and architectural context. A behavioral change discovered during consolidation must be governed explicitly. It must not arrive as editorial generalization.

Consolidation replaces overlapping active documents. It preserves their history and traceability. A superseded identifier must still resolve to its historical content and to its replacement, so that earlier manifests and completed Workplans stay readable. [Section 11](#11-implementation-boundaries) holds the job's scheduling, candidate selection, and supersession mechanics.

### 10.4 Adoption modes

A project takes part in the lifecycle at one of three levels. It declares its level and where its durable knowledge lives. A project that declares nothing is not adopted. Thus the lifecycle does not change the work of a project that does not know about it. [Section 11](#11-implementation-boundaries) leaves the format of that declaration open.

| Mode | Discovery and governance | A problem in durable knowledge | Completion conditions |
| --- | --- | --- | --- |
| Not adopted | Do not run. The runtime behaves as it does without this lifecycle | Not applicable | Do not apply |
| Advisory | Discovery gives authority context to planning. Governance can be absent | Recorded on the Work Item. Planning continues without the context | Do not apply |
| Governed | Run as this document describes | Escalates, like any other blocked state | Apply, as [Section 10.1](#101-completion-conditions) describes |

Advisory mode lets a project seed and check its durable knowledge before the lifecycle can block a change. A problem is still positively signalled ([Section 8](#8-consistency-validation)), but it does not block. Advisory mode is a step toward governed mode, not a replacement for it. In advisory mode, a change can still leave behind knowledge that it made wrong.

## 11. Implementation boundaries

The lifecycle and completion rules above are the design contract. The mechanisms below need separate implementation specifications. They do not weaken the required outcomes.

Three of them must be defined before anyone relies on automated completion: validation evidence, approval ownership, and safe intermediate states.

| Area | Boundary to specify | Governing section |
| --- | --- | --- |
| Manifest validation | Required and optional fields, complete enumerations, ID scope, action encoding, and dependency/coordinator serialization | [Section 5](#5-manifest-contracts-and-examples) |
| Artifact metadata and adoption | How a project declares its adoption mode and where its durable knowledge lives; the minimal metadata of each artifact (identifier, type, lifecycle status, supersession links in both directions, and keywords for coarse matching); identifier stability | [Sections 4.1](#41-authority-discovery) and [10.4](#104-adoption-modes) |
| Authority resolution | Search backend, relationship indexing, conflicting active authority, and interpretation of conditional relevance; the limit on returns from governance to discovery, and how governance records the artifacts that it adds | [Section 4](#4-authority-discovery-and-change-governance) |
| System-spec maintenance | Job schedule and progress tracking, candidate selection, evidence required for consolidation, and artifact supersession/reference mechanics | [Section 10.3](#103-system-spec-maintenance-and-consolidation) |
| Approval ownership | Who can approve amendments; how the approval is represented within the updated Workplan | [Section 7](#7-review-and-governance-amendment) |
| Review implementation | Internal reviewer/executor handoff within the configured round limit (N); independent MR review policy and automation | [Sections 7](#7-review-and-governance-amendment) and [9.3](#93-validation-timing-and-final-verification) |
| Validation evidence | Evaluation method and pass criteria for each consistency obligation, test coverage and other evidence; how escalation is positively signalled rather than inferred from a failed step; behavior-driven development (BDD) scenarios are an option under discussion, not a required one-to-one mapping from every System-spec to a test | [Section 8](#8-consistency-validation) |
| Revision freshness | Revision capture, validation invalidation, and races between final verification and coordinator merge | [Section 9.3](#93-validation-timing-and-final-verification) |
| Candidate assembly | Preparing local proposed changes across repositories and assembling actual integrated dependencies for final verification | [Section 9.1](#91-execution-context-and-candidate-state) |
| Merge safety | Criteria for acceptable intermediate states, knowledge applicability during pending transitions, and dependency enforcement | [Section 9.2](#92-merge-order-and-coordinator) |
| Recovery | Human handoff, dependency failures, and partial-merge recovery; automated consistency repair is deferred to a future ADR | [Sections 7](#7-review-and-governance-amendment), [8](#8-consistency-validation), and [9](#9-multi-repository-coordination) |
| Runtime packaging | How discovery, governance, review, and consistency are implemented and exchange artifacts, including the stage decomposition, execution isolation, and the privileged actor that acts on a verdict. Deferred to the [DAP Software Factory](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20892) | [Sections 4](#4-authority-discovery-and-change-governance), [6](#6-planning-and-execution), and [8](#8-consistency-validation) |

## Relationship to the DAP Software Factory

The [DAP Software Factory](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20892) is a delivery loop. It carries a stated intent through discovery, planning, materialization, execution, review, and closeout. That design document is in review, so the links here point at its merge request until it lands.

This document is the governance wrapper around such a loop. The Factory executes a change. This lifecycle decides what the change must leave behind before it counts as complete.

The division of responsibility is deliberate, and neither document restates the other. The Factory owns its stages, their contracts, and the platform reality they run on. This document owns four things: the authority that governs a change, the artifacts that must change with it, the validation of the combined result, and the completion obligation.

A runtime is plugged into this lifecycle. It is not described by it.

Where the two meet:

| This lifecycle | The Factory |
| --- | --- |
| [Section 4.1](#41-authority-discovery), `authority-discovery`: what knowledge governs the change | Discovery |
| [Section 4.2](#42-change-governance), `change-governance`: what must change | Planning |
| [Section 6](#6-planning-and-execution), the Workplan and the candidate result | Materialization and Execution |
| [Section 7](#7-review-and-governance-amendment) internal review, and independent review in [Section 9.3](#93-validation-timing-and-final-verification) | Review |
| [Section 10.1](#101-completion-conditions), the completion conditions | Closeout, and the exit the run is configured to reach |
| [Section 8](#8-consistency-validation), consistency validation | No counterpart |

What this lifecycle requires of a runtime it wraps:

- Discovery can read durable knowledge, not only code, and records system-level findings where [Section 3.5](#35-authority-horizon) places them.
- The Change Set's knowledge updates are carried as part of the same change rather than queued behind it.
- Both consistency invocations run, and their verdicts reach a privileged actor rather than causing a merge.
- Escalation is positively signalled, per [Section 8](#8-consistency-validation).
- The run reaches an exit that satisfies [Section 10.1](#101-completion-conditions).

The relationship pays in both directions. A delivery loop gains a definition of done that includes the durable knowledge its own discovery will later read. That is what makes the loop cheaper and better grounded the more it runs. This lifecycle gains a runtime it does not have to specify, which is why [Section 11](#11-implementation-boundaries) defers runtime packaging instead of inventing it.

## Alternative Solutions

### Do nothing, and keep knowledge updates as follow-up work

This is the current default. Review of its own code is the only thing that blocks a change. The specification, architecture, and decision records are updated afterwards, if at all.

- Pros: no new process, no new artifacts, and nothing to build. Changes are never delayed by knowledge work.
- Cons: this is the source of the drift the design addresses. A follow-up documentation task competes with feature work, and it usually loses. The cost is paid later, by whoever plans the next change against a stale description. Nothing detects the divergence, so it is usually discovered by being wrong.

### Specify the existing system first, then govern changes against it

Run an upfront project to describe the current behavior and architecture. Start governing changes once that coverage exists.

- Pros: governance starts with complete coverage, every change has authority to validate against, and no individual change carries seeding work.
- Cons: the upfront effort is large enough that it is unlikely to finish, and it is spent on behavior nobody is currently changing. Such specifications are also the least reliable to write, because there is no implementation change to validate them against. [Section 10.2](#102-initial-system-spec-seeding) takes the opposite position: seed coverage from the behavior each change touches.

### Detect and repair drift after the fact

Leave implementation and durable knowledge on separate tracks. Reconcile them periodically with a dedicated job, instead of making knowledge updates a completion obligation.

- Pros: no change to how changes are made, and the job can reach behavior that no current change touches.
- Cons: reconciliation after merge has no intent to check against. It can only infer what the system does, not what it must do, and [Section 10.2](#102-initial-system-spec-seeding) states that extracting something from code does not make it a requirement. The design keeps such a job in [Section 10.3](#103-system-spec-maintenance-and-consolidation), with two limits: it consolidates overlapping specifications, and it proposes its changes through the same governed workflow.

## Links

- [DAP Software Factory](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20892), the delivery loop this lifecycle wraps.
- [Spec-Driven Development](../spec_driven_development/_index.md), the companion design document for the planning layer on GitLab work items.
- [Miro system board](https://miro.com/app/board/uXjVHoe6zTI=/), the source board for this design, including artifact definitions, connections, manifests, and the multi-repository and seeding notes.

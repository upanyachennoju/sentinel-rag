---
owning-stage: "~devops::tenant scale"
title: 'Organizations ADR 020: Organizations Charter and Invariants'
creation-date: "2026-08-28"
authors: [ "jblack@" ]
toc_hide: true
description: "Codifies the Organizations Charter: what Organizations are and are not, the architectural invariants (I1-I10), and the PREP/architecture-review extension workflow for partner teams."
---

## Purpose

This document defines what Organizations are, what they are not, and the rules that govern how to build features. It is the source of truth for architectural and product decisions about the Organizations layer.

The charter exists so the team can move fast without fragmenting. When a partner team proposes a feature, when an engineering decision surfaces a tradeoff, or when a stakeholder pushes for a scope change, the answer lives here. If the charter does not cover the situation, that is a signal to add to the charter rather than improvise.

Partner teams should use this charter together with the Organizations handbook design document and the relevant ADRs. The charter is the decision framework. The handbook is the implementation design reference.

Changes to this document require sign-off from the Tenant Scale PM and engineering lead. Changes to the invariants section in particular require sign-off from engineering leadership and product leadership.

## User types and terminology

The Organizations layer defines two core customer user types at the Org level: Org Admin and Org Member. User types describe who a person is at the tenant level. They are distinct and separate from roles, which are the access-granting mechanism. Neither user type on its own is a role. An Org Admin holds standing authority by virtue of being an Org Admin; an Org Member holds no access by virtue of Org membership alone.

**Org Admin.** The elevated Org user type. Org Admin holds standing full CRUD across the entire Organization estate: the admin area (billing, settings, user management, entitlement), tenant-wide policy configuration, and read, create, update, and delete authority on every resource attached to the Organization, including resources owned by partner products. This preserves functionality customers already have under TLG Owner (on GitLab.com) and Instance Admin (on Self-Managed and Dedicated), from which Org Admins are seeded at launch. Org Admins gain nothing they did not already hold and lose nothing. On GitLab.com SaaS, the Org Admin and the GitLab Instance Admin are expected to be different users, and the Instance Admin can overrule Org Admin actions when necessary. Instance Admin retains additional infrastructure provisioning and configuration privileges that Org Admin does not hold. The Org Admin is the highest customer authority inside the tenant, but not above GitLab-operated instance administration. We use "Org Admin" rather than "Org Owner" deliberately, because "Owner" collides with the access-granting Group Owner role and reintroduces the access confusion the permission model is built to avoid.

**Org Member.** The baseline Org user type. Being an Org Member means belonging to the Organization. A user becomes an Org Member by belonging to a Group or Project within the Organization. Org Member is the required precondition for holding any Group or Project membership inside the Org, but it does not grant access to any Group, Project, or resource by itself, including read. It is the first gate, not the grant. Access comes from roles: product feature roles scoped to a single product, and the existing Group and Project role model. Org Admin can remove an Org Member, which deactivates that user's effective permissions everywhere inside the Org via universal revocation.

These user types are used consistently throughout this document. The word "role" is reserved for access-granting mechanisms and is never used to describe an Org user type. Breakglass and admin-mode language is reserved for the exceptional access pattern described in the invariants, not for the default user type definition.

## 1. What Organizations are

Organizations is the tenant container for GitLab. It is the unit at which a customer relationship exists with GitLab as a product.

Organizations are:

The entitlement boundary. The Organization defines what a customer is licensed for: subscription tier, seat allocations, credits across their GitLab estate, and any features or add-on capabilities they are entitled to.

The governance, administration, and visibility layer. The Organization is the administrative spine across the customer's estate. Org Admins set organization-wide policy, configure Organization-level settings, manage Org membership, and are responsible for billing, credit management, and entitlement decisions. Org Admin also holds standing full CRUD across the estate, including the contents of Groups, Projects, and partner-product resources attached to the Org (see I5). Org membership itself grants no access to Groups, Projects, or resources; access at the Group and Project level continues to route through the standard permissions model (see I6).

The single deployment unit. The Organization is the unit of deployment across every deployment type: GitLab.com SaaS, Self-Managed, and Dedicated. It is the abstraction customers, admins, and developers interact with regardless of where it physically runs, whether that is a Cell on .com, a Self-Managed instance, or Dedicated infrastructure. This primitive carries a baseline engineering requirement: all features must be org-compatible across all deployment types. A feature that works on one deployment type but breaks the Organization primitive on another is not shippable. Org-compatibility is the recently published engineering requirement that operationalizes this, and it is the single most important constraint partner teams inherit from the Organizations layer.

The identity scope for Org-level constructs. SSO configuration, SCIM provisioning, audit events, compliance settings, and Org-wide policies are scoped to the Organization.

The ultimate parent in the object hierarchy. The structural model is Organization to Groups to Projects. Groups and Projects continue to function as they do today, with Organizations as the new administrative parent layer. Projects are not created directly in an Organization. Groups and Projects remain the operational levels underneath it.

The migration unit. When a customer moves between Cells, between tiers, or platforms, the Organization is the thing that migrates.

That is the affirmative scope. Everything else is described by what follows.

### A note on non-isolated and isolated Organizations

On GitLab.com, an Organization begins as non-isolated. Isolation is a state an Organization can reach later, not a precondition for the model. Features that depend on organization-scoped data must check the current organization state before enforcing organization boundary rules, rather than assuming isolation is always in effect. Proposals that depend on isolation-only assumptions should route to review under the workflow in section 4.

### Where settings live

This is illustrative rather than exhaustive. It anchors the rest of the document's language about governance, workflow, and feature location.

| Level | What lives here |
|---|---|
| Organization | Tenant-wide governance, Organization-level settings, SSO and SCIM, audit and compliance configuration, entitlement state. Most former instance-level and select top-level-group functionality moves here. |
| Group | Permissions, workflow, project hierarchy, team navigation, Group settings. Operates as it does today. |
| Project | Repositories, issues, merge requests, pipelines, and Project settings. Operates as it does today. |

## 2. What Organizations are not

This section is the more valuable half of the charter. The most expensive scope mistakes come from features that sound like they belong to Organizations but actually belong somewhere else, or do not belong anywhere yet.

Organizations are not:

A replacement for Groups. Groups remain the primary structural unit inside an Organization. Permissions, workflow, project hierarchy, and team navigation continue to operate at the Group level. Organizations do not flatten the Group structure or take over its responsibilities.

A permissions root through membership. Membership in an Organization does not imply membership in any Group or Project inside it. Org membership grants no access to any Group, Project, or resource; access at the Group and Project level continues to route through explicit grants under the standard permissions model. Org Admin holds standing full CRUD across the estate as an admin authority tied to the Org Admin user type (see I5), not as an implication of Organization membership. This distinction is load-bearing: it preserves TLG Owner and Instance Admin functionality without turning Org membership itself into an access mechanism.

A resource attachment point. Issues, epics, merge requests, repositories, pipelines, and other work artifacts do not attach to the Organization node. The Organization holds governance, configuration, and visibility. Work lives at User, Group and Project level. Attach to these existing anchor points. New anchor points need careful design and require architectural review. Approved exceptions exist but are rare by design.

The workflow boundary. Issues, merge requests, CI/CD, deployments, and other workflow constructs operate at Project and Group level. There is no Organization-level issue tracker, Organization-level pipeline, or Organization-level board.

The default place for cross-cutting features. When a feature spans multiple Groups inside an Organization, the default answer is to scope it at Group level with cross-Group navigation, not to invent an Org-level version. Org-level scope is reserved for features that materially require global scope across the tenant. The bar is high.

A user identity provider in itself. Users belong to Organizations through membership. SSO and SCIM operate at the Organization level. The underlying user identity model continues to be governed by the existing identity architecture.

A billing UI for end users. The Org Admin sees billing. Project members do not see billing through the Project. Group members do not see billing through the Group. Billing lives in one place inside the Organization.

A vehicle for resolving today's escalations. When a customer or partner team requests a feature framed as "this needs to be at the Org level," the first question is whether it actually requires Org-level scope or whether it would work at Group level with appropriate UX. Most requests resolve at Group level. The ones that do not become candidates under the extension model in section 4.

A feature flag or entitlement system. Organizations is the tenant model. Capabilities that vary by tier, entitlement, or rollout state continue to be governed by the existing feature flag and entitlement systems. The Organization holds entitlement state. It does not become the entitlement system.

## 3. Invariants

These are architectural commitments that cannot be changed without formal review. They exist because the Organizations layer is the foundation for the next several years of GitLab's tenant model, and architectural drift at this layer is expensive to reverse.

If a proposal violates an invariant, the default answer is no. The burden is on the proposer to make the case for changing the invariant, not for the team to make the case for keeping it.

**I1. The hierarchy is Organization to Group to Project.** Organizations sit above Groups. Groups sit above Projects. There is no flattening, no inversion, no alternative structural layer between them.

**I2. One Organization, one deployment.** On GitLab.com, an Organization lives on exactly one Cell. On Self-Managed and Dedicated, the Organization is the instance. In all cases an Organization occupies a single deployment and is never split across Cells or instances. Cross-Cell and cross-instance features are out of scope at the Organization level.

**I3. The Organization is the entitlement boundary; billing anchoring is transitional.** Entitlements scope to the Organization. Billing does not yet anchor to the Organization and remains on the top-level group at launch. The target state moves billing to the Org layer, but until that work with the Billing team lands, both models coexist: Org-level entitlement and TLG-level billing. Features in this space must not assume Org-level billing exists and must remain compatible with the existing TLG billing constructs. Changing the eventual target, for example deciding billing should not move to the Org, goes through architecture review.

**I4. Settings inheritance flows downward.** Organization settings cascade to Groups and Projects. Group settings cascade to subgroups and Projects. There is no upward inheritance and no peer inheritance across Groups.

**I5. Org Admin is the highest customer authority inside the tenant, and holds standing full CRUD across the entire Organization estate.** No customer user type or role inside the Organization has authority above Org Admin for tenant-level policy, configuration, and administration. Org Admin authority is standing read, create, update, and delete across every resource attached to the Organization, including resources owned by partner products. This preserves the functionality customers have today under TLG Owner (on GitLab.com) and Instance Admin (on Self-Managed and Dedicated); Org Admins are seeded from those roles at launch and gain nothing they did not already hold and lose nothing. Partner products must accept Org Admin as an authorized actor on any of their resources without a targeted grant, and must attribute Org Admin authority correctly in their audit events. On SaaS, GitLab Instance Admin sits above Org Admin for instance administration and can overrule Org Admin actions when necessary. Cross-Organization administration, where it exists, is a construct operated by GitLab itself, not by customers. 

**I6. Org membership is not access.** Membership in an Organization does not grant access to any Group, Project, or resource inside it, including read. Access is granted explicitly through the existing permissions model at the Group and Project level, or through product-specific roles at the Org<>Product surface. Features that attempt to bypass this with implicit Org-level access require architecture review and are denied by default. This invariant is paired with I5: Org Admin authority is a property of the Org Admin user type, not of Org membership. Org membership itself is a gate, not a grant.

**I7. The Organization is not a resource attachment point.** Issues, epics, merge requests, repositories, pipelines, and other work artifacts attach to Groups or Projects, not to the Organization. Work lives at User, Group, and Project level. Features that propose attaching new work resources to the Org node require architecture review and a documented reason why the resource cannot live at Group level. Approved exceptions exist but are rare.

**I8. Org-level entities are namespaced inside the Org.** Anything created at Org level (settings, integrations, policies, audit configurations) belongs to that Organization and does not leak across Organizations.

**I9. Migration is the contract.** Any change to the Organizations data model or hierarchy must include a defined migration path for existing customers. We do not ship Org-level changes that require customers to recreate state.

**I10. Org-compatibility across all deployment types is non-negotiable.** Features built at Org level must work on GitLab.com SaaS, Self-Managed, and Dedicated. Deployment-type-specific Org features are not permitted. Where a feature genuinely cannot work on all three, it does not ship at Org level. This is enforced through the org-compatibility engineering requirement and its associated checks.

Adding, removing, or modifying an invariant goes through architecture review, not through partner team negotiation. Sign-off required from engineering leadership, product leadership, and Tenant Scale PM.

## 4. Extension model: alignment and review workflow

Partner teams should not need to stop and schedule a review every time they touch Organizations. The default should still be to build independently when the work fits the model. This workflow exists for the smaller set of cases where a team is unsure, where a proposal may stretch the model, or where a new Org pattern is being introduced.

The simple model is this: if a proposal may create or change Org-level behavior, open a PREP review. PREP is the intake path. Tenant Scale triages it. Most items should get a quick in-alignment answer and move on. Only the narrower set of proposals that introduce a new pattern or push on an invariant should go to architecture review.

Partner teams should use this workflow together with the Organizations handbook design document and the relevant ADRs, which carry the implementation-level detail this charter does not duplicate.

### How the workflow works

**1. The partner team does a quick self-check.**
Owner: Partner PM and EM. Timing: before solutioning is locked.

The self-check is intentionally simple. The team asks:

- Does this actually need Org-level scope, or would Group-level scope with better UX solve the problem?
- Does it introduce a new Org-level entity, setting, permission, or workflow?
- Does it attach a work resource or system of record directly to the Org node?
- Does it depend on changing a charter rule around hierarchy, inheritance, billing, identity, or access?
- Does it depend on isolation-only assumptions rather than checking current organization state?
- Does it introduce a pattern that other teams are likely to copy?

If the answers are clearly no, the team should just build. If any answer is yes or maybe, the team should open PREP.

**2. PREP is the intake path.**
Owner: Partner PM. Timing: as soon as the team sees possible Org-level impact.

The PREP issue should be short. It does not need to be a mini design doc. It just needs enough context for Tenant Scale to route it correctly:

- what the team wants to build
- why Org-level scope may be needed
- which part of the charter seems relevant
- whether the team believes this is an existing pattern, a new pattern, or a possible exception
- links to draft UX or technical notes if they exist

The important thing is timing. Teams should open PREP early, not after implementation is already underway.

**3. Tenant Scale triages the PREP issue.**
Owner: Tenant Scale PM and engineering lead. Timing: initial triage within 3 business days.

Tenant Scale reviews the issue and routes it into one of three paths.

| Path | What it means | What happens |
|---|---|---|
| In alignment | The proposal fits the charter and uses an existing pattern. | Tenant Scale confirms alignment in PREP and the team proceeds. |
| Focused review | The proposal is probably fine, but one part needs discussion or clarification. | Feedback stays in PREP. The team updates the proposal and moves on once the concern is resolved. |
| Architecture review | The proposal introduces a new pattern, pushes on an invariant, or creates material tension with the model. | PREP becomes the handoff into architecture review, and the final decision is recorded back in the same thread. |

This keeps the common case light, while still giving teams a clear path when the work is less obvious.

**4. What always needs architecture review.**

A few categories should never self-clear because they are not just implementation choices. They are proposals to change the model itself.

These always route to architecture review:

- changing the Organization to Group to Project hierarchy
- granting access to Groups, Projects, or resources through Org membership (versus through Org Admin standing CRUD, which is the sanctioned path per I5)
- attaching issues, epics, merge requests, pipelines, repositories, or similar work resources directly to the Org node
- bypassing the inheritance model
- introducing cross-Org visibility by default
- assuming Org-level billing exists before that model ships
- proposing Org-level scope for something that should stay at Group level
- inventing a product-local authority that outranks Org Admin

These are the high-cost mistakes the charter is meant to prevent.

### A note on automation

Over time, parts of this workflow should be automated. The obvious examples are checks that a feature is not attaching work resources directly to the Org node, or that it is not assuming unsupported billing behavior. But the process should not depend on a tool that does not yet exist. The workflow should work today, using PREP, and get more automated over time.

### Decision record

PREP is the system of record. The final state of the issue should make it easy to tell whether the proposal was:

- in alignment
- approved after focused review
- escalated to architecture review
- declined, with rationale

If a proposal establishes a reusable Org pattern, Tenant Scale should add that pattern back into the charter or the supporting guidance. If teams repeatedly hit the same gray area, the document should get better rather than forcing every team through the same debate again.

### Practical rule of thumb

- If the work clearly fits the model, build.
- If the team is unsure, open PREP.
- If the proposal changes the model, send it to architecture review.

That is the whole workflow.

## 5. Decision rights

- Charter changes (non-invariant sections): Tenant Scale PM and engineering lead.
- Invariant changes: Engineering leadership, product leadership, Tenant Scale PM. Goes through architecture review.
- PREP triage: Tenant Scale PM and engineering lead, within 3 business days of intake.
- Architecture review decisions: Architecture review attendees, recorded with rationale in PREP.
- Pattern additions to the charter or supporting guidance: Tenant Scale engineering lead, with PM sign-off on user-facing implications.
- Org-versus-Group judgment: Tenant Scale PM when the self-check and charter do not resolve it.
- Roadmap prioritization: Tenant Scale PM, informed by partner team demand and platform capacity.
- Permissions strategy (Org-level roles, assignment logic, refinement of standing CRUD): AuthZ PM, in coordination with Tenant Scale PM. The charter invariants (I5, I6, I7) frame the boundary; AuthZ owns the model inside it. 

## 6. Deliberately out of scope for v1 of this charter

Items deferred to a later revision:

- Isolation roadmap and architectural treatment.
- Multi-Organization features (cross-Org navigation, cross-Org reporting). Not on the roadmap and not addressed here.
- Org-to-Org migration, merge, and split flows. Acknowledged as a future need, not specified here.
- The specific data model for Teams. Covered in the Teams design doc, referenced but not duplicated.
- Org-level billing: credit pooling, entitlement review and adjustment through the admin area, and the move of the billing anchor from the TLG to the Organization. This is active work with the Billing team, not in the initial launch. Billing remains anchored to the TLG until this lands, and the eventual design must account for a transitional state where Org-level entitlement and TLG-level billing coexist.
- Groups and Projects role model changes. Out of scope at launch. Any collision surfaced by the Org<>Product role UI routes through PREP.

## 7. How to use this document

For Tenant Scale team members: this is the spine of every architectural conversation. If a decision feels load-bearing and the charter does not cover it, propose an addition rather than deciding in a one-off channel.

For partner teams: read sections 1 through 4 before proposing Org-related work. The extension model in section 4 is the right entry point for most requests. Use it alongside the Organizations handbook design document and the relevant ADRs.

For leadership and stakeholders: section 3 is the place to push back on or extend the architectural commitments. The rest of the document follows from there.

Questions, proposals, and disagreements go to `#g_organizations` channel. Disagreement with the charter is valuable input. Working around it is not.

## 8. References

- Organization | The GitLab Handbook
- Organizations ADR 006: Administration and Settings | The GitLab Handbook
- Organizations ADR 007: Self-managed and Dedicated Single Organization | The GitLab Handbook
- Organizations ADR 008: Non-isolated organizations on GitLab.com | The GitLab Handbook
- Organizations ADR 011: Universal Onboarding Workflow | The GitLab Handbook
- Organization Lifecycle | The GitLab Handbook
- Permissions Framework for Org-Anchored Products | Organizations Trackers and Roadmaps

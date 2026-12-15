---
owning-stage: "~devops::tenant scale"
title: "Organizations ADR 017: Organizations, Roles, and Permissions in Artifact Registry"
description: "A proposal to clarify ownership boundaries between Organizations, Auth, and Teams for delivering Artifact Registry's beta milestones."
creation-date: "2026-06-09"
authors: [ "@glopezfernandez" ]
toc_hide: true
---

## Context

Organizations is the vehicle for delivering Artifact Registry (AR). AR customers
will use Organizations to manage their data and need custom roles to support
user access during the initial launch. Organizations was deliberately designed
with limited org-level user types (Org Admin and Org User, see
[Organizations ADR 014](014_organization_roles_renamed_to_organization_user_type.md))
to avoid repeating previous mistakes with cascading Group permissions. We should
avoid repeating those mistakes while finding a route to deliver AR-scoped roles
as an interim measure until Teams is delivered.

### Why Groups became a permissions system

GitLab's existing permissions model has at least 6 overlapping systems (base
RBAC, custom roles, settings-based overrides, visibility controls,
authentication layers, and approval/cap systems) with 52+ modifiers that
interact in contradictory and unpredictable ways. A single user action can be
blocked by up to 6 different settings at different levels, with no visibility
into which one is the blocker.

This did not happen by design. Groups were the only available organizational
entity, so every feature that needed access management attached itself to
Groups. Over time, Groups became simultaneously an organizational hierarchy, a
permission inheritance mechanism, a billing unit, a namespace, and a visibility
boundary. Users cannot form a reliable mental model of what they are allowed to
do, and administrators cannot answer "who can do what, where, and why."

Organizations is the successor entity to Groups at the top level, so there is
pressure to attach permissions to it. It is the path of least resistance:
Organizations exists, users exist within it, so why not use it to manage
access? A permissions system tightly coupled to an organizational entity
accumulates modifiers over time. Today it is "Org Admin can manage AR."
Tomorrow it is "Org Admin can manage AR, unless the repo is flagged private,
unless the user was invited externally, unless..." The endpoint is the same
place Groups arrived.

### AR's authorization model

[Artifact Registry ADR 021](../../artifact_registry/decisions/021_authorization.md)
is the best available specification given what was possible to agree on. It is
not a foundation that can be built on indefinitely without revisiting, and
Teams is the mechanism by which the current compromises can be unwound. ADR 021
does not require Organizations to own permissions, and its structure is
compatible with the Teams direction. The model has three layered mechanisms:

1. **Role assignment** via the Auth platform's Relationships API. A principal
   is assigned one of four product-specific roles at the organization level,
   with optional repository-level overrides.
1. **Access rules**. For artifact operations, the set of roles that hold a
   permission can be tightened at the namespace or repository level. Rules can
   only tighten, never expand.
1. **Bootstrapping**. Organization Owners receive full access automatically, so
   someone can assign roles before any explicit assignments exist. This stays in
   sync as ownership changes (a removed owner loses access too), rather than
   being a one-time grant at first activation. It is already built (see
   [Create Org Owner role assignments for organisation owners](https://gitlab.com/gitlab-org/gitlab/-/work_items/601665)).

The four AR roles are independent permission buckets, entirely distinct from
platform roles. See
[AR ADR 021](../../artifact_registry/decisions/021_authorization.md) for what
each role can do.

Organization membership grants none of these. Access is closed-by-default,
aligned with GCP, AWS, and Azure, and is what enterprise customers require as a
condition of purchase.

The Auth platform stores role assignments (Relationships API) and provides the
policy evaluation engine (GLAZ/Cedar). AR owns the role definitions, permission
model, and access rules, and evaluates every decision locally without calling
back to GitLab during request processing. Organizations owns the UI for making
and viewing those assignments. The UI is shown to any Artifact Admin, and
write authorization (not an Org Admin check) decides what they can change, so
Organizations does not make an authorization decision of its own.

### The access-assignment problem

The AR closed-by-default model with product-specific roles is correct for the
first product. It becomes a scaling problem by the third or fourth. Each add-on
product that follows AR will define its own roles, its own assignment surface,
and its own management UI. Without a shared mechanism, Org Admins will manage
access across a growing list of product-specific role systems, each with its
own mental model, UI, and assignment overhead. This is the same dynamic that
produced Group-based permissions complexity, replicated at the modular product
level.

The UX team has already documented that the choices made for AR's auth MVC set
the pattern for all subsequent add-on products on Organizations. Branch rules
and settings-related technical debt are an example of how insular, short-term
access management decisions accumulate.

### Auth team capacity and Cells

The Auth team (Sec:SSCS) owns GATE, GLAZ/Cedar, the IAM service, Cloud Connector
v2, and OAuth for Organizations. These workstreams compete for the same small
group of engineers. AR and Cells/OAuth for Organizations have been competing for
that capacity, and the April 24 review escalated this to leadership. The
resolution was an interlock change request moving GATE to FY27 Q4, which
favoured AR by deferring the GATE-dependent OAuth work.

A proof of concept ([MR !236139](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/236139))
demonstrates an alternative for Cells' cross-cell OAuth problem using the
Topology Service. It publishes OAuth application data as Topology Service
claims, uses routable token prefixes for HTTP Router-level routing, and queries
the Topology Service to resolve which cell owns a user account. It avoids
implementing a full-stack IAM service and instead unblocks OAuth for a specific
subset of customers and functionality, accepting a known level of technical
debt in exchange for earlier progress.

The Auth team's assessment identifies three categories of that debt:

1. Work that becomes redundant once IAM is authoritative (Rails/Doorkeeper
   overrides).
1. Work that conflicts with IAM implementation already landing (Workhorse proxy
   for `/oauth/*`, token issuance/revocation APIs).
1. Work requiring cleanup (DB schema, non-persisted records hydrated from
   Topology Service claims).

The architectural objection is that the Topology Service was scoped to routing
only, and the November 2025 architecture decision explicitly excluded auth data
from it. Pressure to deliver Cells is leading us to consider an exception to
that decision. The disagreement over the size of the debt is for Cells
leadership to resolve. GATE has been in development since at least April 2025
and its timeline has already slipped to FY27 Q4.

## Decision

1. **Organizations does not own permissions.** The scope of Organizations is
   deliberately and permanently narrow: **user membership** and **user
   administration**. Any permissions work on Organizations recreates the
   technical debt that Group-based permissions accumulated over a decade. This
   is the intended design, not a temporary limitation, and it should be held as
   a firm boundary.

   Organizations owns:

   1. User membership: which users belong to an Organization.
   1. User administration: the ability for an Org Admin to manage that
      membership.
   1. User onboarding (TLG to Organization migration).
   1. The minimum viable UI for Artifact Admins to assign AR roles to users.
   1. Sending owner changes to the AR bootstrapping sync (see
      [Revoke Artifact Registry owner role on organization removal](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/253370)).

   Organizations does not own:

   1. Role definitions or permission policies of any kind.
   1. Inherited access to any module (AR access is closed-by-default).
   1. The long-term permissions platform, which belongs to AuthZ and Teams.
   1. General-purpose RBAC, role cascading, or permission inheritance.

1. **Teams is the mechanism for access assignment, and must be funded.** Teams
   is the long-term solution to GitLab's access-assignment problem: it replaces
   the practice of overloading Groups as ad-hoc sets of people, which today
   diverges, conflicts, and accumulates debt across every product. Teams is
   **not** a permissions platform. Roles and the authorization model remain
   AuthZ's responsibility, and Teams complements that platform by providing a
   reusable **principal** for those mechanisms to assign access to.

   A Team is a new authorization principal (a named set of users) that behaves
   exactly like the User principal does today, with one added rule: granting an
   access level or role to a Team applies it to every member. Instead of
   assigning AR roles to individual users, then Duo roles to individual users,
   then Security Scanner roles to individual users, an Org Admin assigns users
   to a Team and assigns the Team to a resource. Products define what a Team
   member can do within their scope. Teams introduces no new roles, only a new
   principal, so the number of assignment operations scales with the number of
   Teams, not with the product count.

   Anywhere a user can be assigned today (Groups, Projects, and later
   org-level resources like Artifact Registry), a Team can be assigned using
   the same role and access-level catalog. How a Team is assigned to an
   org-level resource is therefore the same question as how a user is assigned
   to it. That is a resource-model and AuthZ question, not a Teams question.
   In short, Teams is a principal provider (membership), not a permissions
   owner.

1. **AR's delivery path does not depend on resolving Cells' OAuth approach.**
   Whichever way Cells resolves cross-cell OAuth, AR needs only two components
   from the Auth team, and Cells should not compete with them for capacity:

   1. **IAM Data Access** for the Relationships API
   1. **GLAZ** as the policy engine sidecar

   [AR ADR 021](../../artifact_registry/decisions/021_authorization.md) already
   uses both in closed beta (roles assigned through the Relationships API,
   evaluated by GLAZ), so GLAZ is a closed beta need as well as monetized beta.

## Alternatives considered

Without Teams, there are three alternatives:

1. **Each product builds its own role management.** This is what is happening
   now with AR, and it produces fragmentation, inconsistent UX, and an Org Admin
   experience that degrades with every new product.
1. **Permission logic migrates back to Organizations.** This is the mistake
   described in Decision 1.
1. **Access management stays broken at scale.** This is where GitLab's
   Group-based model already is, and where enterprise customers are already
   applying pressure.

## Consequences

### Positive

- Organizations stays small and avoids accumulating the modifiers that made
  Group permissions unmanageable.
- Teams and AR are compatible. ADR 021 was designed with Teams in mind: role
  assignments made through the Relationships API in the first iteration are
  structured as relation tuples, the same primitives Teams will use. When Teams
  is ready, the assignment surface changes (a Team principal rather than an
  individual user) but the underlying authorization model does not, because a
  Team is a new principal type that the existing assignment primitives already
  understand. No migration cost is introduced by the first-iteration
  implementation. The cost comes only from workarounds that bypass the
  Relationships API.
- Each team's boundary is clear: Auth stores assignments and evaluates policy,
  AR owns roles and access rules, and Organizations owns membership and the
  assignment UI.

### Negative

- Teams is currently unfunded. The cost of not funding it is deferred, not
  avoided, and it will be paid in every add-on product shipping decision until
  Teams exists.
- Organizations must deliver an assignment UI for AR roles without owning the
  roles behind it, and that UI is currently without a confirmed engineering DRI.
- AR's four roles are a compromise rather than a principled design. Teams is
  the route to revisiting them.

### AR milestone requirements

These are the requirements this decision places on the AR betas.

**Closed Beta (API-only, design partners):**

1. Relationships API operational (on the critical path).
1. AR implements first-iteration role resolution (querying the Relationships
   API directly).
1. Bootstrapping mechanism for Organization Owners implemented (R6, done).
1. [Interface agreement](../../artifact_registry/agreements/auth.md) updated to
   reflect product-specific roles from Artifact Registry ADR 021.
1. AR team manages onboarding manually, so no Organizations UI is required yet.

AR needs two GATE components for the closed beta: IAM Data Access (the
Relationships API) and GLAZ. The rest of GATE (such as identity federation and
key serving) is not needed in beta, where the interim uses Cloud Connector v1.

**Monetized Beta:**

1. Relationships API stable and production-validated from closed beta.
1. GLAZ/Cedar policy evaluation engine operational.
1. Organizations user management UI, so Artifact Admins can view and update AR
   role assignments.
1. Internal visibility semantics resolved.
1. Bootstrapping confirmed at scale.

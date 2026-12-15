---
owning-stage: "~devops::tenant scale"
title: 'Organizations ADR 019: Data severance and the scope of Organization isolation'
description: "Establishing data severance as the mechanism that moves an Organization from non-isolated to isolated, and defining what the isolation boundary includes."
creation-date: "2026-10-15"
authors: [ "@mandrewsgl" ]
toc_hide: true
---

## Context

[Organization Isolation](../isolation.md) describes isolation as a
constraint the application enforces, but not how an Organization that
is non-isolated today reaches that state, or what happens to the data
already crossing its boundary.

[ADR 008](008_non_isolated_organizations_gitlab_com.md) and
[ADR 015](015_non_isolation_is_permanent.md) establish that
non-isolation is a valid, permanent state.
[ADR 016](016_user_context.md) defines the Organization filter rule for
org-scoped finders. The transition _itself_ remains undefined.

Isolation exists to serve Cell migration. The Cells architecture has no
general shared, cluster-wide data layer, and isolation is what lets an
Organization move without one.

Enforcement has so far been pursued mainly as automatic scoping of all
read queries via the `gitlab-database-data_isolation` gem. That is
untested, because no Organization is isolated yet, and does not produce
a guarantee on its own. This ADR records a different emphasis.

## Decision

### Isolation is an application-enforced boundary

Isolation gives us an assertable boundary around an Organization's data
so it can be moved, and reduces unwanted interaction from outside. It
is a governance and visibility control and a layer of defence in depth,
comparable to group and project visibility. It is not a hard boundary
(such as a separate database per customer, or row-level security) and we
will not describe it as one. Customers whose requirement is a hard
tenancy guarantee are served by GitLab Dedicated. An application-enforced
boundary can be established incrementally and verified by inspection;
a hard boundary could not.

### Severance creates isolation; enforcement preserves it

An Organization becomes isolated through **data severance**: a one-way,
customer-initiated process that removes every relationship reaching
across the boundary, leaving the data self-contained. In priority
order:

1. **Severance** makes the data an island. Without it, the Organization
   arrives on its Cell carrying references it cannot resolve.
1. **Write protection** keeps the island intact. The Organization
   boundary must be protected on database writes so that no bridging
   occurs, before and after the crawl. Policies have a role to play:
   they are the right place to block cross-boundary actions that users
   take through the UI and API, with a clear message. They do not cover
   background jobs or console access, so the database layer is the
   backstop that protects the write itself. The mechanism is still to be
   decided (see Consequences).
1. **Read scoping** is applied to the specific surfaces where outside
   data is otherwise user-visible.

Read scoping is targeted, not generic. Automatic scoping of all reads
at the Rails application level is no longer a precondition of isolation;
query isolation becomes opt-in per code path, covering mentions,
invites, related items, group and project sharing, and autocomplete.

These are product correctness problems regardless. Identifying the full
set of affected code paths is the substantive work. The rule in
[ADR 016](016_user_context.md) is unchanged; this concerns the broader
rewriting of reads.

### Isolation state is asserted by crawling the data graph

An Organization is marked isolated only on the evidence of a completed
crawl that enumerates every relationship leaving its data graph. The
crawl does not assume sharding keys are correct, so it validates
sharding rather than depending on it. Sharding remains required for
aligning and moving data, but is not a precondition for assessing
isolation.

Correct sharding is also not sufficient. A table can be sharded
correctly and still represent data that crosses the boundary. For
example, `group_group_links` rows are sharded, but each one links two
groups that can belong to different Organizations. The crawl therefore
follows relationships between records, and does not stop at checking
that each record carries the right sharding key.

Organizations that have never formed an external
relationship are identified by the same crawl and need no severance.

### What the boundary includes

Included: all data reachable from the Organization's sharding keys
(`organizations`, `namespaces`, `projects`) across the `main`, `ci` and
`sec` databases; its top-level groups and their contents; and the
accounts of consenting members, with the personal namespaces and
projects those accounts own.

Excluded: accounts of members who have not consented and anything they
own, and resources that must stay unique cluster-wide, as described in
[Organization Isolation](../isolation.md).

Severance resolves the rest: memberships held by non-members, forks of
external projects, contributions authored outside the Organization, and
references to data in another Organization. The customer is shown what
severance will remove, as a report generated from the crawl, rather
than a reversible preview of an isolated state.

Severance is not automated end to end. Many of these relationships need
a decision only the customer can make, and removing them is
destructive, so it needs careful handling. The customer reviews the
report and vets or resolves the relationships it lists before anything
is removed. Tooling reduces the effort of that review but does not
replace it.

### Account ownership is opt-in and independent of isolation

Account ownership is a sub-process of severance, but does not depend on
isolation and will not be sequenced behind it. An Organization may take
ownership of its users while remaining non-isolated.

1. Consent is opt-in and given per account. Absence of consent is not
   consent.
1. Without consent we do not move the account or its data. We create a
   new Organization-owned account and link it to the prior one where we
   can. Email addresses must be unique, so the new account cannot reuse
   an address still held by the prior account. How the two are
   reconciled is not decided here and needs its own decision.
1. A personal namespace cannot be detached from the account owning it,
   so consent is not collected per project. A user who wants to retain
   content moves it out before consenting.
1. An Organization with an incomplete consent process cannot be
   isolated or migrated.

## Consequences

1. Severance, write protection and the crawl become the critical path
   for Cell migration. Generic read scoping does not. The crawl is part
   of the severance work, not a separate workstream.
1. The `gitlab-database-data_isolation` gem is retained and applied
   selectively. The work shifts to finding the code paths that need it.
1. Organizations that are already isolated can migrate with no
   customer-facing severance step.
1. Account ownership can be offered on the legacy Cell as a feature in
   its own right, in parallel with isolation work.
1. Isolation must not be positioned as a hard security or data
   segregation guarantee. It can be described as governance, visibility
   and defence in depth.
1. The phased rollout in [Organization Isolation](../isolation.md) still
   describes enforcement as a global constraint on reads. Revising it is
   follow-up work under
   [Phase 2](https://gitlab.com/groups/gitlab-org/-/epics/11838) and
   [Phase 3](https://gitlab.com/groups/gitlab-org/-/epics/11839).
1. The mechanism for blocking cross-boundary writes remains undecided.
   The existing mechanism detects such a write asynchronously and marks
   the Organization non-isolated after the fact. Blocking requires an
   in-transaction check with a cost on write performance, and needs its
   own decision record.

## Open questions

These need an end-to-end proof of concept to answer.

1. How long does it take to crawl the data graph for Organizations of
   different sizes?
1. How is the crawl triggered, and by whom?
1. How long does the severance process take? It cannot take so long that
   only a handful of Organizations ever become isolated. The goal is for
   isolation to be the default state.
1. Where does write protection sit and how is it enforced? See the
   undecided write-blocking mechanism above.

## Alternatives considered

1. **Automatic scoping of all read queries as the primary enforcement
   mechanism** - rejected as a precondition, retained as a possible
   later step. The production cost is unknown and unmeasurable until an
   Organization is isolated, and it produces no guarantee on its own
   because it can be bypassed and does not cover hard-coded SQL. The
   surfaces that leak are enumerable product features, better fixed
   directly.
1. **Treating isolation as a hard security guarantee** - rejected. The
   available mechanisms do not support the claim, and making it would
   expose us to a worse failure than not making it.
1. **Deriving isolation state from sharding keys alone** - rejected.
   Sharding keys describe where data is expected to belong, not what
   references it. Using them to assert isolation means trusting the
   thing we most need to verify.
1. **A reversible isolation preview** - rejected in favour of the
   severance report. A preview faithful enough to be useful would
   require the application to behave as though the Organization were
   isolated, which is the state the customer is deciding about.

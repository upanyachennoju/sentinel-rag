---
title: "Artifact Registry ADR 001: Organizations as Anchor Point"
owning-stage: "~devops::package"
description: "Decision to anchor the Artifact Registry to Organizations"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The Artifact Registry needs one GitLab entity as its anchor: the boundary that its data, access control and isolation follow.
Two entities could serve:

1. **[Organizations](https://docs.gitlab.com/user/organization/)**: the container for groups and projects, representing a whole company or business unit.
1. **Top-level groups**: the root of the group hierarchy.

A company often has several top-level groups, and its artifacts are shared across them.

## Decision

**The Artifact Registry anchors to Organizations only.**

Everything the registry holds belongs to an Organization, through the namespaces the Organization owns ([ADR-022](022_namespace_decoupling.md)).
There is no top-level group anchor, so there is one implementation path.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Every namespace is anchored to an Organization.** On GitLab, a namespace's anchor names an Organization, never a group, project or user. | Yes: every namespace's anchor names an Organization |
| 2 | **Everything belongs to one namespace.** Repositories, artifacts and lifecycle policies each belong to exactly one namespace, and through it to one Organization, so an Organization's data can move between Cells as a unit. | Yes: every record is attributable to exactly one namespace |
| 3 | **Namespaces are isolated.** No request or reference in one namespace reaches another namespace's records. | Yes: an operation scoped to one namespace never reads or changes another namespace's records |

## Consequences

### Positive

1. **One boundary for the whole company**: an Organization spans its top-level groups, so one namespace can serve all of them, with no permissions kept in sync across groups.
1. **No migration later**: customers start on the entity that replaces top-level groups as the organizational boundary, so their registries never move from groups to Organizations.
1. **Aligned with Cells**: Organizations are the Cells sharding boundary, so registry data moves with its Organization.

### Negative

1. **Organizations are required**: a customer without an Organization cannot use the registry, so it is available on an installation type only where Organizations are.

## Alternatives

### Do nothing: keep artifacts in projects and groups

Keep artifacts in the Package Registry and the Container Registry, attached to projects and groups.

Rejected: a company's artifacts, access rules and storage span many groups and projects, and nothing above the top-level group ties them together.

### Top-level groups

Anchor the registry to top-level groups, and move to Organizations later.

Rejected:

- Customers would move their registries from groups to Organizations later.
- A company with several top-level groups, as GitLab has, would split its registry, or need a separate group for artifacts with permissions kept in sync across groups.

### Both Organizations and top-level groups

Offer the registry at either level.

Rejected: two implementations to build and keep consistent, for a top-level group path that customers would leave anyway.

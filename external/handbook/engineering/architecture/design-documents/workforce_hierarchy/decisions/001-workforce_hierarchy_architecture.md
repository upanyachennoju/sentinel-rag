---
owning-stage: "~devops::analytics"
title: 'ADR-001: Workforce Hierarchy Architecture'
description: 'The workforce hierarchy is read-only reference data of units. A daily full snapshot from a vendor-neutral source updates PostgreSQL, and Siphon replicates it to ClickHouse for history.'
status: accepted
creation-date: "2026-11-12"
authors: [ "@pshutsin" ]
---

<!-- vale gitlab.FutureTense = NO -->

## Context

Customers organize people in an HR system, such as Workday. GitLab groups do not match that structure, so
GitLab cannot tell which users belong to which part of the customer's organization.

The [design document](../_index.md) sets these constraints:

- The sync runs with no manual work after setup.
- A new HR source changes no table and no API.
- HR people link to GitLab users, with administrator overrides.
- Consumers read the hierarchy through GraphQL and reusable services.
- The integration works on GitLab.com, Self-Managed, Dedicated and air-gapped instances.
- The hierarchy grants no access.
- Target scale: 50,000 people and 10,000 units per tenant.

## Options Considered

| Option | Why it was rejected or chosen |
| --- | --- |
| Tree of people linked by manager ([MR 261107](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261107)) | Rejected. Reporting lines change often. One manager tree supports only one hierarchy type |
| **Tree of units, one tree per unit type** | **Chosen.** Units are stable. Free-text unit types support several hierarchies with no schema change |
| Teams or groups as storage | Rejected. Both carry access semantics |
| **Separate read-only reference data** | **Chosen.** No permission check reads it, so it cannot change access |
| Delta sync | Rejected. HR reports are full snapshots |
| **Daily full snapshot, only changed rows written** | **Chosen.** Each run is self-healing. Unchanged rows send no event to Siphon |
| Ingest into ClickHouse first | Rejected. Rails needs the current state in PostgreSQL. A second path duplicates Siphon |
| History in PostgreSQL | Rejected. ClickHouse serves history reads, and Siphon delivers every change |
| **PostgreSQL for current state, ClickHouse through Siphon, history in ClickHouse** | **Chosen.** One ingestion path in Rails and one export path |
| [Integration Factory](https://gitlab.com/gitlab-org/orbit/experiments/glintf-design) | Not adopted now. It is an experiment, and no production integration runs on it. We can re-evaluate it later |

## Decision

**The workforce hierarchy is read-only reference data of units. A daily full snapshot from a vendor-neutral source
updates PostgreSQL. Siphon replicates PostgreSQL to ClickHouse, which keeps the history. GraphQL reads ClickHouse,
or the PostgreSQL current state when ClickHouse is not available.**

### Purpose and naming

- The hierarchy is reference data. It is not a principal or a container. It is separate from groups and
  [Teams](../../teams/_index.md).
- Code uses the `Workforce` namespace. Workforce concepts are never named "organization", to avoid confusion with
  [Organizations](../../organization/_index.md).

### Tenant

- The tenant is the root group on GitLab.com, and the organization on Self-Managed and Dedicated.
- GitLab.com later moves to the organization as tenant ([work item 634509](https://gitlab.com/gitlab-org/gitlab/-/work_items/634509)).
- A tenant has one source. It can have several workforce hierarchies, but at most one hierarchy per unit type.
- The integration is configured at tenant level only. It does not propagate to subgroups or projects.

### Data model

Tables use the `workforce_` prefix in `gitlab_main_org`, with the tenant as sharding key.

| Entity | Attributes |
| --- | --- |
| Hierarchy | Tenant, integration, unit type, last sync status and time |
| Unit | External ID, name, type, parent, ancestry path, manager external ID, manager user |
| Person | External ID, full name, matched user |
| Unit membership | Person, unit, type |
| Defect | Subject kind, reason, locator. Latest run only |
| Identity override | External person ID, user |

- There is one tree of units per unit type. A person has at most one unit per type. A unit has at most one manager.
- Unit type is free text. A new type, such as cost center, needs no schema change.
- A hierarchy holds the units of one unit type. A tenant has at most one hierarchy per unit type.
- A sync run updates all hierarchies of the tenant, because the tenant has one source.
- A unit's parent has the same type. The store never contains a cycle, not even between batches.
- The ancestry path works like [`traversal_ids`](https://docs.gitlab.com/development/namespaces/): a subtree is
  one range scan.
- A person's manager is not stored. Only units have managers.
- Deleting a user clears the link and removes the user's identity overrides. The person and memberships stay.
- An identity override references the external person ID, not a person row. It stays when the person is absent
  from a snapshot and applies again when the person comes back.

### Sources

All sources implement one vendor-neutral contract. A source returns units (ID, name, parent ID, manager ID) and
people (ID, name, work email, unit ID per type).

1. **Workday RaaS API.** Two customer-built reports. OAuth 2.0 refresh token of an Integration System User.
   The customer controls which columns the reports expose.
1. **Workday RaaS file.** Upload of the same reports, for air-gapped instances. File formats differ by provider,
   so each file import is tied to a provider.

### Sync

- Daily, plus a manual trigger. One run per tenant at a time. 30-minute manual cooldown on GitLab.com only.
- Fetch and validate the full snapshot first. A failure changes nothing.
- The source is the source of truth. A complete, valid snapshot is applied as received, even if it removes most
  people or units. To recover from a wrong snapshot, fix the source and start a manual sync.
- Apply in batches of at most 5,000 rows, units root to leaf, then people, then memberships. Removals last.
  No transaction spans the snapshot. A restarted run converges to the same state.
- Unchanged rows are not written, so Siphon receives no event for them.
- Invalid rows become defects, as the table below shows. The run succeeds.
- Logs hold identifiers of tenant and run, and counts. Never personal data.

| Invalid row | Result |
| --- | --- |
| Person or unit with a missing or duplicate ID | The row is left out |
| Unit with an unknown parent or a parent cycle | The unit stays, with no parent. It becomes a root |
| Unit with a manager who is not in the people data | The unit stays, with no manager |
| Person with an empty or unknown unit | The person stays, with no membership of that type |
| Person with a work email that another person also has | The person stays unmatched |

Defects never appear in read results. A run clears the previous defects only after the snapshot passes
validation, and writes the new defects when it finishes.

#### Sync workflow

The following diagram shows one sync run for a tenant.

![Workforce hierarchy sync workflow](/images/engineering/architecture/design-documents/workforce_hierarchy/sync-workflow.svg)

<!-- To edit, open the SVG in Excalidraw. The scene is embedded in the file. -->

### Identity matching

- Matching uses pluggable strategies.
- Candidates are users of the tenant only: members of the root group hierarchy on GitLab.com, active users of
  the organization elsewhere.
- First strategy: work email against confirmed GitLab emails. Email is never persisted or logged.
- Administrator overrides are stored by external person ID. They win over strategies and persist across syncs.
- Unmatched is a normal state, not a defect.

### Storage and history

- PostgreSQL holds the current state. Ingestion stays in Rails.
- Siphon replicates the tables to ClickHouse. No second export path.
- ClickHouse builds the history. The method is not defined yet. A separate decision can define it later,
  for example with a slowly changing dimensions (SCD) solution.

### Read API

For each unit, GraphQL returns: name, type, parent, manager user (`null` if unmatched), direct members, and
members including descendants. Members are GitLab users.

- An optional point in time selects a past state. The default is the current state.
- With ClickHouse, all reads use ClickHouse. The current state lags PostgreSQL by the Siphon replication delay.
- Without ClickHouse, reads use the PostgreSQL current state. A point-in-time read returns an error.
- Resolvers call reusable services. Other features can use the services directly.
- Every read is authorized.
- No HR identifiers, HR names of people, emails or unmatched people.
- Read-only. Subtree with members under 100 ms per page at target scale.

### Data protection

- Only the HR attributes in [Data model](#data-model) are stored.
- The integration stores the source settings and credentials, such as the OAuth 2.0 refresh token.
  Credentials are encrypted at rest.
- Deleting the integration removes all tenant hierarchy data in batches. Deactivating it keeps the data.
- Integration and override changes are audited.
- The separate history decision defines history retention and erasure.

## Consequences

### Positive

- A new source or a new unit type changes no table and no API.
- Each full snapshot repairs the result of a failed or partial earlier run.
- Siphon is the only export path. Unchanged rows add no load to replication or history.
- Air-gapped instances get the same data through file import.
- The hierarchy cannot change access, because no permission check reads it.

### Negative

- HR changes reach GitLab up to one day later, unless an administrator triggers a manual sync.
- Each run fetches and validates the full snapshot, also when few rows changed.
- No transaction spans the snapshot. During a run, readers can see a partly applied snapshot.
- A wrong but valid snapshot from the source removes people or units until a corrected snapshot syncs.
- With ClickHouse, the current state lags PostgreSQL by the Siphon replication delay.
- Without ClickHouse, there is no history, and point-in-time reads return an error.
- A person with no confirmed GitLab email that matches stays unmatched until an administrator adds an override.
- A tenant cannot combine several sources.
- History behavior depends on a separate decision, which is not written yet.

## Related Documents

- [Workforce hierarchy integration](../_index.md)
- [Data Insights Platform (DIP)](../../data_insights_platform/_index.md)
- [Teams](../../teams/_index.md)
- [Organizations](../../organization/_index.md)

---
title: "Artifact Registry ADR 010: Data Retention"
owning-stage: "~devops::package"
description: "Decision on data retention policies for artifacts, audit logs, and cached content"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The Artifact Registry manages data through two complementary mechanisms:

1. **Retention**: Time-based expiration that sets the maximum lifespan for artifacts
1. **Cleanup**: Active processes that remove data (lifecycle policies, garbage collection)

These mechanisms operate independently. Retention defines when artifacts become eligible for deletion; cleanup executes the deletion.

| Mechanism          | Purpose                                                     | Scope                    | Configurable |
|--------------------|-------------------------------------------------------------|--------------------------|--------------|
| Default retention  | Maximum artifact lifespan                                   | Organization-wide cap    | Yes          |
| Lifecycle policies | User-defined cleanup rules                                  | Repository or Org level  | Yes          |
| Garbage collection | Infrastructure cleanup                                      | Namespace                | No           |
| Soft delete        | Recovery window before hard delete                          | Organization-wide        | No           |

### Release Phasing

Until the trash ships, a delete is permanent: it removes its target with no recovery path, and deleting a repository deletes its contents. A typed repository-name confirmation in the UI and an explicit destructive intent on the API guard that risk (see [ADR-009](009_api_design.md#repository-deletion)).

Soft delete, restore, trash, and expiration ship together as one feature, the trash, in the API and the UI. Soft delete stays the target state this ADR describes, so what the sections below say about soft delete, restore and the trash applies once it ships.

Until the soft delete and hard deletion phases of a suspension ship, a suspension does not advance past the write-blocked phase (see [Subscription Expiration](#subscription-expiration)): the namespace stays read-only until the plan is renewed, and the suspension itself deletes nothing. The notice at suspension says only that the namespace is read-only. The later notices ship with those phases, and ending access without them would cut off pulls with no warning.

### Deletion Precedence

Once the trash ships, every deletion trigger (manual deletion, lifecycle policy, retention expiration) goes through soft delete. This provides a consistent recovery window regardless of the trigger, protecting against bugs or misconfigured retention periods. The lifecycle purger permanently removes soft-deleted artifacts after the soft delete window expires, and garbage collection reclaims the blobs they leave. Until then, every trigger deletes permanently. A cache eviction never enters the trash ([Cache Retention](#cache-retention)).

## What Must Always Hold

These rules bind every feature that deletes or retains data.

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Once the trash ships, every deletion trigger goes through soft delete.** Manual deletion, lifecycle policy and retention expiration all mark artifacts for deletion rather than removing them. Soft delete is always on and not user-configurable. A cache eviction never enters the trash. | Yes: a test per trigger that no path deletes permanently |
| 2 | **Until the trash ships, a delete is permanent.** Manual deletion, lifecycle policy and retention expiration all remove their target with no recovery path, and deleting a repository deletes its contents. | Yes: a test per trigger that it offers no restore |
| 3 | **Default retention is an Organization-level cap.** It applies to all artifacts regardless of tags or lifecycle policies, and a download resets it. Lifecycle policies can delete sooner, never later. | Yes: tests on the expiry computation |
| 4 | **Garbage collection reclaims only unreferenced blobs.** A blob is reclaimable only when no attachment in its deduplication boundary references it. Garbage collection is not user-configurable. | Yes: a test that no setting reaches it, and one that it reads only attachments |
| 5 | **Every deletion audit entry records its trigger.** The trigger is manual, lifecycle policy or retention expiration. A user's eviction of a cached copy records it as manual; cache retention's eviction writes no deletion audit entry, and neither does garbage collection ([Audit Log Retention](#audit-log-retention)). | Yes: a test per trigger on the audit entry |
| 6 | **Every permanent deletion uses the storage provider's deletion.** The object is deleted through the provider's API and the database record is hard-deleted. | Yes: tests on each permanent-deletion path |
| 7 | **A deletion propagates to every replica.** No replica keeps a deleted blob or its metadata. | Yes: a drift check comparing the blobs and metadata of every replica |
| 8 | **A suspended namespace accepts no writes.** It starts in the write-blocked phase of the [Subscription Expiration](#subscription-expiration) table: pull is allowed and push is blocked. Until the soft delete and hard deletion phases ship, it stays in that phase and the suspension itself deletes nothing. Once they ship, access ends after the write-blocked phase. | Yes: tests that a suspended namespace serves pulls and refuses pushes and that the suspension itself deletes nothing, plus a test per later phase once it ships |

## Artifact Retention

Retention defines the maximum time an artifact can exist without being accessed.

### Default Retention Period

Artifacts unused for 365 days are automatically deleted. This default prevents unbounded storage growth, while [extending retention](#extending-retention) accommodates customers with longer retention needs. This Organization-level default:

- Applies to all artifacts regardless of tags or lifecycle policies
- Acts as a cap: lifecycle policies can delete sooner, but cannot extend retention beyond this limit
- Resets when an artifact is downloaded

Organization administrators can adjust the default period. The 365-day value applies unless explicitly changed.

## Soft Delete

Until the trash ships, a delete is permanent (see [Release Phasing](#release-phasing)).

Once it ships, soft delete is always enabled and not user-configurable. All deletions (manual, lifecycle policy, retention expiration) mark artifacts for deletion rather than removing them immediately. Users can restore soft-deleted artifacts until the hard deletion window expires. Optional soft delete leads to accidental permanent data loss.

Whether soft-deleted artifacts are visible in the UI is a display concern, not a retention concern.

## Virtual Repository Caches

Virtual repositories cache packages from upstream registries. Cached content has separate retention and cleanup rules from hosted artifacts. How long cached metadata stays fresh controls staleness, not deletion.

## Audit Log Retention

Audit logs capture security-relevant operations:

| Log Category                                                    | Default Retention | Rationale               |
|-----------------------------------------------------------------|-------------------|-------------------------|
| Security events (auth failures, permission changes)             | 365 days          | Matches the GitLab [Records Retention & Disposal](/handbook/security/policies_and_standards/records-retention-deletion/) policy for production audit logs (1 year) |
| Administrative operations (policy changes, repository creation) | 365 days          | Matches production audit log retention for consistent change tracking |
| Artifact operations (upload, download, delete)                  | 60 days           | Most operational issues surface within this window; Meets the 60-day minimum for critical system activity logs |

Deletion audit entries must record the trigger (manual, lifecycle policy, or retention expiration) to support debugging and compliance investigations.

Garbage collection writes no deletion audit entry. It never decides which artifact to keep ([ADR-025](025_garbage_collection.md#summary)), so no repository or artifact delete has it as its trigger. The event it emits for every object delete is the record of its reclaims ([ADR-025](025_garbage_collection.md#operations)): if a reclaim breaks a pull or a publish, that event is how support finds the blob. The cost is that the event is an ordinary log record, not an audit entry: a deployment that logs above the informational level drops it, and it is kept only as long as the deployment keeps its logs, not for the periods in the table above.

Background jobs purge logs exceeding retention periods.

## Garbage Collection

Garbage collection reclaims blobs that no artifact references any longer, within its deduplication boundary (see [ADR-002](002_storage_deduplication_scope.md)). Unlike retention and lifecycle policies, garbage collection is not user-configurable.

Deleting an artifact removes its attachment record. Once a blob has no attachments left within the boundary, garbage collection deletes the object from storage and then the blob record. Reclamation is deferred rather than immediate, so a re-push can rescue a recently dereferenced blob. [ADR-025: Garbage Collection](025_garbage_collection.md) records the full model, the coordination protocol, and the safety properties.

### Soft Delete Expiry

Background jobs permanently remove soft-deleted artifacts after the soft delete window expires.

### Secure Disposal

All permanent deletions (garbage collection, soft delete expiry, retention expiration) rely on the storage provider's secure deletion mechanisms, in accordance with the [Records Retention & Disposal](/handbook/security/policies_and_standards/records-retention-deletion/) policy. For object storage, this means the physical file is deleted through the provider's API. Database records are hard-deleted from PostgreSQL. Audit log entries for the deletion itself are retained per the [audit log retention](#audit-log-retention) periods, except for garbage collection, which writes none.

## Backup Retention

Backup retention for the Artifact Registry's PostgreSQL database and object storage is a platform responsibility and follows the deployment's standard backup policies: GitLab.com follows the existing GitLab backup schedules, and GitLab Dedicated and GitLab Self-Managed administrators configure their own.

Backups may contain artifacts that retention policies, lifecycle policies, or garbage collection have already deleted. Restoring from backup may reintroduce them. This is expected behavior and the normal retention and cleanup cycle will re-process them.

## Storage Class Transitions

Storage class management is a **platform responsibility**. The Artifact Registry does not manipulate storage classes; deployment administrators configure transitions on their storage provider when supported, for example with GCS [Autoclass](https://cloud.google.com/storage/docs/autoclass) or S3 [Intelligent-Tiering](https://aws.amazon.com/s3/storage-classes/intelligent-tiering/). The service is able to see and operate with artifacts regardless of their storage class.

Storage class transitions are independent of retention and cleanup:

- Artifacts in archive storage are still subject to retention limits and lifecycle policies
- Soft-deleted artifacts retain their storage class until hard deletion
- Virtual repository caches follow the same transitions as hosted artifacts

## Cross-Cutting Concerns

### Multi-Region Replication

When artifacts are deleted by retention policies, lifecycle policies, or garbage collection, the deletion must propagate to all replicas. Whatever replication mechanism the Artifact Registry adopts must ensure that deleted blobs and metadata are removed from all replicas to avoid storage drift and stale data.

### Subscription Expiration

The Artifact Registry is available on Premium and Ultimate and is billed through GitLab Credits.
Only a plan lapse suspends the namespace: the namespace's plan no longer includes the Artifact Registry, for example when the [subscription expires](https://docs.gitlab.com/subscriptions/manage_subscription/#expired-subscription) or is downgraded below Premium.
A lapse is not a suspension: the namespace keeps full access for a 14-day grace period after the lapse, and the suspension starts when the grace period ends.
The grace period ends 14 days after the later of the lapse date and the day the lapse notice was sent, so every namespace gets 14 days' notice.
Every deployment uses the same 14 days.
On Self-Managed and Dedicated they match the license's own grace period, so the registry never restricts before the rest of GitLab does.
Reaching the usage limit does not suspend the namespace (see [Usage Limit Block](#usage-limit-block)).
Usage during the suspension is written off and not billed, apart from the exception in [Billing and Retention by Condition](#billing-and-retention-by-condition).
Renewing the plan within the grace period means the namespace is never suspended, and renewing it later lifts the suspension.
The suspension starts a three-phase lifecycle, with days counted from the lapse, which reuses the existing [soft delete](#soft-delete) and [garbage collection](#garbage-collection) mechanisms.
The monolith owns this clock and calls the registry at each boundary.
A phase is never shortened: when a suspension lands late, each later phase still lasts its full 30 days from when the previous phase actually started.

| Phase | Duration | Access | Description |
|-------|----------|--------|-------------|
| Write-blocked | 30 days after suspension (day 14-44) | Read only (pull allowed, push blocked) | No usage is billed, apart from the exception in [Billing and Retention by Condition](#billing-and-retention-by-condition). Existing artifacts remain accessible, so CI/CD pipelines keep pulling and teams can migrate or renew. [Retention policies](#artifact-retention) and [lifecycle policies](#lifecycle-policies) continue to run. Renewing the plan within this window lifts the suspension. |
| Soft delete | 30 days after write-blocked ends (day 44-74) | No access, data recoverable | Data enters the existing [soft delete](#soft-delete) pipeline. Renewing the plan within this window restores all data. |
| Hard deletion | After soft delete window (day 74+) | N/A | The lifecycle purger permanently removes the data, and [garbage collection](#garbage-collection) reclaims its blobs. |

The namespace's slug (registry handle) follows these phases and is permanently retired at hard deletion. See [ADR-015: Slug Policy (internal)](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/artifact_registry/decisions/015_slug_policy/#slug-lifecycle) for the slug-specific semantics, including reclaim within the soft-delete window.

Notifications follow the same framework defined in the [Notifications](#notifications) section:

- At the lapse (day 0): the plan no longer includes the Artifact Registry, and the namespace becomes read-only on the suspension date
- At suspension (day 14): the namespace is read-only, with the soft deletion date
- 14 days before write-blocked phase ends: upcoming soft deletion
- 14 days before soft delete window ends: upcoming permanent deletion

Each notification states the dates, not a relative time such as "in 30 days".

This timeline is more generous than existing GitLab precedents: [GitLab Duo add-ons retain seat assignments for 28 days](https://docs.gitlab.com/subscriptions/subscription-add-ons/#at-subscription-expiration) after expiration with features unavailable immediately, and standard [GitLab subscription expiration](https://docs.gitlab.com/subscriptions/manage_subscription/#expired-subscription) immediately downgrades to the free tier.
Unlike stateless features such as GitLab Duo, the Artifact Registry stores customer data that cannot be re-created, and losing read access can break production deployments.
Unlike the GitLab core platform, today it has no free tier to fall back to: once the read-only phase ends, the customer loses access completely, not to a degraded experience.

This section covers involuntary suspension (a lapsed plan).
A cancelled subscription follows the same lifecycle when its term ends, until a separate exit path for intentional cancellation is defined in `gitlab-org/gitlab#593942` (confidential, GitLab team members only).

### Usage Limit Block

A namespace that reaches its usage limit gets the usage-limit block, not a suspension:

- Pulls are served and pushes are refused.
- Usage is still billed.
- No deletion clock starts: the block never leads to soft delete or hard deletion.
- The block lifts when the usage limit is raised or the monthly usage resets.

The usage-limit block applies on GitLab.com only.
On Self-Managed and Dedicated, the only restrictions are a plan lapse and, on connected instances, the overage-terms block.

A subscription without accepted overage terms gets the same kind of block.
That block lifts once the terms are accepted.

Suspension and the usage-limit block show their own reason in the UI and in client errors.

### Billing and Retention by Condition

[ADR-022](022_namespace_decoupling.md#namespace-lifecycle) defines the namespace service conditions and lets several apply at the same time.

- Usage is not billed while the namespace is suspended, even when another condition also applies: it is written off.
  The one exception is usage a meter can place only by the period it was logged in: a download served while suspended and logged in a period after the one the suspension is lifted in bills.
  Such a meter also bills nothing for a period that overlaps a suspension.
- Under every other condition, usage is billed until deletion or purge.
  Usage a meter can place only by the period it was logged in is not billed for the period the deletion or purge falls in.
- Retention applies under every condition, until deletion or purge.

## Deferred to Later Iterations

No release builds these yet. Each rule below binds its feature when it ships. The spec that builds the feature takes over its values; until then they live here.

### Extending Retention

By default, all repositories must comply with the Organization's retention policy through strict enforcement. Organization Owners can optionally enable:

- Repository-level exceptions: Allow repositories to extend retention beyond the Organization default
- Indefinite retention: Allow critical artifacts to be retained indefinitely

These mechanisms are designed for regulated industries where multi-year retention is required (for example, SOX or HIPAA).

### Cache Retention

A cached copy is evicted once nobody has downloaded it for 90 days. Eviction removes only the cached copy: the upstream still has the artifact, and the next pull fetches it again. So cache retention is more aggressive than hosted artifact retention, and an eviction is not a deletion: it never enters the trash, has no restore and sends no advance notice.

The window is fixed at 90 days on every remote repository, with no user setting. Configurable windows come with lifecycle policies.

Cache retention is enabled by default. An operator can turn it off for a whole deployment.

Why 90 days and no setting:

- **A short default, such as 7 days, lost.** Builds that run weekly or monthly would re-fetch most of what they pull, and while an upstream is down or has removed an artifact, a short window loses the only copy a client can get.
- **A per-repository setting lost.** It belongs to lifecycle policies, and one window that is long enough serves almost every repository.
- **No cleanup lost.** The cache only grows, and GitLab pays for storage nobody uses.

### Lifecycle Policies

Lifecycle policies are user-defined rules that actively delete artifacts matching specific criteria. They execute more aggressive cleanup than the default retention period:

- Lifecycle policies can delete artifacts before the retention period expires
- Retention deletes artifacts that lifecycle policies miss or ignore
- Neither mechanism can resurrect destroyed artifacts

#### Supported Strategies

| Strategy                | Description                             | Example                                    |
|-------------------------|-----------------------------------------|--------------------------------------------|
| Keep last N versions    | Retain the N most recent versions       | Keep last 10 versions                      |
| Age since last download | Delete artifacts unused within a period | Delete if unused for 90 days               |
| Pattern matching        | Retain artifacts matching a pattern     | Keep `release-*` names; keep `v*` versions |

An artifact that was never downloaded counts as last downloaded at the oldest possible time, so an age-since-last-download rule can delete it.

Lifecycle policies use **keep semantics only**: patterns define what to retain, and everything not matched is eligible for deletion. Conflicting keep and expire rules are hard to reason about.

#### Artifact Targeting

Pattern matching uses one targeting model shared with access rules and virtual repository filters. Each rule specifies a **pattern** and a **target field**, and a rule can combine several target fields. Available target fields vary by artifact type:

| Artifact type    | Target fields                            |
|------------------|------------------------------------------|
| npm              | Scope, package name, version             |
| Maven            | `groupId`, `artifactId`, version         |
| Container images | Image name, tag                          |
| Generic          | Package name, version                    |
| Go               | Module path (decoded), version           |

Using the same targeting model across lifecycle policies, access rules, and virtual repository allow/deny filters enables implementation reuse and a consistent user experience.

### Notifications

The Artifact Registry notifies users before every scheduled permanent removal:

| Trigger                | Description                                                  |
|------------------------|--------------------------------------------------------------|
| Retention expiration   | Artifacts approaching the retention limit                    |
| Lifecycle policy match | Artifacts matching a lifecycle policy scheduled for deletion |
| Soft delete expiry     | Soft-deleted artifacts approaching permanent removal         |

A minimum advance notice of 30 days before retention expiration should be enforced to give users time to download or extend retention on critical artifacts. A cache eviction is not a retention expiration and sends no notice.

### Export and Import

GitLab project export/import may reference artifacts stored in the Artifact Registry. If artifacts have been deleted by retention or lifecycle policies before an export, the export should handle missing artifacts gracefully (for example, by excluding them and logging the omission rather than failing).

### Dependent Features

CI pipelines, merge requests, and other GitLab features may reference artifacts managed by the Artifact Registry. When retention or lifecycle policies delete these artifacts, the **service or application that holds the reference** is responsible for handling the missing artifact gracefully:

- Links to deleted artifacts should display clear messaging rather than generic errors
- API responses for deleted artifacts should return appropriate status codes
- Soft-deleted artifacts should remain resolvable (with a "scheduled for deletion" indicator) until hard deletion

The Artifact Registry does not proactively notify dependent features when an artifact is deleted. Dependent services resolve references at query time and handle missing artifacts accordingly.

## Consequences

### Positive

- **Predictable costs**: Default expiration prevents unbounded storage growth
- **Automatic cost optimization**: Storage class transitions reduce costs for aging artifacts without manual intervention
- **Flexibility**: Organization and repository overrides accommodate diverse needs
- **Recovery capability**: Soft delete protects against accidental deletion
- **Compliance support**: Configurable retention meets regulatory requirements
- **Cache efficiency**: TTL-based management balances freshness with storage

### Negative

- **Onboarding friction**: Users must understand default expiration to avoid surprise deletions
- **Complexity**: Multiple retention levels (Organization, repository, rule) require clear documentation
- **Background load**: Cleanup jobs consume additional resources

## Alternatives Considered

### Require Explicit Policy Before Publishing

Users must configure a lifecycle policy before publishing artifacts.

**Trade-offs**: Prevents accidental storage growth but increases onboarding friction and may discourage adoption.

### Indefinite Retention by Default

Artifacts persist forever unless explicitly deleted.

**Why rejected**: Leads to unbounded storage growth and cost surprises. Most users forget to configure cleanup policies, resulting in accumulated stale artifacts.

### API-First Soft Delete

Ship soft delete on the API first, and restore, trash, and expiration later.

**Why rejected**: Five flows break once the UI is absent:

1. An invisible record holds a repository name that is immutable and globally unique ([ADR-009](009_api_design.md)).
1. The same Delete button acts reversibly for npm and permanently for containers.
1. A republished version leaves the original impossible to restore.
1. A delete frees no storage.
1. Admin-only purge becomes the only cleanup path.

Soft delete, restore, trash, and expiration therefore ship as one feature (see [Release Phasing](#release-phasing)).

### Deletion Audit Entries for Garbage Collection

Garbage collection writes a deletion audit entry for each reclaim, with garbage collection as its trigger.

**Why rejected**: Once a blob has no attachment left, garbage collection knows no repository, artifact or actor for it. The entry would repeat garbage collection's event for the object delete, and add only that it survives a raised log level and is kept for the audit retention periods.

## References

- [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md)
- [ADR-007: Database Schema](007_database_schema.md) - Blob attachments and cleanup
- [ADR-009: API Design](009_api_design.md#repository-deletion) - Destructive intent on repository delete
- [GitLab Audit Events Documentation](https://docs.gitlab.com/administration/compliance/audit_event_reports/)
- [Records Retention & Disposal](/handbook/security/policies_and_standards/records-retention-deletion/) - GitLab security policy for records retention and secure disposal
- [Data Retention Guidelines for Feature Development](/handbook/engineering/architecture/guidelines/data_lifecycle/data_retention/) - Architecture guidelines for data retention in new features

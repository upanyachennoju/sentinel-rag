---
title: "Artifact Registry ADR 003: System Requirements"
owning-stage: "~devops::package"
description: "Infrastructure requirements and performance constraints for the Artifact Registry"
toc_hide: true
---

## Context

The Artifact Registry serves large enterprise organizations and GitLab.com. This ADR records the infrastructure capabilities the service depends on, and the scale it is built for. [ADR-006](006_technology_stack.md) chooses a technology for each capability, and records which are optional or deferred.

## Decision

The Artifact Registry depends on the capabilities below, except where a row says optional or deferred. Each one serves the service as a whole: a capability that only one format or feature needs belongs in that spec, not here.

| Capability | What the service needs it for |
| --- | --- |
| Background job processing | Work that cannot finish inside a request, such as migrations, lifecycle policy execution, and bulk operations. Retries and monitoring are part of the capability. |
| Relational database | Durable metadata: artifacts, repositories and repository collections, access control rules, lifecycle policy state, and the references garbage collection walks. |
| Blob storage | Content-addressable artifact data, deduplicated at the scope [ADR-002](002_storage_deduplication_scope.md) sets, supporting the GitLab consolidated object storage. |
| Content delivery network | Optional, and deployment-specific ([ADR-006](006_technology_stack.md#4-content-delivery-network-cdn)). Edge caching of blob downloads, to cut origin load, download latency, and egress cost. |
| Analytics engine | Optional, and out of scope for the MVP: the service is fully functional without it ([ADR-006](006_technology_stack.md#5-analytics-engine-clickhouse)). Aggregation and query over long-term event records, away from the production database. |
| Cache | Frequently read data, rate-limit and quota counters, distributed locks, and ephemeral shared state. |
| Event bus | Deferred: the MVP uses direct API calls ([ADR-006](006_technology_stack.md#7-event-bus)). Publishing an event for every action on an artifact, triggering work from those events, and integrating with other GitLab components. |

## Performance, Scale, and Operational Constraints

### Expected Usage Characteristics

- Read-heavy, with sustained writes from uploads, tag updates, and lifecycle policy actions.
- Strongly skewed: a few hot repositories and artifacts, and a long tail that is read rarely.
- Spiky, driven by CI/CD workloads such as deploy waves and large pipelines.
- Large organizations hold thousands of repositories and millions of artifacts.

### Key Performance and Reliability Goals

- Operations stay responsive under enterprise workloads, and degrade predictably under load rather than failing broadly.
- Upload, download, garbage collection, and lifecycle policies are safe and correct under high concurrency.
- Metadata operations, such as listing, searching, and resolving versions, perform at millions of artifacts per organization.
- Background processing drains a peak backlog within an acceptable window.

### Capacity and Growth Considerations

The service starts empty and grows as customers adopt it and migrate from the Container Registry and Package Registry. The combined load across the three registries stays roughly stable while the Artifact Registry takes a growing share of it, so current GitLab.com registry metrics set the scale this service is built for:

- **Traffic**: thousands of API requests per second steady-state, scaling to low tens of thousands during CI burst peaks.
- **Background job throughput**: tens to hundreds of jobs per second, with peaks during cleanup operations.
- **Storage throughput**: hundreds of MB/s upload, several GB/s download.
- **Data volume**: tens of petabytes of artifact data, around one billion objects in blob storage, and millions of artifacts per large organization, which puts the PostgreSQL dataset in the TB range.
- **Access pattern**: artifact data is read rarely after the initial push and pull cycles, and most of it settles in cold or archive storage classes, over 80% of it in the existing registries. The platform handles the storage class transitions ([ADR-010](010_data_retention.md#storage-class-transitions)).

Detailed infrastructure sizing, deployment topologies, and environment-specific SLAs are out of scope for this ADR.

## References

- [ADR-002: Storage Deduplication Scope](002_storage_deduplication_scope.md) - Deduplication scoped to the namespace
- [ADR-008: Content-Addressable Storage](008_content_addressable_storage.md) - Storage approach enabling deduplication
- [ADR-006: Technology Stack](006_technology_stack.md) - Technology choices based on these requirements
- [ADR-010: Data Retention](010_data_retention.md) - Retention policies for artifacts, audit logs, and cached content

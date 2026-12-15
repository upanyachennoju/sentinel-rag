---
title: "Artifact Registry ADR 006: Technology Stack"
owning-stage: "~devops::package"
description: "Go, PostgreSQL, object storage and a Redis-protocol service for the Artifact Registry, with two job queues and optional CDN and analytics stores"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The Artifact Registry is a standalone service outside the Rails monolith. On GitLab.com it runs as [ADR-024](024_infrastructure_delivery.md) describes.
It has to meet the requirements in [ADR-003](003_system_requirements.md) on its own, so it needs its own language, data stores and supporting services.

Two facts shaped the choice:

1. **LabKit.** [LabKit](https://gitlab.com/gitlab-org/labkit) is the shared GitLab library for satellite services: correlation, logging, tracing and metrics. It exists for Go and Ruby.
1. **Team experience.** The Package stage team builds and runs the Container Registry in Go, and the Package Registry inside the Rails monolith.

## Decision

**The service is written in Go. It keeps its relational data in its own PostgreSQL database, its blobs in object storage, and its short-lived shared state in a Redis-protocol service. A job that must commit with a data change goes to a PostgreSQL-backed queue in the same transaction, and other jobs go to a Redis-backed queue by default. A CDN and an analytics store are optional.**

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Go.** The service is written in Go. | Yes: every binary the service ships is built from Go |
| 2 | **A database of its own.** Relational data lives in a PostgreSQL database that no part of the Rails monolith shares. | No: which database a deployment provisions is an infrastructure choice |
| 3 | **Migrations ship with the release and run at startup.** A pod applies pending migrations when it starts, with no external orchestration and no post-deployment phase. | Yes: a new release brings an older schema up to date on boot, and pods that start together apply each migration once |
| 4 | **Schema changes take the least blocking form and survive an upgrade.** A migration uses the non-blocking form of each statement wherever PostgreSQL has one, on partitioned tables too, and can be rolled back. The previous release keeps working against the migrated schema during a rolling deploy. | Partly: a statement that blocks writes where a non-blocking form exists is refused before merge, and every migration has a down step. Compatibility with the previous release needs review |
| 5 | **A job that must commit with a data change is enqueued in that transaction.** When losing a job would leave data inconsistent with no automatic recovery, it goes to a PostgreSQL-backed queue in the same transaction as the change. | Yes: a rolled-back transaction leaves no job, and a committed one always leaves its job |
| 6 | **Other jobs go to a Redis-backed queue by default.** | No: whether a lost job heals is a judgement each job's spec records |
| 7 | **Both queues report the same way.** Jobs on either queue go through one observability layer, with the same tracing and metrics. | Yes: a job on either queue emits the same trace and metric shape |
| 8 | **A Redis-protocol service holds short-lived shared state.** Caching, rate limiting, distributed locks and the Redis-backed queue use a Redis-protocol service, such as Redis or Valkey. | Yes: the service runs against Redis and Valkey alike |
| 9 | **Blobs live in object storage, never on a local disk.** | Yes: a storage configuration that names no object storage provider is refused at startup |
| 10 | **Each provider through its own SDK.** The service reaches each storage provider through that provider's vendor-maintained SDK, behind one internal interface, never through a third-party library that spans providers. | Yes: each provider is reached only through its vendor's SDK |
| 11 | **A bucket of its own, by default.** A deployment gives the service a dedicated bucket, which keeps its lifecycle policies, access controls, cost tracking and operations apart from other GitLab storage. The storage layout also works under a path prefix in a shared bucket. | No: the bucket is the operator's choice |
| 12 | **Optional dependencies stay optional.** The service is fully functional without a CDN and without an analytics store such as ClickHouse. | Yes: with no CDN and no analytics store configured, every route still works |
| 13 | **Direct calls, no event bus.** The service talks to other services, the Rails monolith first, through direct API calls, and runs without a message broker. | Yes: the service starts and serves every route with no message broker reachable |

## Components and Dependencies

### 1. Background Job Processing

Some jobs leave data inconsistent when they are lost, and others are repaired by a later sweep or recount.
One queue cannot serve both well:

- **The PostgreSQL-backed queue** enqueues inside the transaction that changes the data, so it closes the crash window between a write and a separate enqueue, where orphaned data has no automatic recovery. The cost is churn: each job inserts, updates and deletes its row in the application database. Routing only low-volume, critical jobs there bounds it.
- **The Redis-backed queue** puts no load on PostgreSQL and needs no new infrastructure. Its queues, retries and dead-letter queue work like Sidekiq, which GitLab engineers know.

For example, garbage collection and lifecycle policy execution go to the PostgreSQL-backed queue, and event processing and analytics aggregation to the Redis-backed one.

### 2. Relational Database: PostgreSQL

PostgreSQL matches the GitLab database standards and is proven at GitLab.com scale. GitLab already has the expertise, runbooks, and backup and recovery procedures for it.
It gives strong consistency for critical metadata.
A database of its own isolates the service from the monolith, without the monolith's multiple-database decomposition.

#### 2.1 Database Schema Migrations

Satellite services lack the monolith's migration tooling, so the service's own migration layer has to provide zero-downtime migrations, safe schema changes (including partitioned tables), rollback, and migration state tracking.

### 3. Blob Storage: Object Storage

Object storage follows the GitLab [consolidated object storage](https://docs.gitlab.com/administration/object_storage/) strategy, works with every major provider, is cost-effective for large blobs, and is proven at scale for the GitLab registries and CI artifacts.
Self-managed customers choose a supported provider.

### 4. Content Delivery Network (CDN)

Whether a CDN fronts the storage, and which one, depends on the deployment.
[ADR-013](013_storage_backend_interaction.md) sets the rules every pairing of a CDN and blob storage meets.

### 5. Analytics Engine: ClickHouse

An analytics store such as ClickHouse is optional: the service is fully functional without one.

### 6. Cache: Redis Protocol Compatible Service

One Redis-protocol service serves caching, rate limiting, distributed locking, other short-lived shared state, and the Redis-backed job queue, so the queue split adds no infrastructure.

### 7. Event Bus

An event bus is deferred (see [Alternatives](#an-event-bus-now)).

## Consequences

### Positive

1. **Well established at GitLab.** Gitaly, Runner, Workhorse and the Container Registry are written in Go, with proven libraries and patterns.
1. **Organizational investment.** LabKit covers observability out of the box, and tooling built here can be retrofitted to other Go satellite services.
1. **Performance.** Go handles high-throughput, concurrent I/O, such as many simultaneous transfers and long-lived streams, with a small memory footprint.
1. **Type safety for agentic development.** Static types give agents clearer contracts.
1. **Deployment.** Static binaries simplify distribution on every installation type.
1. **Contributors and SDKs.** More GitLab engineers know Go than Rust, and every major cloud provider maintains an official Go SDK.

### Negative

1. **Tooling gap.** Database migrations, database load balancing, background jobs and feature flags have to be built or adopted. The monolith's tooling cannot be extracted directly.
1. **Fewer contributors than Ruby.** GitLab has fewer Go contributors than Ruby on Rails contributors, which can slow cross-team contributions.
1. **Virtual registries rewrite.** The virtual registries in the Rails monolith have to be rewritten.

## Alternatives

### Do nothing: stay in the Rails monolith

Keep building inside the monolith, next to the Package Registry and the current virtual registries.
Rejected: the [Artifact Registry design document](/handbook/engineering/architecture/design-documents/artifact_registry/#architecture-overview) makes the registry a separate service, and this ADR chooses that service's stack.

### Ruby on Rails, as a standalone application

A Rails API-only application, familiar to most GitLab engineers.
It could reuse the monolith's gems and patterns: zero-downtime and background migrations, the database load balancer, Sidekiq, GraphQL tooling, declarative policy, and the virtual registries code.

Rejected:

- Standalone Rails services are not an established pattern at GitLab, so building their tooling would likely return less than investing in Go.
- Higher memory per process, slower boot, and less efficient high-concurrency streaming I/O.
- Extracting the monolith's tooling is non-trivial. Background data migrations are tied to the upgrade lifecycle in ways Helm cannot express, and Delivery discourages the monolith's migration patterns in new services.
- Bundler and native extensions complicate packaging, and the service risks coupling to monolith patterns.
- Long-lived uploads need a proxy sidecar, as Workhorse is for the monolith, because some clients, such as npm, cannot upload to signed URLs, and self-managed setups may restrict object storage access. The sidecar adds a runtime component, a hard dependency, a second supply chain, and a network hop on every proxied request.
- Ruby has a weaker object storage SDK ecosystem than Go.
- A dynamically typed language gives agentic development weaker quality gates.

### Rust

Rust has no garbage collector pauses and enforces memory safety in the compiler, a strong quality gate for generated code.

Rejected:

- It has the smallest contributor pool of the three at GitLab.
- LabKit and the platform integrations do not support Rust.
- The registry has no need for Rust's extra guarantees, which pay off in cases such as data engineering or compilers.
- Its async runtime comes from external libraries, where Go's concurrency is part of the language.
- Go tooling serves more GitLab services.

### One job queue for every job

- **PostgreSQL-backed only.** Every job's row churn lands on the application database, and high-volume work such as event processing multiplies it.
- **Redis-backed only.** An enqueue cannot join the database transaction, so a crash between a write and its enqueue leaves orphaned data with no automatic recovery.

### A storage library that spans providers

One client for every provider would mean less code per provider.
Rejected: it hides provider primitives, such as atomic object moves, resumable uploads and parallel multipart uploads, behind its lowest common denominator, and no vendor maintains it for the long term.

### An event bus now

An event bus such as [NATS JetStream](/handbook/engineering/architecture/abstractions/candidate/nats/) gives persistent streaming, replay and consumer groups, which suit event sourcing.
Deferred: NATS is not standard infrastructure on every installation type.
Revisit it when event persistence and replay, event sourcing for audit, or complex event routing become requirements, or when every installation type ships it.

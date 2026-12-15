---
title: "Gitway"
description: "Architecture proposal for a git gateway service as the entrypoint for all repository data"
status: proposed
creation-date: "2026-09-01"
authors: [ "@jcaigitlab" ]
approvers: [ ]
owning-stage: "~group::gitaly"
participating-stages: [ "~group::gitaly" ]
toc_hide: false
---

{{< engineering/design-document-header >}}

This is a proposal. It is being iterated on and is not yet a committed design.

## Summary

Gitaly and the GitLab Rails monolith are deeply coupled to one another.
Repository data lives in Gitaly, but are accessed through Rails and tied to a
GitLab Project Rails model.

This hampers the development of API-first Git infrastructure and agent-scale
storage.

This blueprint proposes **gitway**, a git gateway that sits between every client
and Gitaly. This turns Git data at GitLab into "repositories as a service". Any
client whether it be internal, like the Rails monolith, or external, such as API
clients or agents will access Git repositories as a service through the Gitway
API surface.

Clients name a repository by UUID and ask for git operations. How the repository
is stored, placed and replicated is an implementation detail behind the service
boundary.

```mermaid
architecture-beta
    service terminal(internet)[Developer terminal]
    service rails(server)[GitLab Rails]
    service agent(internet)[Coding agent]

    group repos(cloud)[Git Repositories as a Service]

    service gitway(server)[gitway] in repos

    group nodes(cloud)[Gitaly Node] in repos
    service gitaly(server)[Gitaly service] in nodes
    service disk(disk)[Repository storage] in nodes

    terminal:B --> T:gitway
    rails:R --> L:gitway
    agent:T --> B:gitway

    gitway:R --> L:gitaly
    gitaly:R -- L:disk
```

## Motivation: Clean API Boundaries

Today, there are no clean repository API boundaries. The concept of a repository
spans across Rails and Gitaly, leading to brittle split-brain situations. Rails
is effectively the repository directory. Further, it actually *determines* the
disk path that Gitaly uses to store repositories. This makes evolving the Git
backend cumbersome, since changing the storage layout requires both Rails code
changes and possibly a migration.

This leads to coupling that makes it hard to iterate on Git storage. The
contract between Rails and Gitaly leaks internal details, such as the disk path.
This forces us to make awkward design choices, like treating the disk path as an
opaque token and re-writing it for internal purposes.

It also leads to brittleness in cases like object pools, where the lifecycle is
handled by Rails when storage optimization should be handled only by Raas
(Repositories as a service) with Rails none the wiser.

Clean API boundaries allow both sides to iterate and develop features without
having to worry about internal implementation details of either sides of the API
boundary.

## Goals

- A standalone git gateway that exposes repository operations to any client, not
  only to Rails.
- A repository addressable as a first-class resource, independent of `Project`.
- Start with a gRPC pass through so Rails can keep talking to Gitway over gRPC
  to minimize migration work
- Keep existing Rails features working with minimal churn during the migration.

## Proposal

Gitway is a Go service that serves as the API boundary of "Repository as a
service." Rails will continue talking to Gitway over gRPC so as to minimize
migration work. Other clients will talk to Gitway over HTTP, through Workhorse,
with a token Rails issues (see [Authentication](#authentication)). It will serve
as the primary repository directory in GitLab.

```mermaid
flowchart LR
    Rails[GitLab Rails]
    Clients[API clients and agents]
    Workhorse[Workhorse]

    subgraph Raas[Repositories as a service &lpar;Raas&rpar;]
        direction LR
        subgraph Gitway[gitway]
            direction TB
            GRPC[gRPC server<br/>passthrough]
            REST[HTTP server<br/>REST API]
            DB[(PostgreSQL<br/>repositories)]
            GRPC -->|resolve UUID| DB
            REST -->|resolve UUID| DB
        end

        Gitaly[Gitaly]

        GRPC -->|gRPC| Gitaly
        REST -->|gRPC| Gitaly
    end

    Clients -->|mint session token| Rails
    Rails -->|gRPC| GRPC
    Clients -->|HTTP + session token| Workhorse
    Workhorse -->|HTTP| REST
```

## Design and implementation details

### Data model

The primary data model Gitway is concerned with is the repository.

|id|storage_name|name|description|owner_id|metadata|state|
|--|------------|-------------|----|-----------|--------|--------|
|9b2f4c1e-3d5a-4f88-b7c6-1a2e5d90f331|default|gitaly|A gRPC golang service for Git data|21|{"relative_path":"@hashed/ce/ea/ceead675…7b71.git"}|ready|
|1f6a8e77-0c34-4b91-8d52-6e9b4a17c5de|default|packhorse|A high throughput Git cache|21|{"relative_path":"@hashed/73/47/73475cb4…8049.git"}|deleted|
|c47e0d2a-8b19-4e6f-9a03-5f7d1c88b204|default|gitlab|GitLab is the open-source DevSecOps platform that provides a complete software development lifecycle toolchain|21|{"relative_path":"@hashed/5a/3c/5a3ca21d…721d.git"}|deleted|

### Authentication

The rails monolith will continue to decides access. In the future, this will get
offloaded to GATE. Authentication in Gitway will be via a JWT token. Gitway will
simply check the scopes in the JWT token which will include whether or not a
user has access to a repository. These JWT tokens will be minted per repository.

On the gRPC passthrough, however, Gitway authenticates nothing. Rails, Workhorse,
and gitlab-shell authenticate callers as they do today and send Gitaly's auth
token and call metadata, which Gitway forwards to Gitaly unchanged.

On the REST API, Gitway verifies tokens that Rails issues, following the same
model as the container registry
([ADR-005](https://gitlab.com/gitlab-org/gitway/-/blob/main/docs/adr/005_serve_repository_reads_over_rest_with_rails_issued_tokens.md)).
Rails mints them through `POST /api/v4/token_exchange`, the endpoint it already
has for modular services such as the Artifact Registry, with Gitway as one more
audience:

1. The client calls `POST /api/v4/token_exchange` with its usual GitLab
   credential, such as a personal access token or an OAuth token, and asks for
   `audience=gitlab-repositories`, a project, and scopes like `read_repository`.
1. Rails authenticates the caller and checks each scope against its own policy
   for that project. It returns a short-lived token, 5 minutes by default,
   signed with the instance's existing key. The token names the project and
   its repository location (storage and relative path), so Gitway needs no
   directory lookup to serve it.
1. The client sends the token as `Authorization: Bearer` on reads such as
   `GET /v1/projects/42/repository/files/raw`. Workhorse proxies these to Gitway
   without asking Rails first.
1. Gitway verifies the signature against the instance's published keys
   (`GET /oauth/discovery/keys`), checks the token is for the project in the
   URL with the route's scope, and calls Gitaly with its own Gitaly token.
1. When the token expires, or Gitaly reports the repository has moved, Gitway
   answers `401` with a `WWW-Authenticate` challenge, and the client mints a new
   token.

```mermaid
sequenceDiagram
    participant A as Agent
    participant W as Workhorse
    participant R as Rails
    participant G as Gitway
    participant Y as Gitaly
    A->>W: POST /api/v4/token_exchange audience=gitlab-repositories project=42
    W->>R: proxied as any API v4 request
    R->>R: authenticate, check policy for project 42
    R-->>A: token (5 min default)
    loop until expiry
        A->>W: GET /v1/projects/42/repository/files/raw (Bearer)
        W->>G: proxied, no Rails preauth
        G->>G: verify signature, check token is for project 42 with read_repository
        G->>Y: Gitaly RPCs (Gitway's Gitaly token)
        Y-->>G: blob
        G-->>A: file contents
    end
    G-->>A: 401 WWW-Authenticate
    A->>W: mint again
```

### Transparent gRPC passthrough

Gitway will contain a gRPC server that serves as a transparent gRPC passthrough
for Rails to talk to Gitaly. This minimizes migration to Gitway, since we can
point Rails at Gitway and it will just look like another Gitaly server. Gitway
simply forwards headers and the gRPC protobuf request directly to Gitaly, and
proxies the response back.

### HTTP REST API

Gitway will also contain an HTTP server that opens up an API surface for
repository operations.

The first routes address repositories by project, for example
`GET /v1/projects/{id}/repository/files/raw`, because session tokens carry the
repository location Rails resolved. The `/v1/repositories/{id}` routes below
follow once Gitway is the repository directory (see
[Phase 2](#phase-2-gitway-becomes-the-repository-directory)).

#### Repository CRUD operations

```plaintext
POST   /v1/repositories
GET    /v1/repositories/{id}
DELETE /v1/repositories/{id}
```

Listing the collection with `GET /v1/repositories` is deferred past the first
iteration. Each endpoint above acts on a single repository named by `uuid`, so
authorizing the call is a question about that one repository. A collection read
has no such handle: it needs a decision about who may enumerate repositories and
how the result is scoped. Settling that should not block the first iteration.

#### Repository Primitives

```plaintext
GET    /v1/repositories/{id}/refs
PATCH  /v1/repositories/{id}/refs/{name}
GET    /v1/repositories/{id}/blobs/{oid}
GET    /v1/repositories/{id}/trees/{ref}
...
GET    /v1/repositories/{id}/info/refs?service=git-upload-pack
POST   /v1/repositories/{id}/git-upload-pack
POST   /v1/repositories/{id}/git-receive-pack
```

A repository is now a first-class resource — usable for agent workspaces, an
artifact store, per-document repositories, or an internal service's git backing,
with no `Project` row.

From the perspective of the Rails monolith (and any other services or clients),
a repository is uniquely identified by its uuid.

## Development Phases

Here are the envisioned development phases.

### Phase 1: Deploy Gitway as a pure gRPC proxy

The simplest goal is to have Gitway deployed on .com as a pure passthrough proxy
to Gitaly. It will integrate with both Workhorse, Rails, Zoekt, and other
clients but will not do any work.

On existing instances, such as GitLab Saas, the storages will all point to a
gitway load balancer that reverse proxies to a fleet of gitway nodes.

Before:

```ruby

gitlab_rails['repositories_storages'] = {
    'default'  => { 'gitaly_address' => 'tcp://gitaly1.internal:8075' },
    'storage1' => { 'gitaly_address' => 'tcp://gitaly1.internal:8075' },
    'storage2' => { 'gitaly_address' => 'tcp://gitaly2.internal:8075' },
  }

```

After:

```ruby

gitlab_rails['repositories_storages'] = {
    'default'  => { 'gitaly_address' => 'tcp://gitway.internal:8075' },
    'storage1' => { 'gitaly_address' => 'tcp://gitway.internal:8075' },
    'storage2' => { 'gitaly_address' => 'tcp://gitway.internal:8075' },
  }

```

### Phase 2: Gitway becomes the repository directory

Gitway will gain a datasource as it will become the repository directory. The
data that will need to be stored has this [schema](#data-model).

This will require a data migration, but the aim is to lazily migrate as much as
possible.

Let's consider the two sides of the migration. The Rails side and the Gitway
side.

#### Rails side

The Rails database currently contains repository information. Here is the
`project_repositories` table in Rails:

| column | type |
|--------|------|
|id|bigint|
|shard_id|bigint|
|disk_path|character varying|
|project_id|bigint|
|object_format|smallint|

There are other such tables, such as `project_repositories`,
`pool_repositories`, `snippet_repositories`, `group_wiki_repositories`,
`project_wiki_repositories`, and `design_management_repositories`. Each of these
tables contain simliar information about repositories and where they reside on
the Gitaly nodes.

The aim would be to strip the Rails database from any intelligence about
repositories. We could do this by simply adding a `uuid` column to the tables
that contain repository metadata.

| column | type |
|--------|------|
|id|bigint|
|shard_id|bigint|
|disk_path|character varying|
|project_id|bigint|
|object_format|smallint|
|uuid|uuid|

The `uuid` column will get populated through a lazy migration, as well as an
eager migration.

#### Gitway side

On the Gitway side, for active repositories, we can achieve a *lazy*
migration by upserting a row into the `repositories` table in Gitway whenever we
get a read or write gRPC call for a repository from Rails. If this is a "first
registration" call and Gitway ends up inserting a new repository row into its
datastore, Gitway would also insert the `uuid` into the response header
as metadata, and Rails could backfill the `uuid` column(s) on its side.

For inactive repositories, we could simply issue an innocuous read RPC on the
behalf of the project, which would trigger the process described above.

#### Workhorse

Workhorse forwards http requests on to Rails as well as Gitaly. Since we
envision Raas (Repository as a service) to function separately from Rails, an
HTTP request should not need to route through rails en-route to Gitway.

Instead, Workhorse can route HTTP requests based on a URL matching pattern
directly to Gitway, without a Rails preauth. The client authenticated with Rails
when it minted its session token, and Gitway verifies that token (see
[Authentication](#authentication)).

This would be a similar pattern to how it routes git-upload-pack requests for
clones directly to Gitaly.

#### Migration Paths

The below flowchart describes different migration paths.

```mermaid
flowchart TD
    A[Repository] --> B{"1. Existing or New?"}

    B -->|New| N["2. Repository lifecycle RPCs create and<br/>modify entries in Gitway's DB"]
    N --> Z["6. Gitway owns repository identity"]

    B -->|Existing| C{"3. Active or inactive?"}

    C -->|Active| D["4a. Backfill a Gitway DB record<br/>if one doesn't already exist"]
    C -->|Inactive| E["4b. Separate process calls Gitway<br/>to create the repository"]

    D --> F["5. Backfill Rails DB with the uuid of<br/>the Gitway repository directory"]
    E --> F
    F --> Z
```

[4a] To backfill a Gitway DB record for an active repository, we simply check
the database on any call that Rails makes, and create the db record if it does
not already exist. We also need to backfill the Rails DB tables eg:
`project_repositories`. There are different ways to accomplish this. We could:

1. Gitway send a `uuid` field back in a gRPC trailer. Rails will check if this
   `uuid` field exists, and if so it will upsert the `uuid` into
`project_repositories` (and other) tables through a sidekiq job.
2. Gitway has a background process that calls a new internal endpoint in Rails
   with this `uuid` and the repository, kicking off a sidekq job to upsert the
`uuid` into the appropriate table.

[4b] For inactive repositories, we would need a separate process to kick off
[4a]. The easiest thing would probably be to send a read rpc for every
project/repository. This way, we don't need to develop a new code path for the
inactive repos.

## Metering and Billing

All Git traffic passes through Gitway, so it can meter repository usage
without any change to Gitaly. Gitway does not build its own billing system.
It emits usage events into GitLab's existing
[usage billing pipeline](https://gitlab.com/gitlab-org/monetization/docs/-/blob/main/src/content/docs/concepts/usage-billing.md),
the same one the AI Gateway uses for GitLab Credits.

```mermaid
flowchart LR
    Clients["Rails, Workhorse,<br/>gitlab-shell"]

    subgraph GW[gitway]
        direction TB
        Proxy["gRPC passthrough and<br/>sidechannel splice"]
        Meter["Meter<br/>aggregate per root namespace,<br/>project, and RPC"]
        Proxy -->|"usage, OK RPCs only"| Meter
    end

    Gitaly[Gitaly]
    Collector["Billing collector<br/>Snowplow"]

    subgraph Billing[Usage billing pipeline]
        direction TB
        Raw[("ClickHouse<br/>raw_billing_usage_events")]
        Enriched[("ClickHouse<br/>usage_billing_enriched")]
        Wallet[("PostgreSQL<br/>wallet transactions")]
        Zuora[Zuora overage]
        Raw -->|enrichment| Enriched
        Enriched -->|consumption| Wallet
        Wallet -->|overage submission| Zuora
    end

    Clients -->|"gRPC + x-gitlab-* metadata"| Proxy
    Proxy -->|gRPC| Gitaly
    Meter -->|"HTTP POST, billable_usage event"| Collector
    Collector --> Raw
```

### Metering

Gitway counts usage where the bytes pass through it. For unary and streaming
RPCs, that is the gRPC passthrough, which counts the response messages it
forwards to the caller. Most fetch bytes do not travel over gRPC at all. They go
over the sidechannel, so Gitway also counts in `splice`, where
`pumpToDownstream` copies Gitaly's bytes back to the caller.

Gitway only knows whether an RPC succeeded once Gitaly returns its status, which
comes after the sidechannel is done. It therefore keeps each RPC's count aside
and adds it to the current window only when Gitaly completes the RPC with `OK`.
Usage from failed or cancelled RPCs is discarded.

Gitway does not send one event per RPC. It sums usage in memory over a fixed
window, five minutes for example, set as a constant rather than a configuration
option. Usage is summed per root namespace, project, and RPC, which keeps the
namespace, project, and RPC in each event's `metadata` accurate while still
sending far fewer events than RPCs. When a window closes, Gitway emits one event
per key. On shutdown it closes the open window and emits it before the emitter
flushes. Usage in an open window is lost if Gitway crashes, which under-bills
rather than double-bills.

What Gitway bills for is still to be agreed with Monetization. Bytes served to
the caller, the number of RPCs, or both are candidates. The counting above
supports any of them.

### Emitting events

Gitway does not call a billing API directly. It sends Snowplow events over HTTP
to the billing collector (`https://billing.prdsub.gitlab.net` in production,
`https://billing.stgsub.gitlab.net` in staging). Each event carries the
[`billable_usage`](https://gitlab.com/gitlab-org/iglu/-/tree/master/public/schemas/com.gitlab/billable_usage/jsonschema)
context. The Data Insights Platform (DIP) lands those events in ClickHouse, in
`raw_billing_usage_events`. From there the billing pipeline takes over, and
Gitway plays no further part:

1. Enrichment applies pricing multipliers.
2. Consumption deducts credits from the customer's wallet.
3. Any overage is submitted to Zuora at the end of the billing period.

Delivery is fire and forget. No response tells Gitway whether an event was
charged. Gitway's job is to send each event once, attributed to the right
customer. It relies on the pipeline de-duplicating on `event_id`.

That makes the `event_id` the guard against double billing, so it has to stay
the same across retries of an event. The latest `billable_usage` schema
(`1-1-1`) requires `event_id` to be a UUIDv4, so Gitway cannot derive it from
the event's content as a UUIDv5. Instead it generates a random UUIDv4 once, when
it closes an aggregation window and builds the event, and the event keeps that
id through every retry. A resend therefore carries the same id, and the pipeline
drops the duplicate.

The collector URL, app id, realm, deployment type, and instance id are fixed
for a deployment, so they come from Gitway's configuration rather than from the
request.

An event looks like this:

```json
{
  "event_id": "<uuidv4>",
  "event_type": "gitway_fetch_transfer",
  "unit_of_measure": "MiB",
  "quantity": 1843.27,
  "realm": "SaaS",
  "deployment_type": ".com",
  "root_namespace_id": 9970,
  "timestamp": "2026-10-02T10:05:00Z",
  "metadata": {
    "namespace_id": 9970,
    "project_id": 278964,
    "grpc_method": "/gitaly.SmartHTTPService/PostUploadPackWithSidechannel"
  }
}
```

The event type and unit of measure are placeholders until the billable unit is
agreed with Monetization. `metadata` carries context that explains the charge
but is not used to price it, in the same way the AI Gateway records the model
name and token counts there. For Gitway that is the namespace, the project, and
the RPC that produced the usage.

### Authorizing billing events

Each billing event charges a customer, so only trusted, correctly attributed
events may reach the pipeline. That takes two guarantees.

The first is that the event comes from Gitway. The collector accepts billing
events only on its authenticated path, and
[JWT-based authentication](https://gitlab.com/groups/gitlab-org/-/work_items/21284)
is the only supported way to send them. Gitway mints a short-lived OIDC token
from its cloud identity, which on GCP is its service account through
`IAMCredentials.GenerateIdToken`. It sends the token as
`Authorization: Bearer <jwt>`, with the collector as the audience. The DIP auth
proxy validates the signature and claims before it accepts the event. The Go
labkit emitter handles minting, caching, and attaching the token
([labkit!319](https://gitlab.com/gitlab-org/labkit/-/merge_requests/319)).

This depends on Gitway running on cloud infrastructure that GitLab operates.
GitLab.com runs on GCP and uses a service account as above. Dedicated runs on
AWS, where the same SDK work mints the token from the instance's IAM role through
`STS.GetWebIdentityToken`. A Self-Managed Gitway runs on the customer's
infrastructure and has no identity the collector trusts, so it cannot send
billing events directly. How Self-Managed usage reaches the billing pipeline, or
whether Gitway meters Self-Managed at all, is an open question to settle with
Monetization before metering is built for Self-Managed.

The second is that the event is attributed to the right customer. Before
emitting, Gitway checks that every attribute the pipeline needs to attribute the
event is present: `realm`, `deployment_type`, and `root_namespace_id` for SaaS
or `unique_instance_id` for Dedicated, and for Self-Managed if it is metered at
all (see the open question above). An event that is missing
any of them cannot be billed, so Gitway drops it and counts it in a metric
rather than sending it. If Gitway emits through the events-sidecar (see
[Transport](#transport)), the sidecar's
[API validation](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/events-sidecar/-/blob/main/api/openapi.yaml)
enforces the same rule.

The namespace and project come from request metadata (see
[Attribution](#attribution)), and Gitway trusts that metadata only as far as it
trusts the caller. Gitaly accepts only callers that hold its shared auth token,
which are Rails, Workhorse, and gitlab-shell, and Gitway meters only RPCs that
Gitaly completes with `OK`. A caller without that token can send any metadata it
likes but cannot get a request to succeed, so it cannot create a billing event.
A trusted component that forwards wrong metadata would misattribute usage.
Rails is the only source of these values, and Workhorse and gitlab-shell pass
them through unchanged.

### Attribution

Gitway never authenticates and does not parse Gitaly protobufs (see
[Authentication](#authentication)), so on its own it cannot tell who to bill.
Rails supplies that on each RPC as gRPC metadata. It uses the same keys it
already sends to the AI Gateway and the Duo Workflow Service:

- `x-gitlab-root-namespace-id`
- `x-gitlab-namespace-id`
- `x-gitlab-project-id`

For SaaS, `billable_usage` requires the root namespace. Dedicated is attributed
by `unique_instance_id`, which comes from Gitway's configuration. Self-Managed
would be attributed the same way, but whether it is metered is still open (see
[Authorizing billing events](#authorizing-billing-events)). Workhorse and gitlab-shell do not build their Gitaly calls
themselves. They receive them from Rails through `/internal/allowed` and the
Workhorse API responses. Rails therefore has to include these values in those
responses, and both clients have to forward them to Gitway. See
[Authorizing billing events](#authorizing-billing-events) for how far Gitway
trusts them.

### Transport

There are two ways for Gitway to reach the collector. Choosing between them is
tracked in [gitway#11](https://gitlab.com/gitlab-org/gitway/-/work_items/11).

- **Directly.** Gitway uses `labkit/v2/events/snowplow`, which it already
  depends on through labkit, and posts to the billing collector itself. The
  [labkit emitter](https://gitlab.com/gitlab-org/labkit/-/blob/master/v2/events/snowplow/emitter.go)
  already handles buffering, retry, and flushing on shutdown, so Gitway does not
  need to build them.
- **Through the Theseus events-sidecar.** The
  [events-sidecar](https://gitlab.com/gitlab-org/analytics-section/analytics-instrumentation/events-sidecar)
  is ready and sends billing and analytics events together from a single
  [`event_construct`](https://gitlab.com/gitlab-org/iglu/-/blob/master/public/schemas/com.gitlab/event_construct/jsonschema/1-0-0)
  payload. Gitway posts that payload to the sidecar at `127.0.0.1:8130`, and the
  sidecar validates it and owns the contract, retry, and the billing event.
  Adopting it is blocked on the
  [decision between sidecars and services](https://gitlab.com/groups/gitlab-org/theseus/-/work_items/2#note_3932032848).
  The pod's termination grace period also has to cover both Gitway's drain and
  the sidecar's.

Both options produce the same event in the same ClickHouse table. Attribution,
counting, and aggregation are the same either way.

## Other Design Considerations

### Geo replication

A repository with no `Project` is invisible to Geo today. Every link in Geo's
replication chain is keyed to a Rails container model:

- **Change events** are raised at the end of `Repositories::PostReceiveWorker`,
  which resolves a container from `gl_repository` and dispatches through
  `Repository#log_geo_updated_event` to the matching replicator. A container
  class it does not recognize raises.
- **Registry rows** in each secondary's tracking database are keyed by
  `model_record_id`, one table per replicable type.
- **Sync** is a `git fetch` over HTTPS from a URL built out of the project's
  `full_path`, authorized by a Geo JWT scoped to that same path, terminating at
  the primary site's git HTTP front door.

#### A new replicable type

Gitway-owned repositories use Geo's self-service framework.

| Piece | Shape |
|-------|-------|
| Rails model | A new thin `gitway_repositories` table: UUID, verification columns, timestamps. No project, no route, no namespace. It exists only so Geo has a record to key a registry row and an event off. |
| Replicator | `Geo::GitwayRepositoryReplicator`, overriding `remote_url` to address Gitway and `jwt_authentication_header` to scope by UUID rather than by path. |
| Change signal | Gitaly's existing post-receive callback, unchanged. See below. |
| Existence signal | Rails issues the `POST /v1/repositories` and `DELETE /v1/repositories/{id}` calls itself, so it upserts or tombstones the replicable row on that path. Once a collection endpoint exists, a reconciler that enumerates it is the intended backstop for drift. |
| Transport | Unchanged. The secondary fetches over HTTPS from the primary, using the `info/refs` and `git-upload-pack` primitives Gitway already exposes. |

Everything else Geo already provides comes along unchanged: registry state,
retry and backoff, the log cursor, the consistency worker, and the sync worker.

```mermaid
sequenceDiagram
    participant Gitaly as Gitaly (primary site)
    participant Rails as Rails (primary)
    participant Sec as Geo secondary
    participant GW as Gitway (primary site)

    Gitaly->>Rails: /internal/post_receive
    Rails->>Rails: PostReceiveWorker resolves the Gitway repository type
    Rails->>Rails: replicator publishes EVENT_UPDATED
    Rails-->>Sec: event replicated
    Sec->>GW: git fetch over HTTPS (Geo JWT)
    GW-->>Sec: upload-pack
```

Gitaly keeps calling `/internal/post_receive` exactly as it does today, and the Geo
event keeps being raised from the worker that call enqueues.

For copying over new repositories that get created, Gitway will expose an API
endpoint to create a repository with a specified `uuid`, so during moves from
one cell to another, this API can be calledl for Gitway to create the
repository, and to fetch the git data from the originating cell.

### Organization migration (Org Mover)

[Org Mover](../organization-data-migration/decisions/003_org_mover_architecture.md)
moves an organization from one Cell to another. Today it copies the Rails
repository tables row by row, preserving primary keys, and remaps `shard_id` to
a storage that exists on the target cell.

Once Gitway is the repository directory, the row that matters lives in Gitway's
database, so Org Mover has to copy Gitway state too. Gitway is deployed as part
of a cell rather than as a service sitting outside or across cells, so each cell
has its own Gitway and its own Gitway database, and a move copies rows from the
source cell's Gitway to the target cell's Gitway.

To accomplish this, Org Mover can take a similar approach to repository data in
the Rails database, but instead copy over Gitway database rows. If it needs to
remap storages at that point, it can also do so.

The `uuid` of each repository row in the Gitway DB will need to be preserved,
between cells because that is the unique identifier for every repository in the
system, and will be referenced in other datastores like the Rails database.

### Shard Migration for Projects

In the short term, shard migration will work through Rails for Projects. We will
not support shard migration for Gitway Repositories though because long term
with [the new Git backend](/handbook/engineering/architecture/design-documents/scaling-git/), shard migrations will become unnecessary.

The goal of [the new Git backend](/handbook/engineering/architecture/design-documents/scaling-git/) is to make Gitaly stateless, where repositories
could get materialized onto one or more Gitaly nodes without strict assignment
since the source of truth will be object storage. This will make shard migration
unnecessary.

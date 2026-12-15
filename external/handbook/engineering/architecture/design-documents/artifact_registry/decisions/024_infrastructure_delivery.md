---
title: "Artifact Registry ADR 024: Infrastructure for GitLab.com Delivery"
status: proposed
owning-stage: "~devops::package"
description: "Deliver Artifact Registry and Auth as the thinnest viable platform for Theseus"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Context

The target deployment model is a cell-based multi-tenant architecture: each Cell a self-contained regional data plane behind a shared edge, with slug-based routing through the HTTP Router and Topology Service that serve GitLab Cells ([ADR-022](022_namespace_decoupling.md)), and a Cell lifecycle run by Instrumentor, the automation that already operates Cells and Dedicated.

That target cannot be in place for the first delivery, because three of its parts are still in flight:

1. The registry is not integrated with the HTTP Router and Topology Service, so it owns slug uniqueness in its own database ([ADR-022](022_namespace_decoupling.md)).
1. The Theseus Platform Binding for Cells and Dedicated, which would provision the registry inside a Cell, is not ready: Runway for GKE v2 targets the Enterprise, non-Cellular instance of Runway first.
1. Per-Cell migration and rebalancing tooling does not exist.

So the first delivery needs a deployment model the cellular target can absorb later, rather than one that has to be unwound.

## Decision

**The Artifact Registry and the Auth components it depends on ship as the thinnest viable platform for [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/), the GitLab internal developer platform: a single global, multi-tenant deployment on Runway for GKE v2, with every backing store either provisioned by Runway or owned as a product-engineering module, and a later move into Cells through Instrumentor, the automation that already runs them.**

The registry is the first stateful GitLab Module heading to production, so it exercises the parts of the platform — provisioning, service bindings, observability, build and delivery — that the Modular Components after it reuse.
The platform teams deliver the thinnest platform each phase needs rather than the full cellular target, so the product and the platform are built in parallel.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **Backing stores are requested, never hand-provisioned.** Automation provisions each one: Runway, acting as the Platform Binding, satisfies what a service declares in its Fairway manifest through generated service bindings, or a COM module delivers it. | Yes: every backing store a service reaches is declared in its manifest and satisfied by Runway, or delivered by a COM module |
| 2 | **Every backing store has a named owner.** It is provisioned by Runway, or delivered as a [COM (Component Ownership Model) module](/handbook/engineering/infrastructure-platforms/production/component-ownership-model/) owned by a product engineering team and integrated into configuration management. A store with neither owner is not a deployment option. | No: ownership is agreed between the product and platform teams |
| 3 | **A service binding carries no provider-specific interface.** The same manifest runs against a managed database, another provider's managed database, or an operator's own. Driver selection sits behind the binding rather than in the manifest, except for object storage, where the registry picks the driver itself under constraint 4. | Yes: no service manifest names a provider or a driver |
| 4 | **Object storage is reached through the provider's own API.** The registry needs resumable, chunked uploads, which no provider-agnostic abstraction offers, so it builds its own client and handles provider differences in its own configuration. A service binding may supply the bucket's location and credentials, but never the client. | Yes: the registry reaches object storage only through the provider's own API, with a client it builds itself, whether the bucket comes from a service binding or from its own configuration |
| 5 | **One build serves every deployment model.** Placement, provider and backing stores differ by configuration alone, so the same artifact runs on GitLab.com, Dedicated and Self-Managed. | Yes: each supported deployment runs the same build, selected by configuration |
| 6 | **Images are non-FIPS while FIPS images are out of scope.** While they are, no command refuses to run on a non-FIPS build. | Yes: no command gates on a FIPS build |
| 7 | **The edge refuses a plaintext request rather than redirecting it.** | Yes: a plaintext request to a public endpoint is refused |
| 8 | **Serving TLS on an in-cluster hop is an optional capability of each service, not a deployment assumption.** Verification stays optional until an operator enforces it, so enabling a certificate authority cannot break a working hop. | Yes: each hop runs with TLS off and on from configuration alone, without a rebuild |
| 9 | **East-west traffic is direct.** The registry reaches the IAM data access service pod to pod, with no internal gateway or load balancer between them. | Yes: the registry resolves and dials the service itself, and no gateway sits in the path |
| 10 | **Slug authority has one holder at a time.** The registry's database holds it while a single instance serves everyone, and the Topology Service holds it from the moment a second Cell can create a namespace; every slug created before the handover is seeded into the Topology Service first. | No: the handover is a one-time operational step |
| 11 | **Customer migration is rebalancing capability, not throwaway work.** Moving customers off the global instance uses the tooling that rebalances Cells thereafter, and aims for the smallest customer-visible interruption that tooling can achieve. | No |

### Who provides what

Runway provisions the general case, and the application consumes it through Fairway-generated service bindings: the database, the cache, and the Private Service Connect link that reaches a store another team owns.

On GitLab.com, two exceptions are COM modules, owned by the team that needs them and managed outside Runway:

- **Object storage and the CDN in front of it**, as one module, because the two are strongly coupled.
- **The IAM store**, owned by the Auth team and reached over the Runway-provisioned Private Service Connect link.

Where the platform provisions the bucket instead, for example Runway on Dedicated, a service binding hands the registry the bucket's location, and its credentials when the binding carries them, but never a client. This binding only fills in what the registry's own storage configuration leaves unset. Explicit configuration always wins, so an operator can override the binding during an incident.

### Adoption path

**Phase 1: single global deployment.** The registry runs as a single global deployment on Runway for GKE v2, the Enterprise, non-Cellular instance of Runway.
It is multi-tenant, with tenants isolated by namespace partitioning: the database is partitioned by namespace ([ADR-007](007_database_schema.md)), and object-storage paths and deduplication are scoped per namespace ([ADR-008](008_content_addressable_storage.md)).
There is no per-Cell deployment, no routing through the HTTP Router, and no migration tooling.
Four components are built and deployed: the registry, the IAM data access service, the authorization sidecar, and the [brand list validator](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/artifact_registry/decisions/015_slug_policy/) (internal).

**Phase 2: Cells.** Once a Theseus Platform Binding for Cells and Dedicated exists, the registry is deployed as part of the Cell infrastructure, through Instrumentor rather than a parallel cellular fabric.
Customers are migrated from the global instance into a Cell, by default the Cell in the same isolation boundary as the customer's GitLab Cell — a rule of thumb, not a hard rule.
Slug authority moves to the Topology Service at this point, under constraint 10.

## Architecture

```mermaid
flowchart TB
  rails["GitLab Rails (legacy .com)"]

  subgraph cf["Edge (DDoS, WAF, rate limiting)"]
    arzone["Artifact Registry zone (Runway-provisioned)"]
    iamzone["IAM Data Access zone (Runway-provisioned)"]
  end

  subgraph gke["Runway for GKE v2 - single global deployment"]
    iam["IAM Data Access (Go service)"]
    blv["Brand List Validator (Go service, no backing-store dependencies)"]
    subgraph arpod["Artifact Registry pod"]
      ar["Artifact Registry (Go service)"]
      glaz["Authorization sidecar"]
    end
    ardb[("Artifact Registry database (Runway-provisioned)")]
    redis[("Cache (Runway-provisioned)")]
    psc{{"Private Service Connect (Runway-provisioned)"}}
  end

  subgraph gcscdncom["Object storage + CDN COM module (Artifact Registry, outside Runway)"]
    gcs[("Object storage")]
    cdn(["CDN (bucket origin, signed URLs)"])
  end

  subgraph yugacom["IAM store (Auth team)"]
    yuga[("IAM database, exposed through a Postgres binding")]
  end

  arzone -- "HTTPS" --> ar
  iamzone -- "HTTPS" --> iam
  rails -- "gRPC+TLS (via the edge) - relationship management" --> iamzone
  rails -- "HTTPS (via the edge) - REST API for frontend and admin operations" --> arzone
  ar -- "HTTPS, signed URL" --> cdn
  ar -- "gRPC" --> glaz
  ar -. "gRPC, pod to pod, no internal gateway" .-> iam
  iam -- "SQL / TLS" --> psc
  psc -- "SQL / TLS" --> yuga
  ar -- "SQL / TLS" --> ardb
  ar -- "HTTPS" --> gcs
  ar -- "TCP, plain" --> redis
```

## Transport security

Clients and the monolith reach both services over HTTPS at the edge, the registry's database accepts encrypted connections only, and object storage and the CDN serve HTTPS.
Three hops inside the cluster are plain: the registry to its authorization sidecar, loopback only by configuration; the registry to the IAM data access service, pod to pod; and the registry to its cache.

A plaintext request to the edge is refused rather than redirected.
A redirect makes a client configured with `http://` work, so a client that sends its credential on every request, such as `dnf` reading a `.repo` file, sends it in the clear each time without anyone noticing.

On GitLab.com the three plain hops carry no application-level TLS.
Each is authenticated, the network is private, and [the provider encrypts traffic that crosses a physical boundary it controls](https://cloud.google.com/docs/security/encryption-in-transit); within one boundary, physical security stands in.

Self-Managed and Dedicated assume no platform guarantee, and some operators mandate encryption on every hop.
Serving TLS on these hops is therefore an optional capability of each service, not a deployment assumption: the operator provides file-based key pairs and turns it on.
GitLab.com runs with it off and may adopt it like any operator.

Mutual TLS with workload identity is an open direction, not a decision; [ADR-020](020_authentication_flow.md) records it under future work.
Two events reopen it: a per-hop encryption or workload-identity mandate from a supported deployment model, or the authentication architecture settling the Unified Request Token direction.

## Consequences

### Positive

1. **The registry ships without waiting** on HTTP Router integration or a Theseus Platform Binding for Cells and Dedicated.
1. **The platform is built against a real production workload**: each capability arrives just ahead of the product that needs it, and in a form the next Modular Component reuses.
1. **Backing stores follow one provisioning model with a named owner each**, so nothing is provisioned by hand and nothing is unowned.
1. **The cellular step reuses proven automation**, giving the registry and the Modules after it one deployment and operations path rather than two competing ones.
1. **Nothing is wasted on migration**: moving customers off the global instance is the same rebalancing capability the cellular architecture needs anyway.

### Negative

1. **Phase 1 is not cellular**: no per-Cell deployment, no request routing, no migration tooling. Cells reach the registry through the global instance, which is a temporary state. Moving into cellular infrastructure also needs the trusted issuer's public key to reach every Cell ([ADR-020](020_authentication_flow.md#authentication-flow)) and each Cell to be able to call the relationships API.
1. **Tenant isolation rests on namespace partitioning** inside one shared data plane; the stronger isolation and resiliency of the cellular model arrive only with Phase 2.
1. **A later migration is unavoidable, and its risk grows with delay.** Vertical scaling of the global instance is a temporary hedge, so the longer it grows the larger the eventual move. The global instance runs on Google Cloud and the cells on AWS, so the move pays cross-provider egress that scales with both customer activity and the delay. The migration tooling is best built once as shared infrastructure for every cellular Module, which takes time: depending on the urgency of the first migration it may be used before it is mature, with minutes or hours of disruption before it can migrate with seconds of customer-visible interruption.

## Alternatives considered

### Do nothing: wait for the cellular target

Hold delivery until HTTP Router integration, the Theseus Platform Binding for Cells and Dedicated, and per-Cell migration tooling are all in place.
Rejected: all three are in flight, so waiting delays the product without removing any of the work, and the platform loses the real workload that forces its capabilities to be integrated.

### A parallel cellular fabric for the registry

Stand up a registry-specific cell architecture, independent of the existing Cells and Dedicated investment in Instrumentor.
Rejected: it duplicates the most complex and costly part of the platform, fragments the deployment and operations story, and makes deploying Modules into Single-Tenant, Dedicated, Dedicated for Government and Self-Managed harder rather than easier.
Making the hardest component cellular on its own pays that cost with none of the fleet-wide benefit.

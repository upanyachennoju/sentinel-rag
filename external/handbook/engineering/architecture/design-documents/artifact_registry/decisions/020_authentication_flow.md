---
title: "Artifact Registry ADR 020: Authentication Flow"
owning-stage: "~devops::package"
description: "Authentication design for the Artifact Registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Proposed**

This ADR covers **authentication** only: how a caller's identity is established.
**Authorization** (roles, policy evaluation, role assignments) is covered by [ADR-021: Authorization](021_authorization.md).

## Context

Clients authenticate to the Artifact Registry with short-lived tokens issued by their GitLab Rails instance, through a dedicated API endpoint or, where Rails itself acts for the user, in process.
The Artifact Registry validates these tokens locally and is not involved in issuing them.

The contract with the Auth Platform team is the [Artifact Registry and Auth Platform interface agreement](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/), which sets six requirements (R1–R6).
This ADR consumes the authentication requirements: R1 (token exchange), R2 (token validation) and R3 (token payload).

## Decision

**The Artifact Registry authenticates clients by locally validating short-lived tokens issued by GitLab Rails, through a dedicated token-exchange API endpoint or in process where Rails itself acts for the user.**

### Iteration scope

The first iteration targets same-boundary topologies (`.com ↔ .com`, `SM ↔ SM`), where a single instance has a single trust anchor.
Rails signs the token with the Cloud Connector v1 key, every token names an organization as its principal's origin, and `gitlab_instance_uid` is omitted from the payload.
The cross-boundary topology, where many Self-Managed instances share one SaaS Artifact Registry, is a follow-up iteration.

### What must always hold

| # | Constraint | Machine-checkable? |
| --- | --- | --- |
| 1 | **No callback to the GitLab instance while processing a request.** The issuer's keys are synced out of band. | Yes: once keys are cached, a request authenticates while the GitLab instance is unreachable |
| 2 | **Only a token from the trusted issuer authenticates an end user.** The Artifact Registry never accepts or exchanges a client's long-lived GitLab credential. | Yes: a token that fails the signature, algorithm, audience or expiry check is rejected, and so is a long-lived GitLab credential |
| 3 | **Tokens are short-lived.** No token lives longer than 12 hours, and one minted from a CI/CD ID token or issued into a CI job's payload does not outlive the job. | Yes: no issued token expires more than 12 hours after it is issued, and a token minted from an ID token or issued into a job payload expires no later than the job's timeout |
| 4 | **A token reaches only its own organization's namespaces.** The token's organization must equal the namespace's owner anchor, compared as opaque values. | Yes: a token for another organization is refused on every namespace-scoped route |
| 5 | **Build metadata never decides a request.** It comes only from a credential the CI job presents at the exchange, never from a database, and a missing or malformed value means no build metadata. | Yes: a token with missing or malformed build metadata authenticates the same as one without it |
| 6 | **A service-to-service call presents every layer its edge requires.** There is no anonymous mode. | Yes: a call missing a required layer is rejected |
| 7 | **A rejected service token reveals nothing.** A missing token and a wrong one look the same to the caller. | Yes: both get an identical response |
| 8 | **A service token rotates without downtime.** A current and a next value are accepted together. | Yes: both values authenticate during a rotation |
| 9 | **The development credential never runs beside token exchange or enforced authorization.** | Yes: a configuration that combines them fails to load |
| 10 | **A Kubernetes peer is admitted only when the path is on, its identity is allowlisted, and the route opts in.** A cluster-issued token that fails verification is never retried as an end-user token. | Yes: a peer missing any of these is rejected |
| 11 | **A composite identity never authenticates.** A token whose principal acts for another party is rejected. | Yes: a token whose `gitlab.identities` names any party, or cannot be read, is rejected, and one with the claim absent or empty is accepted |

### Non-production development mode

The decision above governs every deployment that serves real artifacts.
The Artifact Registry also has a **non-production development mode**, so it can run where no GitLab instance can issue or sign tokens, such as a local checkout or a test rig.
It is off by default.

In this mode the Artifact Registry authenticates against a static development credential instead of a Rails-issued token.
Three of its properties cut against the decision above:

1. **It establishes no principal.** It carries none of the [R3 payload claims](#token-payload-r3), so a request it authenticates resolves to an identity with no subject.
1. **It is long-lived and static, not short-lived and issued**, so the short-lifetime reasoning under [Consequences](#consequences) does not apply to it.
1. **It is also the service token** on the [GitLab Rails to the Artifact Registry internal API](#gitlab-rails-to-the-artifact-registry-internal-api) edge, in the header a production deployment uses.
   The developer holds that edge's credential too, unlike the deployment credential [The two layers](#the-two-layers) describes; the service-token layer still applies, with the same comparison and opaque rejection.

All three are admissible because the mode admits no real principal and holds no production data, so there is nothing to impersonate and nothing of value to reach.
The topologies this ADR governs never run it.

One switch selects the mode together with the unenforced authorization posture, for the reason [ADR-021](021_authorization.md#non-production-development-mode) records.

## Architectural constraint

**No callbacks during request processing**, from the [interface agreement](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/#no-callbacks-during-request-processing), shapes this decision.
Everything needed to verify a request token MUST be in the token or already cached locally, which makes local, stateless validation a hard requirement rather than an optimization.
It matters most across boundaries, where a Self-Managed instance may be unreachable from a SaaS Artifact Registry.
The constraint targets the GitLab instance, not the dependencies the Artifact Registry is deployed with, and the periodic key sync (see [Token validation](#token-validation-r2)) runs outside request handling.

## Authentication flow

Rails issues the token (R1), and the Artifact Registry validates it locally against its trusted issuer's public keys, which it syncs periodically and caches (R2).
The client gets the token from its GitLab instance directly, so the Artifact Registry never sees the client's long-lived credentials.

## Token issuance (R1)

Rails exposes a dedicated token-exchange API endpoint that accepts client credentials and returns a short-lived token for the Artifact Registry.
Where Rails itself acts for the user, it issues the same token in process instead.

1. **Credentials.** The endpoint accepts standard GitLab API credentials that resolve to a `User`, the only principal type the first iteration issues tokens for.
   A credential that resolves to no user, such as a deploy token, is not accepted.
   The typed `sub` claim (see [Token payload](#token-payload-r3)) lets other principal types follow without changing its meaning.
1. **Client-side exchange.** The client obtains the token from its GitLab instance and presents it; the Artifact Registry never performs the exchange.
1. **Lifetime.** Tokens live 12 hours at most, with a short default.
   A client may request any lifetime up to that cap, so long builds do not expire mid-flight.
1. **Enablement.** Token exchange should fail for organizations that have not enabled the Artifact Registry (R1, a SHOULD).
   It is an availability gate only, checked at issuance on the Rails side, which owns the organization-level setting.
   Access does not rely on Unit Primitives or add-ons, since no Artifact Registry add-on exists under the credit-based billing model.
   On its side, the Artifact Registry binds the token to the namespace: the token's organization, `gitlab.origin_id`, must match the `entity_id` of the namespace's owner anchor ([ADR-001](001_organizations_as_anchor_point.md)).
   It is an opaque comparison that requires no organization awareness.
1. **CI/CD ID token exchange.** A CI job may present its CI/CD ID token as the credential.
   The ID token must carry a single fixed audience reserved for token exchange, matched exactly, so an ID token issued for another relying party cannot be exchanged.
   The principal is the user running the job, with the same checks as every other credential.
   The issued token cannot outlive the job.
   The job token stays accepted alongside it; a job-token exchange carries no build metadata.
1. **In-process issuance.** Where Rails already acts for a user and no client can call the endpoint, it may issue the token in process.
   Examples are the Ruby client acting for the signed-in user ([ADR-014](014_frontend_to_artifact_registry.md)) and the registry credential in a CI job payload, which the runner needs before any job script can exchange a credential.
   The token is the one the endpoint issues, with the same issuer, keys, claims and audiences, so the Artifact Registry validates it unchanged and is still not involved in issuing it.
   Each surface applies the endpoint's issuance rules: the user is a member of the organization the token names, that organization has the Artifact Registry activated, and the token lives at most 12 hours, a CI job's token no longer than the job's timeout.
   The endpoint's per-user rate limit does not apply to in-process issuance.
   When issuance moves into the IAM token service, these surfaces move with it.

## Token validation (R2)

The token is a JWT signed with the GitLab instance's Cloud Connector keys.
The Artifact Registry is configured with one **trusted issuer**, its GitLab instance, and syncs that issuer's public keys out of band.
It validates each token's signature against those cached keys, pins the signature algorithm, and rejects a token with the wrong audience or a past expiry.

Keys must be refreshed periodically, and a stale key kept briefly if a refresh fails, so a key-provider blip does not reject otherwise valid tokens ([R2](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/#r2--token-validation)).

Reusing the Cloud Connector v1 keys keeps the first iteration simple: it needs no new key-distribution infrastructure.
The target state moves key serving to GATE, but the Artifact Registry's action, verifying the signature against cached trusted keys, does not change.

## Token payload (R3)

[AUTH-021](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/decisions/021-modular-service-token-payload-schema.md) defines the token's payload.
This ADR relies on these properties of it:

1. **The token is enough to authenticate.** Everything the Artifact Registry needs to establish the caller is in the token, so no callback is needed.
1. **The principal is typed.** `sub` names the principal with its type, so the claim can extend to principal types other than `User` without changing its meaning.
   The `gitlab` identity claims name the principal's origin, the origin's id and the principal's id within it.
1. **One token serves both services.** The token carries the Artifact Registry's audience and the relationships API's, so the Artifact Registry can forward it unchanged (see [Service-to-service authentication](#service-to-service-authentication)).
1. **Build metadata comes from the presented credential.** The `gitlab.job` claims are present only when the exchanged credential was a CI/CD ID token, and their values are copied from it, never from a database, so the IAM token service can make the same copy.
   They carry no authorization meaning.
   A consumer treats a missing or malformed value in any of these claims as "no build metadata" for the whole object, and never fails the request over it.
1. **Authorization-bearing claims belong to ADR-021.** This token establishes *who* the caller is; *what they may do* is evaluated separately.
   Whether authorization also considers the source credential type, for example a personal access token versus a CI job token, is ADR-021's question too.

## Service-to-service authentication

Calls between GitLab services, over more than one edge, need their own answer.
This section gives the shared pattern first, then what each edge carries.

### The two layers

1. **Service token.** Answers "is the calling process a trusted peer service?" A static, symmetric shared secret, compared in constant time.
   It carries no identity, so the result is only accept or reject.
1. **Caller identity.** Answers "who does the call act for?" Present only when the call acts for someone.
   Today that is the end user's token, verified as in [Token validation](#token-validation-r2).

Which layers apply depends on the edge.
A call made on behalf of an end user carries both.
A call that is not user-initiated has no identity for the second layer to carry, so the service token alone authenticates the caller.
Whichever layers apply, all of them are required: failing any one rejects the call as unauthenticated, and there is no anonymous mode.
The service token never authorizes anything on its own; where an end-user identity is present, authorization derives from that principal (see [ADR-021](021_authorization.md)).

1. **Credential names are per service.** Each service names the service-token credential it accepts, so request logs show which caller hit which service.
1. **The service token is a deployment credential.** It is provisioned as a secret to the calling service and is never visible to end users.
   The [non-production development mode](#non-production-development-mode) is the one exception.
1. **Health checks skip both layers**, so Kubernetes probes work without credentials.

### Artifact Registry to the relationships API

Both layers apply.
The relationships API is IAM's `iam-data-access` service.

Each side verifies the end-user token independently: the Artifact Registry on ingress against its own audience, and the relationships API again on its own.

On the data path, the Artifact Registry forwards the client's own token unchanged, so the user's identity flows end to end.
That includes the per-request lookup that bounds repository-list visibility by the caller's own grants, which IAM admits only for a subject in the caller's own organization.

Admin and UI flows that read or change role assignments go through a Rails GraphQL wrapper instead, which requests its own token for the relationships API from the Rails token issuer.

### GitLab Rails to the Artifact Registry internal API

The service token alone applies.
The internal API is the Rails-facing surface defined in [ADR-009](009_api_design.md#gitlab-api).
Its calls are not made on behalf of an end user, so there is no identity for the second layer to carry.
The service token is an interim mechanism here; see [Future work / open debates](#future-work--open-debates) for the direction.

### Services in the same cluster: Kubernetes service-account tokens

A service running in the same Kubernetes cluster as the Artifact Registry can call it as itself, with no Rails-issued token and no service token.
This path is the first step of a longer effort whose open items are under [Future work / open debates](#future-work--open-debates).
It is off by default, behind a switch an operator turns on per deployment.

1. **The credential is the caller's projected service-account token**, verified offline against the cluster's published keys, as an end-user token is.
1. **The issuer selects the verifier.** The end-user token travels in the same header, so the token's issuer decides which verification it gets.
   The issuer is read before verification only to choose; the chosen verifier still checks everything, and a token it rejects is refused with no fallback to the other path.
1. **Identity is the service account, as a SPIFFE ID**, derived from the token's subject.
   Every pod running as that service account shares it.
1. **An allowlist of SPIFFE IDs is the whole trust boundary.** A verified token whose ID is not listed is rejected.
   The caller acts for no end user and names no organization, so no GitLab principal is established; [ADR-021](021_authorization.md#services-in-the-same-cluster) records what an accepted caller may do.
1. **Each route opts in.** A route that does not admit this caller rejects it, whatever the token.

## Alternatives considered

The token mechanism follows from the [interface agreement](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/), and the Auth platform weighed its alternatives on its side.
On the Artifact Registry's side, two options lost:

1. **Do nothing: accept GitLab credentials directly.** The Artifact Registry would take personal access tokens and job tokens as clients send them today.
   Rejected because checking such a credential needs a call to the GitLab instance on every request, which the [no-callbacks constraint](#architectural-constraint) forbids, and because the Artifact Registry would then hold long-lived credentials.
1. **The Artifact Registry performs the exchange.** Rejected for the same two reasons: it would receive the long-lived credential and call the GitLab instance while handling the request.

The source of the `gitlab.job` build metadata was decided with the Authentication team ([AUTH-021](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/decisions/021-modular-service-token-payload-schema.md)).
The exchange endpoint is to move into the IAM token service, which cannot read CI job records from the Rails database, and several package clients can send only one credential, so the claims must come from a credential the job presents at the exchange.
Three options were weighed:

1. **Self-attestation (SLSA or npm provenance).** The job builds and signs an in-toto statement binding the metadata to the artifact digest, and the Artifact Registry verifies it.
   It is the only option that binds the facts to the published bytes, and it remains the upgrade path if artifact substitution in the publish path becomes a threat to defend against.
   Rejected for now: it needs publish-side tooling for every package format, a statement schema and a new verification path.
1. **The Artifact Registry verifies the ID token as a second credential.** Same source of truth, presented alongside the access token.
   Rejected because Maven, npm and Docker clients can send only one credential; routing the ID token through the exchange keeps one token and one set of trusted keys.
1. **Claims from the database now and the JWT job token later.** Rejected because the token service is part of the auth infrastructure and must not depend on a feature's database tables, the JWT job-token rollout is a breaking change not scheduled before FY28, and it leaves Artifact Registry-specific claim assembly inside the generic issuer path.

The ID token is the only credential a CI job can request that GitLab signs, that carries all of the `gitlab.job` claims, and whose issuance depends on no other rollout.
Because the claims prove nothing about the published bytes, they are called build metadata, not provenance.

## Consequences

### Positive

1. **Independent of Rails availability during request processing**: because validation is local and stateless, the Artifact Registry can authenticate requests even when the originating GitLab instance is unreachable.
1. **Short-lived tokens limit blast radius**: the Artifact Registry never handles the client's long-lived GitLab credentials, only short-lived tokens, so a leaked token expires quickly and exposes far less than a leaked personal access token.
1. **Aligned with platform direction**: the Artifact Registry consumes the platform's token-exchange and validation primitives rather than maintaining a bespoke flow.

### Negative

1. **Interim requires a connection to the GitLab instance**: to validate tokens, the Artifact Registry syncs issuer keys from the GitLab instance, out of band rather than per request.
   The end-state goal is no GitLab-instance connectivity at all, which the target state reaches by serving keys from GATE.
1. **Reuses Cloud Connector v1 machinery**: the interim relies on the existing Cloud Connector v1 keys rather than GATE-issued keys.
1. **Issued tokens cannot be revoked before expiry**: with local validation and no callback or blocklist, a token stays valid until it expires even if the originating credential is revoked moments after issuance, for example a phished personal access token exchanged for a 12-hour token.
   The short default lifetime mitigates it, and it is an accepted trade-off for the beta; stronger sender binding (such as DPoP) and key rotation are possible future hardening.
   The CI/CD ID token adds a second bearer credential with the same exposure: any holder of an exfiltrated ID token can exchange it until the job's timeout, including from another job, and the issued token then carries that token's build metadata and acts as its user.
   Authorization is no wider than the token already grants; the ID token is masked and redacted like the job token, each exchange is audited, and single-use tracking and sender binding in the token service close the gap.
1. **Only jobs that opt in carry build metadata**: a job holds an ID token only when it opts in, through the Artifact Registry's built-in CI/CD template, which requests the ID token and exchanges it inside the job, or by declaring its own ID token with the reserved audience and exchanging it itself.
   A job that does not opt in exchanges its job token, and a job whose ID-token exchange fails falls back to the job token with a warning; either way the issued token carries no build metadata, so coverage depends on jobs opting in.
   The template exports the issued token in an environment variable visible to every later script in the job, and because the template obtains it, not GitLab, GitLab does not mask it in job logs.
   Once [Ambient Credentials in CI](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/proposals/004-ambient-credentials-in-ci.md) exist, they replace this path.

### Mitigations

- The Artifact Registry's validation logic is the same for the interim and target issuers; only the source of the issuer's keys changes, which limits the blast radius of the migration.

## Future work / open debates

These authentication questions are open and out of scope for the first iteration.

1. **Cross-boundary issuer key and `gitlab_instance_uid`.** The cross-boundary follow-up has many Self-Managed instances behind one trust anchor, so a token must identify its issuing instance.
   Reintroducing `gitlab_instance_uid`, or an equivalent, and the resulting change to the validation model are open.
   Exchanging the job token automatically for remote runners that reach a SaaS Artifact Registry falls under this follow-up.
1. **Target-state service credentials.** The service token is an interim mechanism.
   The direction is to replace shared secrets with mutual TLS and workload identity, using SPIFFE-style caller identifiers, and to carry caller identity in a GitLab Unified Request Token ([URT](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/glossary.md)).
   Neither direction is decided, and the URT does not exist yet.
   In-cluster transport security, including the terms for revisiting mutual TLS, is in [ADR-024](024_infrastructure_delivery.md#transport-security).
1. **Organization scoping for in-cluster service callers.** A service account [accepted in the same cluster](#services-in-the-same-cluster-kubernetes-service-account-tokens) acts in every organization the routes that admit it reach.
   Binding a caller to the organizations it serves, by configuration or by a signed claim, is open.
1. **Composite identities.** Revisit constraint 11 when an agent flow needs to act for a user with its own identity, since agents act with the user's own token today and no composite token reaches the Artifact Registry.

## References

1. [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md)
1. [ADR-021: Authorization](021_authorization.md): the companion ADR for authorization
1. [ADR-022: Namespace Decoupling](022_namespace_decoupling.md)
1. [Artifact Registry and Auth Platform interface agreement](/handbook/engineering/architecture/design-documents/artifact_registry/agreements/auth/): the R1–R3 (authentication) requirements consumed here
1. [AUTH-021: Modular service token payload schema](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/decisions/021-modular-service-token-payload-schema.md): the token payload, including the `gitlab.job` object
1. [AUTH-019: GATE identity federation](https://gitlab.com/gitlab-org/architecture/auth-architecture/design-doc/-/blob/main/decisions/019-gate-identity-federation.md): cross-boundary authentication

---
title: 'GitLab Secrets Manager ADR 015: Relay Audit Events Through a Local Sidecar'
description: 'Amends ADR-011: OpenBao sends audit events to a local relay sidecar that buffers and retries delivery to GitLab Rails, instead of posting to Rails on the request path.'
owning-stage: "~devops::security platform"
toc_hide: true
---

## Context

[ADR-011](011_http_audit.md) introduced the `http` audit device. OpenBao posts
each audit entry to the Rails internal API
(`/api/v4/internal/secrets_manager/audit_logs`). Rails turns the entries into
GitLab audit events and usage tracking events.

OpenBao writes audit entries synchronously: the request entry before the
operation runs, the response entry before the response is sent. As a result,
every OpenBao request waits for Rails to answer these POSTs. The time OpenBao
spends serving a request is mostly spent waiting on Rails, and a slow POST
makes the OpenBao request slow, whatever the operation
([gitlab-org/gitlab#602179](https://gitlab.com/gitlab-org/gitlab/-/work_items/602179)).
This makes it hard for OpenBao to meet latency objectives that depend on Rails
response times.

For illustration, a sample of GitLab.com requests taken in October 2026
([gitlab-org/gitlab#633021](https://gitlab.com/gitlab-org/gitlab/-/work_items/633021)):

- Audit took about 218 ms per request (about 102 ms for the request entry,
  about 116 ms for the response entry), against about 12 ms of OpenBao work.
- A runner secret read sends four audit entries, because the login and the
  read are two requests. Each entry waits for its own POST, up to the
  configured `request_timeout` (5 seconds on GitLab.com).

Making Rails faster doesn't remove this cost. The endpoint already only
enqueues a Sidekiq job, so even a healthy POST adds a round trip to Rails for
every audit entry.

Delivery is also less reliable than ADR-011 assumed. OpenBao fails a request
only when *every* audit device fails. With the `stdout` device configured, a
timed-out POST to Rails drops the event for Rails while the request succeeds.
There is no SLO for Secrets Manager audit events, and best-effort delivery is
acceptable for now, as agreed in the
[audit relay design issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/602503).

Options for taking the POST off the request path were evaluated in
[gitlab-org/gitlab#602503](https://gitlab.com/gitlab-org/gitlab/-/work_items/602503).
Constraints:

- GitLab.com runs OpenBao on Runway. Sidecars are supported, but there are no
  persistent volumes, no `StatefulSet`, and no Cloud Run.
- Self-managed installs use the OpenBao Helm chart on any Kubernetes cluster.
- Cells will run on GKE and EKS.

## Decision

This ADR amends ADR-011. The event format and the event types in ADR-011
still apply. Only how events reach Rails changes.

### Local relay sidecar

OpenBao's `http` audit device posts to a [Vector](https://vector.dev) sidecar
on `127.0.0.1`. Vector re-posts each entry to Rails:

- **Memory buffer**, `when_full: drop_newest`, acknowledgements off. OpenBao
  gets an answer right away, whatever the state of Rails (about 1 ms in local
  tests, October 2026). The buffer size sets how long an outage it covers:
  event rate × (Rails outage + Rails startup + drain time).
- **Capped delivery**: a fixed `request.concurrency` on the sink, sized from
  Rails capacity, instead of Vector's default adaptive concurrency. Vector
  sends a backlog as fast as Rails accepts it, so an uncapped relay fills
  Rails' request queue (see risks).
- **Retries** with backoff on connection errors, timeouts and 5xx responses.
  4xx responses are not retried.
- **Body forwarded unchanged**, one entry per request, with the same headers.
  The Rails endpoint needs no change.
- **Request-type entries are dropped** in Vector, since Rails discards them.
  So are entries with neither `group_id` nor `project_id` in
  `auth.metadata`, which Rails ignores as unknown events.
- **The token** is read from a mounted secret file (Vector `directory`
  secret backend). OpenBao's own header is not forwarded.
- **Native sidecar** (init container with `restartPolicy: Always`). It starts
  before OpenBao and stops after it, so it can send its queue on shutdown.
- **Probes on Vector's Prometheus exporter** (`/metrics`): a startup probe and
  a liveness probe. The Vector API, which serves `/health`, stays off: the
  kubelet probes the pod IP, and on the pod IP the API would let anything
  that can reach the pod stream every event through `vector tap`, without
  authentication. There is no readiness probe. Kubernetes already counts a
  native sidecar in the pod's readiness, so the pod leaves the load balancer
  whenever Vector isn't running.

### OpenBao changes

Proposed upstream, carried as patches until accepted:

1. **Per-device failure counters**: `audit.<device>.log_request_failure` and
   `audit.<device>.log_response_failure`. Today a single failing device shows
   up only in error logs.
2. **`required` audit devices**: an optional flag that makes a request fail
   when that device fails, even if another device succeeded. The `http`
   device to Vector is marked `required`. The `stdout` device stays as a full
   local copy. The flag is read through `env://`, so operators can turn it off
   without replacing the device.

Request entries keep going to Vector, so a failed relay rejects a request
*before* it runs, not after.

### Routing to cells (out of scope)

Today a single OpenBao cluster serves all cells, and Vector posts to the
existing Rails endpoint. Delivering each audit event to the Rails of the cell
that owns the group or project is out of scope for this ADR. What we know about
it is recorded here so it isn't lost:

- The [HTTP router](https://gitlab.com/gitlab-org/cells/http-router)
  has no rule for the audit endpoint. It falls into the generic `/api/*` rule,
  which routes by session, and OpenBao has no session. Header-based routing
  (`X-GitLab-Organization-ID`) exists only for GraphQL and Jira Forge.
- Rails takes the scope from `auth.metadata.group_id` or `project_id`, group
  first, so these are the routing keys. Every event Rails acts on has one of
  them.
- Vector can build the URL from the entry:
  `…/secrets_manager/groups/<group_id>/audit_logs`, or
  `…/projects/<project_id>/audit_logs`. URI templates with a fixed host and
  path prefix pass Vector's template confinement. A header holding only the
  ID would not, unless that safety check is disabled.
- This needs HTTP router rules for these paths (precedent:
  `/api/v4/internal/gitlab_subscriptions/namespaces/:NamespaceId/*`), and Rails
  routes that call the same handler. Rails keeps reading the IDs from the body.

OpenBao clusters will eventually be local to each cell. Whether per-event
routing is still needed then depends on how a cell's relay reaches Rails. If it
posts to the cell's Rails directly, a fixed URL per cell is enough. If it posts
through the HTTP router, the routing keys and rules described above are still
required. Organizations moving between cells may need special handling either
way.

### Delivery guarantee

Best-effort. Events are lost only when:

- Vector restarts or crashes, or the pod or node is lost, while Rails is
  unavailable;
- the buffer is full;
- Rails returns 4xx.

Each case is visible in metrics. If the relay itself is unreachable, requests
are refused, so no event is lost silently.

### Validation

The relay was tested before implementation on a self-managed instance using
the GitLab and OpenBao charts, on a single-node GKE sandbox (October 2026).
These numbers are samples from that sandbox, not measurements of GitLab.com
([sandbox test results](https://gitlab.com/gitlab-org/gitlab/-/work_items/635495#note_4130399258)):

- Under load, the mean time OpenBao spent writing an audit entry went from
  about 1.2 s with direct POSTs to Rails to about 23 ms with Vector, and no
  events were lost.
- With Rails down, OpenBao requests were unaffected. With direct POSTs,
  each audit entry waited for the 5-second timeout.
- With Rails saturated and Vector's default adaptive concurrency, OpenBao's
  OIDC discovery requests to Rails failed and provisioning failed for 16 of 36
  secrets managers. With `request.concurrency: 2` (for 8 Puma threads),
  there were no failures.
- A 10,000-event buffer filled during a 5-minute Rails outage, and about a
  third of the events were dropped.

## Consequences

### Benefits

- OpenBao no longer waits on Rails. A slow or unavailable Rails delays audit
  delivery but doesn't slow down or fail OpenBao requests, as long as
  delivery is capped (see risks).
- Fewer events lost than today: a slow Rails means queuing and retries, not a
  dropped event after a timeout.
- Failures are observable: per-device failure counters in OpenBao, buffer
  discards and sink errors in Vector.
- The same relay works on GKE, EKS and any self-managed Kubernetes cluster. It
  uses no cloud services.
- No Rails change is required. The endpoint, body and token stay the same.

### Trade-offs and risks

- **One more component.** A Vector image to build, scan and upgrade, plus its
  configuration and alerts.
- **Availability depends on the relay.** With `required`, OpenBao refuses
  requests while Vector is unreachable. Vector is local and restarts in
  seconds, and the flag can be turned off through an environment variable.
  Even without `required`, a pod is out of the load balancer while its
  Vector isn't running, because the pod isn't ready. The impact isn't limited
  to that pod: standbys forward every request to the active node, which writes
  all audit entries. If the active node's Vector isn't running, its pod still
  serves the requests that standbys forward. Without `required` their events
  don't reach Rails, and with `required` every request fails until Vector is
  back.
  An invalid Vector configuration makes the sidecar crash-loop and keeps
  OpenBao down, so each configuration is checked with `vector validate` in CI.
- **Relay delivery competes with other Rails traffic.** After an outage or a
  burst, Vector sends its backlog as fast as Rails accepts it. Uncapped, this
  fills Rails' request queue and delays other requests, including the OIDC
  discovery requests OpenBao sends to Rails when configuring JWT auth. That
  takes the Rails dependency back onto OpenBao's request path. The fixed
  concurrency cap prevents this, at the cost of a slower drain and a backlog
  that grows whenever the event rate exceeds the capped delivery rate.
- **The buffer limits the outage covered.** Past `max_events`, new events are
  dropped. A larger memory buffer costs memory; a disk buffer needs a
  persistent volume (see alternatives).
- **Best-effort delivery.** Not suitable if Compliance or usage tracking later
  requires guaranteed delivery. That would need a durable buffer: a disk
  buffer on a persistent volume, or a managed queue (see alternatives).
- **Changing Vector's config on Runway restarts OpenBao.** Sidecars can't
  mount ConfigMaps, so the config is built into the image, and a change is a
  new deployment. In the chart, a ConfigMap with live reload avoids this.
- **Duplicates.** A retry after Rails processed an event but timed out
  delivers it again. Rails already removes duplicates by `request.id`
  (`AuditLogWorker`).
- **Memory use is bounded by `max_events` only with `drop_newest`.** In a
  local test (Vector 0.59, October 2026), `when_full: block` held about
  14,000 events with `max_events: 5` before blocking.

### Required changes

- OpenBao: per-device failure counters, the `required` flag, docs.
- Runway: init container `env`; covered by [runwayctl!2103](https://gitlab.com/gitlab-com/gl-infra/platform/runway/runwayctl/-/merge_requests/2103)
- Runway: init container `volumeMounts` and `secretEnvFrom`; covered by [runwayctl!2119](https://gitlab.com/gitlab-com/gl-infra/platform/runway/runwayctl/-/merge_requests/2119)
- `secrets-manager-runway`: the Vector image and sidecar, the new audit device,
  and telemetry filters that keep the per-device failure counters.
- Runbook: architecture, alerts, turning `required` off.
- OpenBao chart (later): optional sidecar; `uri` read through `env://`.

## Alternatives considered

### Asynchronous, batching `http` audit device in OpenBao

The device queues entries in memory and sends them in the background. It
needs no new component and works the same everywhere. But:

- the queue is lost if OpenBao crashes or is OOM-killed;
- without a new flush hook in OpenBao core, a step-down also loses the queue;
- it changes OpenBao's audit semantics upstream.

Kept as a fallback, and possibly the default for self-managed.

### Managed queue (GCP Pub/Sub, AWS SQS) with push delivery to Rails

The only option that survives losing a node. Rejected for now:

- it's specific to each cloud, so EKS needs a second implementation;
- Runway can't provision Pub/Sub for GKE services;
- Rails would have to verify OIDC tokens instead of the shared token;
- a push subscription can't route events to cells;
- self-managed instances would have to be reachable from Google.

Revisit if a delivery target requires guaranteed delivery.

### `file` audit device plus a log shipper

Rejected:

- the device and the shipper have to share a volume;
- log rotation needs SIGHUP across containers (`shareProcessNamespace`);
- no benefit over HTTP on localhost.

### Disk buffer on a persistent volume (`StatefulSet`)

Survives restarts, but Runway supports neither persistent volumes nor
`StatefulSet`. Not needed for best-effort delivery.

### Faster Rails endpoint, or fewer audit entries

The endpoint already only enqueues a job. Skipping request entries halves the
normal cost but leaves slow POSTs on the request path. Neither removes
OpenBao's dependency on Rails latency.

## References

- Design discussion: [gitlab-org/gitlab#602503](https://gitlab.com/gitlab-org/gitlab/-/work_items/602503)
- Latency investigation: [gitlab-org/gitlab#633021](https://gitlab.com/gitlab-org/gitlab/-/work_items/633021)
- Synchronous audit POST blocking requests: [gitlab-org/gitlab#602179](https://gitlab.com/gitlab-org/gitlab/-/work_items/602179)
- Runway sidecar fields: [runwayctl!1750](https://gitlab.com/gitlab-com/gl-infra/platform/runway/runwayctl/-/merge_requests/1750)
- Secret reads tracking: [gitlab-org/gitlab#597888](https://gitlab.com/gitlab-org/gitlab/-/work_items/597888)
- Pre-implementation validation: [gitlab-org/gitlab#635495](https://gitlab.com/gitlab-org/gitlab/-/work_items/635495#note_4130399258)
- Amends: [ADR-011: Use Streaming Audit Events for Customer Audit Ingress](011_http_audit.md)

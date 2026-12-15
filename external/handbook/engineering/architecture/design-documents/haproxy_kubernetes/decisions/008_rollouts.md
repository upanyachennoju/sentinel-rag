---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 008: Rollouts'
description: "How configuration and image changes are rolled out to the HAProxy pods."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management: the rollout steps and what halts them
- Fleet Management: Reloader on the clusters
- Delivery, release managers in particular: a config rollout in progress during a deploy

## Context

A configuration change on the VMs is a role JSON edit and a Chef
converge. To limit the risk, the person making the change disables Chef
on the fleet, enables it on a few production nodes, reads the rendered
diff and the logs there, and only then lets the rest converge. There is
no diff before the change is applied, no automated check, and rollback
is another converge.

On Kubernetes the rendered diff is in the MR (argocd-diff-preview), the
change is applied to `pre` and `gstg` before `gprd` through RollingSync, and
rollback is a revert. What a plain Deployment does not give is the
middle step: a small share of production running the new config for a
while, with something that stops the rollout if it goes wrong. A rolling
update with `maxSurge` and `maxUnavailable` goes through in one pass.
`kubectl rollout pause` can stop it, but only at the point it has
reached, and only until someone resumes it.

The runner managers migration relies on automated checks that halt a
rollout, with fast rollback, and that has worked well.

## Decision

Every change is applied to HAProxy by replacing pods. Nothing reloads a
running process. Changes are rolling updates of the Deployments, and
a startup probe on every release halts a rollout that does not start.

The rendered config goes into one ConfigMap per release, updated in
place, with a checksum annotation on the pod template so that every
config change is a new ReplicaSet. An immutable ConfigMap per rendering
would let a pod always start with the config its ReplicaSet was created
with, but ArgoCD counts the ConfigMaps of earlier renderings as out of
sync, which stalls the ApplicationSet's rolling sync. With the mutable
ConfigMap, a pod restarting during a rollout starts on the newer
config. Accepted for now. The way back is the immutable
ConfigMap marked as extraneous for ArgoCD plus a cleanup Job.

The lists and certificates from [ADR 005](005_configuration_inputs.md)
are the one input that changes under a running release. They are
mounted from a mutable Secret, and
[Reloader](https://github.com/stakater/Reloader) restarts the releases
that mount it when the Secret changes. Reloader watches Secrets only,
since the config ConfigMap already rolls the pods through the
checksum. The restart is a rolling update of the Deployment
(`maxSurge` 25 percent, `maxUnavailable` 0).
The same startup probe applies, so a list HAProxy cannot parse stalls
the restart at the first pod.

A startup probe on the check frontends means a new pod receives no traffic
until HAProxy has loaded the config and one health-check round has
passed. The round has to be waited for: HAProxy before 3.1 starts
every checked server as UP, so the probe would pass at once. Its
initial delay is one health-check round, and that delay is what covers
the startup window in the design document's risks. A config that does not start, or starts with no
reachable backends, stalls the rollout at the first new pod and the old
ReplicaSet continues to serve. `maxUnavailable: 0` means capacity never
drops. Rollback is a revert, applied as another rolling update. This is
the same mechanism the runner managers use.

Shutdown is the same sequence in reverse. The preStop hook disables the
check frontends, so readiness fails and the load balancer health check
drops the pod, waits for that to happen, then sends `SIGUSR1` to the
master process, which ends the process once connections are done.
`SIGTERM` to the master is a hard stop, so the hook has to run. The
termination grace period covers `hard-stop-after 30m`.

## Consequences

- Every config change goes through `pre` and `gstg` before `gprd`, with
  the rendered diff reviewed in the MR.
- A config that does not start never receives production traffic, because
  the startup probe fails on the first new pod and the rollout stalls
  there.
- The ApplicationSet's rolling sync is the only automatic sync, with
  automated sync off on the Applications. It syncs `gstg` and `pre`
  first and `gprd` after them. A merge is live in `gprd` within 1 to
  22 minutes.
- The rolling sync does not prune, and ArgoCD does not apply a change
  that only removes a field. An Application in the first step that
  remains out of sync for either reason blocks `gprd` until it is
  synced by hand.
- Removing a shard from argocd/apps does not delete its Application.
  That is a manual delete, and the ApplicationSet shows the removed
  Application as waiting until then.
- Every release mounts the lists, so every release has the Reloader
  annotation and a merge in `front-end-security` rolls all eight at
  once, about weekly. So does a chart bump. A rollout adds a quarter
  of the pods as surge, and a draining pod holds its CPU request for
  up to 30 minutes, so the node pools need room for that
  ([ADR 003](003_release_topology.md)).
- A draining pod is not scraped, and its admin socket closes on soft
  stop, so what it does in its last 30 minutes is not visible.
- A PodDisruptionBudget does not apply to a rolling update. It only
  limits evictions.
- Reloader is one more controller to run.
- A config that starts and misbehaves is rolled to every pod within
  one rollout. Nothing holds a small share of production on the new
  config for a while.

## Alternatives considered

### Argo Rollouts

[Argo Rollouts](https://argoproj.github.io/rollouts/) adds bake time
and metric checks. A `Rollout` replaces the Deployment in the chart,
with a canary strategy: a weight step (a few pods out of the release),
a pause, an analysis step that queries Prometheus for the new pods'
error rate and `haproxy_backend_status`, then promotion. The stable
and canary ReplicaSets both exist behind the same Service for the
duration, the canary share is a replica count, and an analysis failure
scales the canary to zero. Not adopted: it is one more controller and
a change of object kind in the chart. It is the next step if a change
needs bake time.

### kubectl rollout pause

Pause after the first new pods are up, read logs, resume. The direct
equivalent of the Chef workflow, with nothing to build. Depends on
someone timing the pause, stops the rollout at the count it had at that moment, and records nothing about what was checked.

### One zone first

The per-zone Deployments give three independent rollouts, so one zone's
Deployment can be synced first and the other two after. A third of
production is a wide first step, and the ordering has to be done by hand
or with sync waves each time.

### Two Deployments behind one Service

A permanent `canary` Deployment with its own values next to `stable`,
split by replica count. Promotion is copying the config across. Works
without a controller but doubles the values to maintain, and the canary
is permanent.

### Reload in place

A sidecar that watches the mounted files and sends `SIGUSR2` to the
HAProxy parent process, the equivalent of what Chef does after a
converge. Fast, and HAProxy leaves the old process running if the new config
does not parse. But it means a running pod's config no longer matches its
pod template, and a ConfigMap change applies to stable and canary pods
alike, so neither rollout mechanism above can be trusted to show what a
pod is running.

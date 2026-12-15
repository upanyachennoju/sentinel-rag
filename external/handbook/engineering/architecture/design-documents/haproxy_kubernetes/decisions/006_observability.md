---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 006: Observability'
description: "Metrics, logs, and cost attribution for HAProxy on Kubernetes."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management
- Observability: the `haproxy` service in the metrics catalog, the
  PodMonitor, the log format and the Cloud Logging sink
- Delivery: the `canary up` promotion check
- Cloud cost utilization: the `gl_service` and `gl_shard` labels and
  the feature category model for `haproxy`
- The consumers of the HAProxy BigQuery tables

## Context

### Metrics

The VMs are scraped through GCE service discovery in the
`prometheus-scrape-configs` service, which adds `type=frontend`,
`tier=lb`, `stage=main`, `shard=default`, `environment`, and `fqdn` from
GCE labels and rewrites the exporter's `proxy` label into `frontend` or
`backend` by metric name. The `frontend` service in the metrics catalog
and the dashboards select on those labels.

### Logs

HAProxy logs to the journal, rsyslog writes `/var/log/haproxy.log`,
fluentd tails it, parses each line into fields with a regex, and sends
it to Cloud Logging. A Cloud Logging sink from 2018, not in Terraform,
exports to the `haproxy_logs` dataset in BigQuery as sharded
`haproxy_YYYYMMDD` tables in `gstg` and `gprd`. The logs are in
BigQuery only, not in Elasticsearch. GKE workload logging is on. Pod
stdout is in Cloud Logging as `k8s_container`.

### Cost attribution

The VMs have the GCP label `gl_service=frontend`, and the billing export
attributes their cost to it. `frontend` is one of the largest cost lines
on GitLab.com, most of it network data transfer out through the
peerings. The
[cloud cost attribution design](/handbook/engineering/architecture/design-documents/cloud_cost_attribution/)
splits each `gl_service` further by feature category, from a usage
metric declared on the service in the metrics catalog, whose `type`
label maps to `gl_service`. The cost team asked for one `gl_service`
per release, so that HAProxy for `registry` is attributed with
`registry`.

## Decision

### Labels

The pods are their own service, `haproxy`, with one shard per release.
Their labels are `type=haproxy`, `tier=lb`, `stage=main`, and
`shard=<release>` (`main-http`, `main-ssh`, `main-kas`,
`main-internal-http`, `main-internal-kas`, `registry`, `pages`, `ci`).
The same values go on the pods as `gl_service=haproxy` and
`gl_shard=<release>`. `gl_shard` is new. The runner shards in the `ci`
environment have it already, and the pod label `shard` arrives in the
billing export as `k8s-label/shard` either way.

The `frontend` service of the VMs no longer exists in the metrics
catalog.

### Metrics

```mermaid
flowchart LR
  subgraph vm[VM]
    v1[HAProxy exporter]
  end
  subgraph pod[Pod]
    p1[HAProxy exporter]
    p2[agent sidecar]
  end
  v1 --> sd[GCE service discovery<br>type=frontend, shard=default<br>fqdn from GCE labels]
  p1 --> pm[PodMonitor<br>type=haproxy, shard=release<br>pod]
  p2 --> pm
  sd --> prom[Mimir]
  pm --> prom
  prom --> c1[metrics catalog]
  prom --> c2[dashboards]
  prom --> c3[release-tools canary check]
```

The PodMonitor puts the same labels on the pod series as the VM scrape
config puts on the VM series, `backend` and `frontend` included. The
one difference is the instance label: `pod` instead of `fqdn`. The
`haproxy` service in the metrics catalog has SLIs per shard, for the
HTTPS backends, ssh, kas, websockets, and the TCP backend of pages,
and tracks the Deployments, HPAs and node pools of the pods. Its
saturation points are CPU per pod, source ports towards the backend
servers, and the conntrack and ARP tables of the nodes.

The load balancer SLIs of the services behind HAProxy (api, git, web,
websockets, registry, pages, ci-runners) select `type="haproxy"` and
the shard.

The SLIs do not show an interruption in front of HAProxy, because
HAProxy cannot count connections that never arrive.

### Logs

```mermaid
flowchart LR
  subgraph vm[VM]
    v1[HAProxy] -->|syslog| v2[rsyslog<br>/var/log/haproxy.log]
    v2 --> v3[fluentd<br>regex parse]
  end
  subgraph pod[Pod]
    p1[HAProxy<br>JSON per request] -->|stdout| p2[GKE workload logging]
  end
  v3 --> cl[Cloud Logging]
  p2 --> cl
  cl -->|sink from 2018| t1[(haproxy_logs.haproxy_YYYYMMDD)]
  cl -->|sink in Terraform| t2[(haproxy_logs.stdout<br>partitioned, 30 day expiry)]
```

HAProxy writes one JSON object per request to stdout, with the fields
the fluentd regex extracts today plus the request timers, TLS details,
and the pod name. A Cloud Logging sink per environment, in Terraform,
writes them to a partitioned table in the `haproxy_logs` dataset, next
to the VM tables. The request logs are excluded from the Cloud Logging
bucket, so BigQuery is the one place they are stored. The logs are not
ingested into Elasticsearch, which matches the status quo, chosen
mainly for cost reasons. The TCP frontend of pages logs the SNI, which
is the only way to tell which site a connection was for.

### Cost attribution

GKE cost allocation writes node cost (vCPU, RAM, disk, by resource
request) to the billing export with the cluster, namespace, workload
name, and every pod label as `k8s-label/<key>`. The fleet's compute
cost is one `gl_service=haproxy` line, split per release by `gl_shard`.

Network egress is not among the SKUs cost allocation covers. The
feature category split of the whole `haproxy` line comes from a usage
metric declared on the `haproxy` service, as the cost attribution
design describes. The metric is bytes out per backend
(`haproxy_backend_bytes_out_total`), which both fleets emit. Which
backend maps to which feature category is worked out with the cost
team and is not part of this record.

## Consequences

### Labels

- The chart sets `type` and `gl_service`, the release's values set
  `shard` and `gl_shard`. The `gstg` pods change from `type=frontend`
  to `type=haproxy` when this rolls, and their series move from the
  `frontend` service to `haproxy`.
- Cost allocation data is in the detailed billing export only, from
  about three days after a label exists, with no backfill.

### Metrics

- Stats UI: `kubectl port-forward` to 7331 per pod, same UI, no
  credentials ([ADR 002](002_chart_and_images.md)). `kubectl exec` with
  `socat` and `show stat` replaces `ssh` to the node and `hatop`.
  Manual state changes through the socket are overwritten at the next
  agent check, as on the VMs.

### Logs

- The fluentd regex and the rsyslog step are gone. The `stdout` table
  has the fields under `jsonPayload`.
- BigQuery remains the only place to query HAProxy logs.

## Alternatives considered

### Keep the pods in `frontend`

The first plan: the pods take the VM label set, `type=frontend` and
`shard=default`, and both fleets are one service. Rejected because
`frontend` is a confusing name for a load balancer, and the migration
is the one chance to change it without renaming a running service. Also
the fleets could not be told apart in the catalog.

### One service per release

`gl_service` and `type` per release, `haproxy-main-http` and so on,
with a catalog entry each, as the cost team first asked. Rejected
because that is eight services, eight SLI sets, and eight dashboard
sets for one piece of software, and `shard` gives the cost team the
same split under one service.

### Ship logs through vector-agent to PubSub

The clusters run `vector-agent` with presets that route other
containers' logs to PubSub topics and on to Elasticsearch. Adding a
`haproxy` preset would put one line per gitlab.com request on that
path, which nothing there is sized for. Today's path is Cloud Logging
with a BigQuery sink, which pod stdout already feeds.

### Keep the fluentd parsing

A fluentd sidecar tailing a shared file and parsing with the existing
regex would preserve the BigQuery schema without touching the HAProxy
config. Rejected because the regex is fragile and hard to read, and
HAProxy can emit the fields itself. This is the chance to drop it. It
would also be one more container per pod.

## References

- [GKE cost allocation](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cost-allocations)

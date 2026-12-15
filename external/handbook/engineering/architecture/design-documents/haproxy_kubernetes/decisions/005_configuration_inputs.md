---
owning-stage: "~group::Networking & Incident Management"
title: 'HAProxy on Kubernetes ADR 005: Configuration inputs'
description: "Where certificates, deny lists, and the other files HAProxy reads come from on Kubernetes."
toc_hide: true
---

## Status

Implemented.

## Stakeholders

- Networking and Incident Management
- Security (SIRT, anti-abuse): the publish job in `front-end-security`
- Fleet Management: Vault paths and External Secrets

## Context

HAProxy depends on files besides the rendered config. On VMs, these
are:

- TLS certificates, issued through SSLMate with the key stored in
  Vault, where the Certificates Updater renews them.
- The Cloudflare origin-pull CA, a cookbook file.
- The deny lists from the `front-end-security` repository and the
  captcha list from the `recaptcha` repository.
- The Cloudflare IP ranges, fetched by URL.
- Per-incident deny rules and the URI blocklist, inline in chef-repo
  role JSON.

On the VMs, Chef refreshes the clones and the ranges every 30
minutes. The GKE clusters already run External Secrets against Vault
and cert-manager with DNS-01 challenges, which the pods can use
instead.

## Decision

Everything HAProxy reads from disk that is private or changes on its
own comes from Vault through External Secrets, mounted as files.
Everything else can be defined as chart values in argocd/apps.

```mermaid
graph TB
    fes["front-end-security repo<br/>deny lists, URI blocklist, captcha list"]
    cf["Cloudflare IP ranges"]
    ssl["SSLMate certificates"]
    vault["Vault KV"]
    eso["External Secrets<br/>refresh every 5 minutes"]
    secret["Secrets, mounted as files"]
    values["argocd/apps values"]
    pod["haproxy pod"]
    fes -->|"publish job"| vault
    cf -->|"daily check, then an MR"| values
    ssl -->|"Certificates Updater"| vault
    vault --> eso --> secret --> pod
    values --> pod
    classDef new fill:#c8e6c9,stroke:#2e7d32,color:#1b3d1f
    class pod new
```

- Lists: `front-end-security` has every list, with its review flow,
  including the captcha list and the per-incident deny rules, which
  moved there. A `publish` job on its default branch writes them to
  one Vault KV entry, and each release mounts them from there through
  an External Secret.
- Cloudflare ranges: one chart value, rendered into the list files the
  config reads and into `loadBalancerSourceRanges` on every Service,
  which a Secret cannot feed. A daily CI job in argocd/apps compares
  the value with the Cloudflare API and fails when they differ. The
  fix is an MR. The ranges change rarely and Cloudflare announces
  additions in advance.
- `loadBalancerSourceRanges` is the admission control on 22 and 8150.
  `expect-proxy` only determines whether to read a PROXY header. Only
  Cloudflare can connect to `main-http`, `main-ssh`, and `main-kas`.
- Origin-pull CA: a public CA, ships in the chart
  ([ADR 002](002_chart_and_images.md)).
- Certificates: the SSLMate certificates, read from Vault through an
  External Secret. None of the eight releases has a cert-manager
  certificate. Moving to cert-manager is a follow-up.

## Consequences

- One delivery mechanism for certificates, credentials, and lists. No
  extra sidecar images, no deploy tokens in the pods, no `.git`
  directories on disk.
- External Secrets refreshes the Secret every 5 minutes and Reloader
  then rolls every release, since every release mounts the lists
  ([ADR 008](008_rollouts.md)). A merge in `front-end-security` is on
  the pods within about ten minutes, against a 30 minute converge on
  the VMs. The geoblock bot merges about weekly.
- The list delivery is a prerequisite for a cutover. Until the publish
  job existed, the `gstg` pods served with empty lists: no deny list,
  no URI blocklist, and no captcha list.
- A pod starting needs only the Secrets, and no access to the ops git
  mirrors or cloudflare.com.

## Alternatives considered

### git-sync sidecars and an init container

git-sync sidecars for the two repositories and an init container
fetching the Cloudflare ranges by URL, the direct equivalent of what
Chef does. Rejected because it is two more images, deploy tokens in
the pods, and a startup dependency on hosts outside the cluster, for
the same files.

### cert-manager for the public names during the migration

Technically ready: cert-manager with DNS-01 is on the clusters and
every name is in a public zone. Rejected for the migration so that
both fleets present the same certificate while both are live, and the
TLS comparison between them has one variable.

### Lists as chart values

argocd/apps is a public repository, while `front-end-security` and
chef-repo are private. Rejected because putting the deny lists, the
captcha list, or the per-incident rules into values would publish
every blocked address, user agent, and path, make every change a
rolling deploy, and move the review out of the security team's
repository.

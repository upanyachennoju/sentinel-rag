---
title: "MFE Platform ADR 007: Marketplace as a static pull-model source in object storage"
description: "One GitLab-operated source for micro-frontends that have no module of their own: a repository whose reviewed lock files pin every version by digest, published as immutable per-version objects that instances pull, with the controls that write access to that storage requires. A module that carries its UI serves it itself (ADR 003)."
creation-date: "2026-11-12"
authors: ["@xanf"]
toc_hide: true
---

## Context

ADR 003 defines the source protocol (`/-/mfe/index.json`, one sidecar manifest per
application version, content-addressed files) and assumes that an operator configures
and trusts each source. That is the normal case: **a module that carries a micro-frontend
is its own source**. It builds, serves and releases the frontend with the module, an operator configures the
module as a source in the monolith today (discovery of deployed modules is future work),
and nothing in this document applies to it. Any
module can do this, whatever it is built with; ADR 010 names the tooling.

The marketplace exists for the other case: **micro-frontends that have no module of their
own**. Slices of the monolith's frontend that move out of it keep no service behind them,
and some applications' only artifact is the frontend. For those, GitLab.com needs one
shared place from which released micro-frontends are listed, pinned, retained and rolled
back without a release of the monolith. This document calls the team that owns such an
application its **producer**. A module-carried micro-frontend is not a marketplace
producer and does not appear in the marketplace.

A shared, GitLab-operated source changes ADR 003's trust premise. The bytes it serves
run same-origin in the browser of every user of every consuming instance, so whoever can
write to it holds a deploy right over all of GitLab's frontend. The design question is
therefore less "where do we host static files" than "who can change what is served, and
how do we know".

### Constraints

- The source must be static and cacheable: an instance reads an index and a manifest, and
  streams files through its own origin (ADR 003 §3). No request-time service.
- A published version must be immutable: once an instance has resolved a version to a
  digest, the bytes behind it never change.
- Reusable packages and the tooling around them live in `gitlab-org/frontend/toolkit`
  under that group's rules (ADR 004): protected `main`, signed commits, and an approval
  policy that requires Maintainer review on every merge request and that a project
  cannot turn off.
- A producer team must be able to release without asking the platform team to deploy,
  and the platform team must be able to stop a release without touching the producer.
- Object storage on GitLab's infrastructure is provisioned by Infrastructure through
  configuration management; GitLab Pages is available to the project immediately.

## Decisions

### 1. The marketplace is a repository, not a service

The marketplace repository in `gitlab-org/frontend/toolkit` holds:

- `apps/<app>.yaml`, one per application: `name`, `owners`, `upstream` (the producer
  project, `kind: release-asset`, the tag-to-version pattern, the asset name), `channel`,
  `default`, `exclude`, `placement` and, read by the Pages backend only, `retention`. A
  JSON schema validates it.
- `locks/<app>.json`, one per application, **append-only**: every released version with
  the sha256 of its zip and of its sidecar manifest, the Release it came from and when it
  was locked. A version leaves the index through a `yanked` mark, never by rewriting or
  deleting an entry; its objects stay in storage.
- A pipeline that publishes from the locks (decision 4).

Everything an instance can observe is derived from reviewed files on `main`. There is
no database and no request-time code.

### 2. Producers release in their own projects; the marketplace pulls

A producer runs `mfe-scripts release` on a tag in its own repository. It validates the
build, zips `dist/` deterministically (sorted entries, fixed timestamps and modes, no
source maps, no build statistics), uploads the zip to the project's generic package
registry as `<app>-<version>.zip`, and creates a Release whose `gitlab-mfe-dist` asset
link points at it. The version is derived from the tag through the pattern declared in
`apps/<app>.yaml` and must equal the package's own version, or the job fails.

A scheduled `discover` job in the marketplace lists each producer's Releases, validates
every new version against the contract, and opens a **lock merge request** per
application that adds the new entries. The schedule runs **every hour**, and a
Maintainer can start the job by hand from the pipeline UI for an urgent release, as with
any pipeline; the interval starts on the safe side and is shortened once the flow has
run for a while. End to end, a version is live on GitLab.com after the discovery delay
plus the review of its lock MR. Producers have no write access, no trigger token
and no job-token allowlist into the marketplace: the only thing they can do is publish a
Release in their own project, and the only thing the marketplace does with it is propose
it for review. v1 supports public producers only; `upstream.auth` is rejected, and a
private producer is a later decision.

### 3. Lock merge requests are reviewed by the platform team and are creation-only

The marketplace stays inside the toolkit group's approval policy unchanged: one
Maintainer or Owner approves every merge request, approvals reset on new commits, and
the policy also blocks every push to a protected branch that is not a branch creation.
Lock branches are protected (decision 6), so **a lock MR's branch is created once and
never pushed again**. `discover` creates `lock/<app>/<main8>-<sha8>`
from `main` with a single commit; a newer release opens a new MR on a new branch and the
bot closes the one it supersedes; a version whose lock MR a Maintainer closed unmerged
is not proposed again, and shipping it after all is the ordinary MR flow: reopen that
MR, review, merge; merges use merge commits. Ordinary feature branches are not protected,
so people push them to the project and revise them in review as usual; only `main` and
`lock/*` are under the policy's push rules.

The producer team is asked to review its own lock file through an optional CODEOWNERS
section, but the approval that counts is the platform team's. Producer self-approval with
bot auto-merge is a later settings change, once the controls below have run for a while.

### 4. Publishing: immutable per-version objects, one switchable index

The publishing step runs on `main` after a lock MR merges, and only there. For every
locked version that is not yet published it downloads the zip from the producer's
registry, checks both digests, refuses an entry whose artifact URL is not under its own
upstream project (`lock_artifact_host`), unpacks it to `/-/mfe/<app>/<version>/`, validates
the result with `mfe-scripts validate --strict`, and writes it to the storage backend.
Then it writes a new `/-/mfe/index.json` (schema 1, every non-yanked version and the
default) and switches to it in one write.

**The primary backend is object storage** (a bucket on GitLab's infrastructure, served
read-only over HTTPS, optionally through a CDN):

- Version prefixes are written with a **conditional create** (`if-generation-match: 0`
  on GCS, `If-None-Match: *` on S3), so an existing version can never be overwritten, by
  the pipeline or by anyone holding its credential. Immutability is a property of the
  storage, not only of the review.
- Only new versions are uploaded. Nothing is rebuilt or re-sent on a release, and there
  is no site-wide size limit to manage; retention is a matter of what the index lists, not
  of what storage holds. Objects of yanked versions stay. Garbage collection is
  **explicitly deferred**: a version is a few megabytes, so the bucket grows by well under
  a gigabyte per year, and a deletion policy can be decided when there is something worth
  deleting.
- Per-object headers: versioned files are `cache-control: public, max-age=31536000,
  immutable` (one year); `index.json` and the sidecar manifests are `no-cache`, so a new
  default or a yank reaches instances on their next request. CORS allows `GET` and `HEAD` from any
  origin.
- Merge request previews are **not** written to the bucket. A bucket preview would need a
  write credential in a merge request pipeline, which controls 7, 9 and 10 rule out.
  Previews deploy to Pages (below), which a merge request pipeline can do with its job
  token alone, and are validated by the same validator instances use.

**GitLab Pages is the transitional backend.** It needs no provisioning and is used until
the bucket exists, and it stays the preview target afterwards. It has three
drawbacks, which are the reason it is transitional and not the target:

- **Whole-site rebuilds.** The publisher rebuilds the entire site from the locks on every
  run, instead of uploading only new versions.
- **A fixed 10-minute cache.** Pages sets `cache-control: max-age=600` on every file and
  allows no per-object headers. A new default or a yank can take up to 10 minutes to reach
  instances, and versioned files cannot be cached as immutable.
- **A 1 GB site limit.** `apps/<app>.yaml` therefore carries a `retention { keep, pin }`
  field that bounds how many versions the site holds.

Which backend a run publishes to is a committed setting, not a pipeline variable.

### 5. Trust statement

Anyone who can write to the marketplace's storage can execute JavaScript in the GitLab
origin of every consuming instance. On GitLab, that right is wider than "can merge to
`main`": a job that holds the storage credential deploys from whichever ref runs it with
that ref's own CI file, so everyone whose pipeline can obtain that credential is a
potential deployer: whoever can deploy to the protected environments that hold it, create
a tag, run a fork MR's pipeline in the project, or start a pipeline with variables of
their choosing, and the Maintainers of every project whose CI the marketplace includes.

The `clients` and `requires` declarations of the mount contract are hygiene, not a
sandbox. The marketplace's security therefore rests on the controls in decision 6, and
on the fact that they are asserted every day rather than assumed.

### 6. Required controls

1. **Branch and tag protection chosen for effective rights.** `main`: push no one, merge
   Maintainers, no force push. `lock/*`: push the lock bot and Maintainers, no force push.
   A protected tag `*` (create: Maintainers) closes the tag path. Other branches are not
   protected: a branch pipeline there runs without any protected variable, and the
   publishing credentials are reachable only through the protected environments
   (control 7), so pushing a branch grants no deploy right. Rights combine over every
   matching rule, so the audit computes the *effective* rights per sample ref rather than
   reading rules one by one, and fails on any rule that grants push to `main`.
2. **Pipeline variables require a role nobody holds** (`no_one_allowed`), so no run can
   inject `NODE_OPTIONS`, registry settings or marketplace configuration into a job.
3. **No trigger tokens, fixed pipeline sources per job.** `discover` runs only for its own
   named schedule or for a manual web run, with no variables; the publisher runs only for
   a push to the default branch; previews only for merge request pipelines.
4. **Committed configuration only in CI.** Environment overrides of the API URL, the
   release channel and the storage target are ignored in CI; jobs clear `NODE_OPTIONS`
   first.
5. **Lock entries point at their upstream** (`lock_artifact_host`); a merged lock cannot
   fetch from another host.
6. **Approvals**: the group policy plus project settings that forbid approval by the author
   or by committers and reset approvals on push, so they hold even if the policy is ever
   unlinked. CODEOWNERS give every path to the platform team.
7. **Credentials are deploy credentials.** The storage credential, the lock bot's and the
   audit bot's tokens are masked, hidden, protected and **scoped to a protected
   environment** that only their own job declares, so no other job on any branch receives
   them. The storage credential may create objects and switch the index; it may not
   overwrite or delete versioned objects (bucket policy), so even its holder cannot change
   a published version. Every Maintainer, inherited ones included, could deploy to those
   environments, so a Maintainer who copies a credential out of a job keeps a deploy right
   after their access ends. Rotation is therefore tied to **state, not to someone
   remembering**: `ops-audit` records the set of Maintainers at the last rotation, and
   when any of them has since been removed from the project, blocked or deactivated, or
   when any control below fails, the credentials are treated as burned and rotated,
   whatever the reason the access ended. The two bot tokens also have a maximum age and
   are rotated on a fixed schedule as a backstop. A rotation includes a review of the
   leaver's recent audit events in the project (settings, protected-branch rules,
   variables, merged lock MRs), because rotating does not undo a change that already
   landed. For the storage credential the preferred form is **no long-lived credential at
   all**: CI ID tokens with workload identity federation, bound to the protected ref and
   the environment, which is raised with Infrastructure when the bucket is provisioned.
8. **The lock digest check before every publish** (decision 4).
9. **Fork MR pipelines run in the fork**, never in the marketplace project.
10. **Merge request pipelines never receive protected variables.**
11. **A daily `ops-audit`** asserts every control above through read-only API calls with
    the audit token, plus the bucket's own policy, which is split by object path: public
    read everywhere; under the version prefixes `/-/mfe/<app>/<version>/` the publisher's
    credential may create objects and may neither overwrite nor delete them; on the index
    object `/-/mfe/index.json`, and on it alone, the same credential may overwrite (on GCS
    the delete permission conditioned on that one object name); no principal may delete a
    versioned object. The audit asserts exactly that rule, and fails loudly. It is delimited against GitLab's
    compliance center: where a native compliance framework control exists for a setting
    (approval rules, for example), the framework covers it and reports it in the status
    report; `ops-audit` keeps only the checks that have no native equivalent, such as the
    effective branch and tag rights across overlapping rules, the bucket policy, the
    SHA-pinned includes and the rotation state of control 7. It reports its own result
    into the compliance center through an external control, so auditors have one place
    to look, and it runs as a daily job so that it can fail loudly and trigger rotation,
    which a status report cannot. Under the group policy a
    protected-branch rule can neither be deleted nor have its push rights changed, so the
    one form of branch-rule drift that remains is an *added* rule that grants push; the
    effective-rights check catches it, and removing it requires the group's Owners to
    lift the policy briefly. Project settings such as the pipeline-variable role, fork
    pipelines, protected variables and the pinned includes can still be loosened by any
    Maintainer, which is why the audit is daily.
12. **Included CI is pinned by commit SHA.** The toolkit's `ci/base.yml` and the
    `mfe-scripts` CI template are included at a 40-hex `ref`; a bump is a reviewed MR.
    Moving a tag in either project cannot change what the publisher runs.

## Alternatives considered

- **A registry service** (an application with a database and an API). Rejected: a service to
  operate, authenticate and scale, for data that changes a few times a day and whose
  integrity is best expressed as a reviewed, append-only file plus immutable objects.
- **Producers upload to the storage themselves** (a trigger token or a shared credential,
  as in the earlier registry experiment). Rejected: every producer's CI becomes a
  deployer of every instance's frontend, with no review in between.
- **GitLab Pages as the permanent backend.** Rejected as the target: whole-site rebuilds, a
  1 GB ceiling that forces retention policy into the data model, and a fixed 10-minute
  cache with no per-object headers. Kept as the transitional and preview backend because it
  needs no provisioning.
- **One shared lock file for all applications.** Rejected: CODEOWNERS and review scope are
  per file, and concurrent lock MRs would conflict.
- **Scoping the group approval policy to `main` so the bot can update a lock branch.**
  Not taken: it is an exception to the group rules, and creation-only lock MRs reach the
  same outcome with one more MR per release.
- **A separate group with code-owner approval and bot auto-merge.** Rejected for v1: it
  gives up the group guardrails; the settings that would enable it later are kept
  reachable.
- **Pulling LabBench modules into the marketplace.** Rejected for v1: a module's API is
  served next to its UI, so its application would call the marketplace for data. Modules
  stay sources in their own right.

## Consequences

- The group approval policy that decisions 3 and 6 rely on is defined in
  `toolkit/security-policies` but is not linked to the group yet; until the group's
  Owners link it, the creation-only property of lock branches rests on the `lock/*`
  rule alone and the daily audit reports the policy as missing.

- An application team ships a frontend to GitLab.com by publishing a Release; the
  platform team's review of one lock MR is the gate, and no monolith release is involved.
- Rollback has independent levers: the per-instance override (ADR 008), the default in
  `apps/<app>.yaml`, a `yanked` mark in the lock file, and the consuming feature flag.
  None of them deletes bytes, so a rollback is itself reversible.
- The bucket must be provisioned through Infrastructure before the marketplace can
  publish to its target; until then it publishes to Pages with the transitional limits
  above.
- Lock branches accumulate, one per lock MR, because a protected branch is never deleted
  on merge; they are small and harmless. Whether and when to delete old ones (after a
  year, say) is **explicitly deferred**, together with storage garbage collection.
- The bytes an instance streams are not compared with the digests at request time; that
  remains as in ADR 003 §9. Per-file subresource integrity derived from the verified
  sidecar is the next step.
- Mirroring every locked zip into the marketplace's own registry, so that a producer
  deleting a package cannot break a republish, is unnecessary once objects are immutable
  in the bucket; under the Pages backend the publisher recovers a vanished artifact from
  the live site.

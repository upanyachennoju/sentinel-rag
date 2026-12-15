---
title: "Duo Agent Platform ADR 013: Multi surface DAP sessions"
status: proposed
creation-date: "2026-10-07"
authors: [ "@mikolaj_wawrzyniak" ]
coach: [ ]
approvers: [ ]
owning-stage: "~devops::agent foundations"
participating-stages: []
toc_hide: true
description: "Architecture decision record for teleporting Duo Agent Platform sessions between compatible surfaces, comparing capsule storage options."
---

{{< engineering/design-document-header >}}

## Summary

This blueprint outlines a design of multi surface DAP sessions.

## Challenges

At the current moment a DAP session is locked to an origin surface.
For example a session started via Duo CLI can't be teleported up to a CI runner surface,
or vice versa a session that was triggered with @-mention on a work item and run on the CI runner surface,
can not be continued via Duo CLI even if it's owner would like to make any follow up amendments.

## Goals

Enable teleportation of sessions between compatible surfaces:

1. Teleportation from Duo CLI to CI runners
1. Teleportation from IDE Chat to CI runners
1. Teleportation from CI runners to Duo CLI
1. Teleportation from CI runners to IDE Chat

Surfaces are considered compatible when they offer access to the same level of
resources including: a file system and a shell. In that understanding Agentic Chat in web
and CI runner are **NOT** considered to be compatible, because one offers a shell access while other does not.

Teleported session should retain enough context to assure that agent can pick up work within a new surface without much overhead,
and with low risk of hallucination

## Product decisions

The implementation below turns on a handful of product answers. They are collected here so that
readers who do not need the technical detail can find and answer them in one place. Until they are
answered the document works under the assumption in the third column, and each question names the section
where its consequence is worked through. The Decision column records the answer once it is given, with a
link to the reviewer who gave it.

| # | Question | Decision | Assumed in this document | Why it matters |
| --- | --- | --- | --- | --- |
| 1 | **Multi-leg teleportation.** Is a session expected to move more than once — CLI → CI → CLI, CI → CI, a second machine — and should a user be able to go back to an earlier leg or to a forked checkpoint? | Yes, a session should be able to move multiple times | Yes — multi-leg is in scope (the user story alone is three legs). Returning to an earlier leg or a forked checkpoint is desirable, not required | Decides whether capsules must compose. One hand-off is easy in every design; a chain is native to hidden refs and needs cumulative capsules or client-side replay in the blob-based ones. Worked through in "Sessions with multiple legs" and the decision table in "Decision" |
| 2 | **Who may read a leg's capsule.** Must a capsule be visible only to the session owner (and auditors), as sessions are today, or is visibility to everyone who can read the repository acceptable? | Owner | Undecided. Both stores are analysed; the hidden-refs analysis assumes repository-reader visibility would be accepted | A capsule contains unpushed source and a dirty worktree. Owner-only rules out storing capsules in the repository (hidden refs); repository-reader visibility is what `refs/merge-requests/*` already has. Worked through in "Option: hidden refs" and the decision table in "Decision" |
| 3 | **Projectless teleportation.** Must sessions attached to a group or to no container be teleportable? | **Not required** — @aying-gl [1](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3888084612), @bastirehm [2](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3893543436) | Not required — CI legs need a project today | Only CLI ↔ IDE is affected today (CI legs require a project). A _YES_ would rule out every project-scoped store; since the answer is no, the document assumes a project throughout |
| 4 | **Teleportation stays within one flow.** A session runs one flow configuration (`developer/1.0.0`, `fix_pipeline/1.0.0`, …) and teleportation moves that session between surfaces; it does not convert a `developer` session into a `fix_pipeline` one or vice versa. Is that the intended scope? | Yes, a session stays attached to a flow | Yes — a session keeps its flow; cross-flow hand-off is out of scope | Keeps the mechanism a pure move: same conversation, same flow, new surface. Cross-flow hand-off would be a different feature — a new session seeded from another's output — and is out of scope unless product wants it. Worked through in "Eligibility" |
| 5 | **Only resumable flows teleport.** Teleportation is limited to flows whose configuration declares `environment: chat` or `chat-partial`, because only those can take human input again after a leg ends. Is that acceptable, and which flows does it exclude today? | Yes, only resumable flows are eligible | Yes — `chat` and `chat-partial` flows only | Ambient flows finish and cannot be resumed on any surface, so there is nothing to teleport to. The check needs a flow-level fact Rails does not persist yet. Worked through in "Eligibility" and "Orthogonal: `environment` names two different things" |
| 6 | **Push access as a prerequisite.** May teleportation require the user to have push access to the project (Developer)? | **Yes, acceptable** — @bastirehm [1](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3893564134); flow execution is already Developer-gated. @aying-gl [2](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3888091670) suggests this is subsumed by question 2 | Acceptable — a teleported session ends up pushing branches anyway, so Developer access is assumed | True for hidden refs, since encapsulation is a push; not for the blob-based stores. Users who cannot push a branch cannot teleport. Worked through in the decision table in "Decision" |
| 7 | **What happens to the origin's uncommitted work on hand-off.** After `/teleport`, does the user's local checkout keep its uncommitted changes, have them stashed, or have them committed? | _Pending_ | Left in place (prototype behaviour); restore backs the local state up and overwrites it | Changes what the user sees locally after handing off, and whether the return trip collides with the same content. Worked through in "Sessions with multiple legs" |
| 8 | **Headless encapsulation by default.** Should a CI leg always encapsulate everything it leaves behind — including on failure, including files that may contain secrets — with no selector? | _Pending_ | Yes — everything non-ignored, on success and on failure, best-effort; the secrets exposure is flagged, not solved | Maximises what the next surface receives, at the cost of encapsulating build output and secrets. Interactive surfaces get a per-file selector; CI cannot prompt. Worked through in "Surfaces" |
| 9 | **How many legs are kept.** Only the newest, or every leg until the session expires (30 days)? | All capsules are kept until expiration time | All legs until the session expires (30 days) — bespoke keeps every capsule until TTL, hidden refs keep every leg by ancestry | Only-newest is cheapest but forecloses going back to an earlier leg or matching a forked checkpoint (question 1). Worked through in "Sessions with multiple legs" and "Option: hidden refs" |
| 10 | **Do capsules survive a project export/import (or a fork)?** A session's checkpoints do not: they are not part of the import/export relation tree, so a copied project starts with no conversation history. Should the worktree state that belongs to those checkpoints behave the same way? | **No** — @aying-gl [1](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3888094280), @viktomas [2](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3856675817), @pmartinsgl [3](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3837532591) | No — capsules follow checkpoints and do not travel. This is already the default for both stores and needs no new mechanism; it only has to not be broken (see "Option: hidden refs") | Capsules and checkpoints are two halves of one session. If they diverge, a copied project can hold a capsule whose conversation is gone — unrestorable, but still carrying the origin's unpushed source. Exports are downloadable by Maintainers/Owners and are routinely attached to support tickets, so this is a disclosure question as much as a correctness one. Worked through in "Option: hidden refs" |

## User story

As a user I want to design a brand new e-commerce platform. I want to start within an interactive mode
for a quick turnaround collaboration on a high level design. I want to discuss my idea and requirements with an agent, and then record them
in a form of a design document. Once an alignment between myself and the agent is reached,
I want to offload effort heavy part of the process into a cloud (CI) surface, so I can shift my focus to other tasks
while DAP agents will continue work following the established design. Once they have finished their work, I am going to
review their product, then I want to polish all misalignments or resulting follow-ups again using the interactive mode for
quick turnaround

### Sequence diagram

How the user story translates into interactions between the systems. The diagram is deliberately
store-agnostic: **store capsule** and **load capsule** stand for whichever mechanism is chosen —
an upload and download of a tar, or a `git push`/`git fetch` of a session ref plus a leg registration.
Everything else is the same either way.

```mermaid
sequenceDiagram
    actor usr as User
    participant dcl as Duo CLI
    participant dws as Duo Workflow Service
    participant glr as GitLab Rails
    participant ci as CI Runner

    Note over usr,ci: Leg 1 — interactive, on the user's machine

    usr ->>+ dcl: "design an e-commerce platform,<br>start with a design document"
    dcl ->> glr: create session
    glr -->> dcl: session 123
    dcl ->> dcl: record baseline<br>(what this machine had before the session)
    dcl ->>+ dws: start session 123
    dws -->> dcl: work, then "design is ready at adr_001.md"
    dws ->>- glr: checkpoints
    dcl ->>- usr: "design is ready at adr_001.md"

    Note over usr,ci: Teleport to CI

    usr ->>+ dcl: /teleport now implement the design
    dcl -->> usr: which changes should travel?
    usr ->> dcl: confirm selection
    dcl ->> dcl: capsule everything produced since the baseline<br>(commits + uncommitted work + manifest)
    dcl ->> glr: store capsule (session 123, thread_ts)
    dcl ->>- glr: resume session 123

    Note over usr,ci: Leg 2 — headless, on a CI runner

    glr ->>+ ci: start workload (session 123)
    ci ->> ci: record baseline
    ci ->> glr: load latest capsule
    glr -->> ci: capsule
    ci ->> ci: restore: recreate branches,<br>check out encapsulated HEAD, reapply uncommitted work
    ci ->>+ dws: resume session 123
    dws -->> ci: work, then "implemented the design"
    dws ->>- glr: checkpoints
    ci ->> ci: capsule everything produced since the baseline<br>(no selector, also when the flow failed)
    ci ->> glr: store capsule (session 123, thread_ts)
    ci ->>- glr: workload completed

    Note over usr,ci: Leg 3 — back to the user's machine

    usr ->> dcl: /sessions
    dcl ->> glr: list sessions and their capsules
    glr -->> dcl: session 123, last ran on CI
    usr ->> dcl: resume session 123
    dcl ->> dcl: record baseline
    dcl ->> glr: load latest capsule
    glr -->> dcl: capsule
    dcl -->> usr: "Restoring moves HEAD and overwrites local changes.<br>A backup is kept and can be restored."
    alt user accepts
        usr ->> dcl: yes
        dcl ->> dcl: back up local state, then restore
        dcl ->>+ dws: resume session 123<br>"add a payment gateway"
        dws -->> dcl: work, then "done"
        dws ->>- glr: checkpoints
    else user declines
        usr ->> dcl: no
        dcl -->> usr: local checkout untouched
    end
```

## Implementation

### Terminology

The terms below are used throughout the rest of the document with the fixed meanings given here.

| Term | Meaning |
| --- | --- |
| **Session** | One DAP conversation with its checkpoint history. Persisted in Rails as an `Ai::DuoWorkflows::Workflow` record; "session" and "workflow" refer to the same thing, the former from the user's view, the latter from Rails'. A session outlives any single run of it |
| **Surface** | The environment a session runs on: Duo CLI, IDE chat, a CI runner, web chat. Two surfaces are **compatible** when they offer the same resources — a file system and a shell — which is what makes moving between them meaningful |
| **Leg** | One run of a session on one surface, from the moment it picks the session up to the moment it hands it off (or stops). A session is an ordered sequence of legs; the user story alone is three: CLI → CI → CLI. A leg starts by recording a **baseline** and ends by producing at most one **capsule** |
| **Teleportation** | Moving a session from one surface to another so the agent can continue there: the capsule produced at the end of one leg is restored at the start of the next. |
| **Baseline** | The snapshot of local git state taken when a session becomes active on a machine — which branches existed and where they pointed. It defines the boundary "before this session here", so encapsulation captures what the session produced without knowing which refs the agent touched, and a receiving machine's own work is excluded. Recorded locally under `refs/duo-session-local/<id>/…`, GC-protected. It must survive the whole session — see "What the baseline scopes" |
| **Boundary** | The point in a session at which a capsule is cut: the leg's end, tied to a checkpoint via `thread_ts`. A boundary is considered _stable_ when a session is waiting for a human input to continue (either approval, or simply a current assignment has been completed). |
| **Capsule** | Everything the session has produced up to a leg's end (cumulative), in a form another surface can restore: commits made since the baseline, the uncommitted (dirty) worktree, and a manifest. Its physical form is a tar of `git bundle` + patch + `manifest.json`. |
| **Manifest** | The metadata that makes a capsule restorable without guessing: schema version, session id, `thread_ts`, which ref is HEAD, which other branches are included, what the uncommitted changes apply to, and the baseline the capsule was cut against (serving only an informative role for sake of debugging, each surface must record its own baseline) |
| **Restore** | Reconstructing a capsule on the receiving surface: fetching its commits, recreating its branches, moving HEAD and reproducing the dirty worktree. |
| **Checkpoint / `thread_ts`** | DWS's persisted conversation state, one row per step, retained 30 days. `thread_ts` is the time-ordered id of a checkpoint; a capsule records the `thread_ts` it was cut at so the worktree and the conversation can be matched |
| **Hidden ref** | A git ref outside `refs/heads/*` and `refs/tags/*`, so it is not a branch or tag and never appears in the UI, but lives in the repository and is fetchable. GitLab already uses `refs/merge-requests/*`, `refs/pipelines/*`, `refs/keep-around/*`, `refs/workloads/*`. A rejected storage option keeps capsules under `refs/duo-session/<id>` |
| **Leg commit** | In the hidden-ref layout, the synthetic commit that **is** a capsule: parents = HEAD, the branches the leg produced and the previous leg commit; tree = the dirty worktree; message = the manifest. Bookkeeping only, never checked out or merged |
| **Flow `environment`** vs **`Workflow#environment`** | Two related concepts with identical name, but a different role. The flow's environment (`chat`, `chat-partial`, `ambient`) is declared in the flow config DWS loads and drives behaviour. `Ai::DuoWorkflows::Workflow#environment` is a Rails enum recording the originating surface. See "Orthogonal: `environment` names two different things" |

### Affected components

#### Rails

##### Role

Rails is the place a leg leaves its capsule and the next leg picks it up. Encapsulating and restoring
happen on the surfaces; Rails only has to make sure that whatever one surface stored, any other
compatible surface can find and fetch, for as long as the session can still be resumed. Alongside the
capsule itself Rails keeps the little metadata that makes that possible — which session, which
checkpoint (`thread_ts`), which capsule is the newest — and enforces who may store and read.

##### Requirements

In plain terms, the store Rails provides has to satisfy the following:

1. **Any surface can save and load.** A laptop CLI, an IDE and a CI runner must all be able to write
   **and** read a capsule with the credentials they already hold, through one mechanism, so that every
   direction (CLI → CI, CI → CLI, CI → CI, CLI → CLI) works the same way.
1. **Only the right people can read.** Sessions are visible to their owner and to auditing roles
   today; a capsule contains unpushed source code and must not be more visible than the session it
   belongs to.
1. **Only the session owner can write.** A capsule is restored onto a machine where an agent then might
   run shell commands, so whoever can store one can influence what the next leg executes. The only
   party allowed to store a capsule for a session is that session's owner — or a CI service account
   acting on the owner's behalf, resolved to the owner and verified as such.
1. **Big files must not go through the web process.** Capsules can be tens of megabytes; upload and
   download have to bypass Puma the way every other GitLab file type does.
1. **Capsules live as long as the session and then go away.** Checkpoints are kept for 30 days; a
   capsule is useless once they are gone and must be removed reliably, including when the session or
   the project is deleted.
1. **Many legs per session.** Restoring the newest capsule must not require fetching older ones
   first, and "the newest" must be unambiguous.
1. **Two surfaces writing at once must be noticed**, not silently produce two "latest".
1. **Rails should not need to understand the capsule.** Its internal layout is a client concern and
   should change without a Rails release.
1. **Operators get what they expect from GitLab data:** Geo replication, backups, storage accounting,
   and — where possible — the same secret scanning that protects pushes.

##### Eligibility

Two constraints define which sessions can teleport (product decisions 4 and 5). First, teleportation
never changes the flow: a session runs one flow configuration, recorded on the workflow row as
`workflow_definition`, and every leg resumes that same flow on the new surface — there is no
`developer` → `fix_pipeline` conversion, and nothing in the design needs one. Second, the resumability
restriction derived in the DWS section (below): only sessions whose flow can take human input again
(`environment: chat` or `chat-partial`) are eligible.

Rather than being left to clients, the second constraint is enforced at the API boundary for capsule upload.
This keeps unusable capsules out of storage and makes the constraint discoverable by any
client without it having to model resumability itself.

**The prototype does not implement this**, deliberately: the only field available to check against
does not describe the flow, so any gate built on it today would be enforcement in appearance only.
That is an orthogonal problem, recorded in the next section, and fixing it properly matters for
productionalization rather than for proving the core mechanism.

Duo Workflow Service will expose eligibility endpoint for clients and Rails to use, see https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/2861

###### Orthogonal: `environment` names two different things

Two unrelated concepts share the name, and the eligibility check above would read the
wrong one:

- **The flow's `environment`**, declared in the flow config DWS loads (`chat`, `chat-partial`,
  `ambient`). DWS drives real behavior off it: components declare `supported_environments`, the
  human-input component picks its chat variant on it, and MCP auto-injection is scoped to
  `chat`/`chat-partial`. This is the value the DWS section below is about.
- **`Ai::DuoWorkflows::Workflow#environment`**, a Rails enum (`ide`, `web`, `chat`, `chat_partial`,
  `ambient`, `external`) recording the originating surface.

The Rails column has three writers, and none of them reads the flow config:

| Writer | Value |
| --- | --- |
| REST create | passed straight through from the client, which asserts it |
| `CreateAndStartWorkflowService` | the `environment` hardcoded in Rails' own `Ai::Catalog::FoundationalFlow` definition files (`developer/v1` declares `web`; the attribute defaults to `ambient`) |
| `Ai::Catalog::ExecuteWorkflowService` | the constant `WORKFLOW_ENVIRONMENT = 'web'` |

###### Risk: capsules and checkpoints can drift apart (partially addressed by the DWS leg signal)

Nothing ties a capsule to the checkpoint the session is actually at. A session therefore has two
independent tips: the checkpoint tip, which advances server-side whenever the session runs on any
surface, and the capsule boundary, which moves only when a client chooses to encapsulate. Encapsulation is
client-initiated and optional, so the newest capsule can describe a boundary the conversation has
already moved past.

Consider the following scenario:

1. A user starts a session in CI.
1. The CI leg finishes and uploads a capsule, `P1`, cut at checkpoint `C1`.
1. The user restores the session on their laptop and continues the conversation, so the checkpoint
   tip advances to `C2`. That leg ends without encapsulation.
1. On a second machine, the user restores the same session again. The newest capsule is still `P1`,
   while the checkpoint tip is at `C2`.

The user on the second machine is the one harmed: the restore succeeds silently and reconstructs a
worktree from the `C1` boundary, while the agent resumes the conversation from `C2`. The files on
disk are older than the history the agent believes it is continuing, and nothing on either side says
so.

The laptop leg did nothing wrong. Encapsulation is opt-in, and ending a leg without encapsulation is the
default, so any leg that does not explicitly capsule leaves the two tips further apart.

If DAP becomes multiplayer the divergence gets sharper: it lands on a second person rather than the
same user's second machine, and they have no way to know the first person moved the session forward
locally without encapsulation. Sessions are owner-scoped today (`for_user_with_id!`), so this variant is
prospective rather than currently reachable.

The capsule record carries a `thread_ts` recording the checkpoint a capsule was cut at, but it is not
a consistency guarantee. The prototype's client resolves it best-effort — a dedicated "latest
checkpoint" query that is allowed to fail, and the field is optional server-side. Upon productionalization Rails must record it,
never derive it — the server has the least insight into when a leg ended. DWS will signal leg-completion
([`gitlab-org&23540`](https://gitlab.com/groups/gitlab-org/-/work_items/23540), consumed by the client
in [`gitlab-org&23543`](https://gitlab.com/groups/gitlab-org/-/work_items/23543). The signal to the executor will carry the final
checkpoint's `thread_ts`, so the stamp is a value DWS vouches for rather than one the client infers. Even then it only describes
what was true at encapsulation time; nothing stops the checkpoint from advancing afterwards, which is why
the `latest` read (hidden refs: `GET …/legs/latest`) reports whether the newest checkpoint is past the
capsule's `thread_ts`.

Finally it will be necessary to introduce a locking mechanism to prevent concurrent legs execution, which could corrupt capsule.

##### Storage options

Three places can hold a capsule and satisfy the first requirement — every surface can both write and
read them:

| Option | Selected | Where the capsule lives | In one sentence |
| --- | --- | --- | --- |
| Bespoke capsule store | Yes | a new table plus a new object-storage location owned by this feature | Rails stores and serves an opaque blob |
| Hidden refs | No | the project's own git repository, under `refs/duo-session/<workflow_id>` | the capsule **is** git data; every surface pushes and fetches it |
| Generic package registry | No | the project's package registry, as a generic package | reuse an existing blob store with its upload path, retention and quotas |

Rejected without further analysis: **CI job artifacts** — a near-perfect fit for the CI leg
(workhorse-accelerated upload, `expire_in`, Geo, backup, reaping, accounting, all built) but a laptop
cannot produce one, which fails the first requirement; and the shared **`uploads` bucket** — `Upload`
records are discouraged for new features and its local path lives under `public/`.

##### Decision

**Bespoke capsule store** option has been selected because it offers superb privacy over other two alternatives.
For more details view this [discussion](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3963333357)

The registry was dominated — wherever it beats hidden refs (no push access, no Gitaly ref growth)
bespoke beats it too, and it is not scoped to the session owner either — so the decision came down to
two options. Build effort was **not** a discriminator: both are a few weeks of largely conventional
work. The rows below are ordered so the deciding inputs come first:

| Decision input | Bespoke capsule store | Hidden refs |
| --- | --- | --- |
| Must a capsule be readable only by the session owner (and auditors)? | yes — access is a Rails policy check | non-discoverable: yes — by hiding the namespace, which in turn forces a change to how a leg is written (see "Option: hidden refs"). Strictly owner-only: no — fetch-by-SHA remains open to repository readers |
| Must users without push access (Reporter, Guest) be able to teleport? | yes | no — encapsulation is a push, so `push_code` is a floor even if the write is then narrowed to the owner |
| Are multi-leg sessions, checkpoint forks and restore-from-an-earlier-leg in scope? | works, but needs cumulative bundles or client-side chain replay, and every leg re-ships the full archive | native — negotiation, ancestry, one ref |
| Is a capsule self-contained without a round trip to origin? | no — a commit absent from the remote becomes an unfetchable prerequisite; the client checks with `ls-remote` and refuses | yes — objects live in the canonical store, negotiation supplies whatever is missing |
| Should encapsulated content be secret-scanned? | a new out-of-band subsystem: unpack, scan, and a quarantine/notification path because there is no synchronous refusal point | largely free — secret push protection runs synchronously on every push and blocks |
| Concurrent legs detected? | to be built | free — `--force-with-lease` |
| What must be built and operated | a new blob type: `SUPPORTED_TYPES`, Geo replicator, backup task, storage accounting, reaper with two-phase deletion, `dependent:` handling, and a workhorse route unless writes are server-side. Broad, but each piece is template-following | a legs table, two endpoints, a ref-cleanup lifecycle on existing patterns, and — if the namespace has to be hidden — a change to how the leg is written, since a registered namespace is not client-pushable. Narrower, but less precedented in one respect: this is the first hidden-ref user that writes net-new objects rather than pinning existing ones, so object volume is unproven where ref lifecycle is not |
| Do capsules survive an export/import or a fork? (product decision 10) | no — the table is not in the import/export relation tree | no — provided `duo-session` is kept out of `Repository::RESERVED_REFS_NAMES`, the post-import sweep deletes it; forks clone only standard namespaces |
| Fails when | object storage or Rails is down | Gitaly is down — which already stops the CI leg from cloning |

The first row decided it: only the bespoke store can restrict a capsule to its owner. Hidden refs
give non-discoverability, not confidentiality — fetch-by-SHA stays open to any repository reader.

**What the choice costs.** Hidden refs were the more robust transport, and that was given up
deliberately. A `git push` resends only what the server lacks, lands as an atomic ref update, and
rejects a concurrent writer through `--force-with-lease`; a capsule upload has none of those
properties. The resulting obligations are carried in "What remains to build" below, alongside the
Geo, backup and accounting work every new blob type needs.

The full three-way comparison — transport, operational cost, robustness and openness to change for
all three stores — is recorded in the
[ADR review discussion](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673).

##### Selected option: bespoke capsule store

Prototypes:

- CLI: [gitlab-org/editor-extensions/gitlab-lsp!3994](https://gitlab.com/gitlab-org/editor-extensions/gitlab-lsp/-/merge_requests/3994)
- Rails: [gitlab-org/gitlab!252979](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/252979)
- [demo](https://gitlab.zoom.us/rec/play/zmZsE8mtHGP7L0g6p9_tJ1TMlO23FkfuG16nvUt0QKWC3_BaS6-46-izJ_2aVpiIVk2q2GuoPvrG99X2.pMZ1-KRxY3miWEib?accessLevel=meeting&canPlayFromShare=true&from=my_recording&continueMode=true&oldStyle=true&componentName=rec-play&originRequestUrl=https%3A%2F%2Fgitlab.zoom.us%2Frec%2Fshare%2FsHFsaF9eI4t13WNZw0rrQB4HXflbRjEeOYY4IO1D16jucjdoRsHH2-kungQK4Cd_.T-6RSdsjOryCM7kL)

**Rails gets a new table and a new object-storage location, and stores each capsule as an opaque
blob the way it stores CI artifacts — this is what the prototypes implement.**

Rails owns a new blob type: one record per capsule - session, `thread_ts`, a pointer to the blob in
a dedicated object-storage location, retention metadata - following the artifact-with-TTL pattern of
`Ci::JobArtifact` (`expire_at`) and `MergeRequestDiff`'s external diff store. The blob is opaque —
stored and served, never inspected — so the capsule's layout stays a client concern. Nothing is
pushed to the canonical repository: a branch reaches it only when the agent is explicitly told to
push, at which point it is an ordinary branch with the ordinary lifecycle.

###### Record shape

`duo_workflow_session_capsules`:

| Column | Type | Notes |
| --- | --- | --- |
| pkey: `id` | bigint | |
| `workflow_id` | bigint | FK to `duo_workflows_workflows`, `on_delete: :cascade` |
| `namespace_id` | bigint | sharding key, `NOT NULL`, derived from the session (`namespace_id`, or the project's `project_namespace_id`) |
| `thread_ts` | text | the checkpoint the boundary was taken at |
| `file` | text | pointer to the capsule blob |
| `file_store` | integer | local or object storage |
| `size` | bigint | |
| `expire_at` | timestamptz | retention metadata, set on create |

`namespace_id` serves no query of this table — every read is by `workflow_id` — and is denormalized
purely because organization-level tables must carry a non-nullable sharding key referencing
`projects` or `namespaces` directly, so Org Mover can filter their rows without traversing a foreign key.

Deliberately **no `ref` column**. A capsule already names the refs it carries — in its manifest,
and in the bundle it contains (`git bundle list-heads`) — so the receiving surface can discover them
without Rails' help, and a single column
could not faithfully represent the several divergent refs one boundary may span. Storing it would
also reintroduce exactly the semantic knowledge of the agent's actions that the baseline mechanism
above exists to avoid.

###### Retention

`expire_at` is stamped on create, and expiry is enforced **on read as well as** by the scheduled
blob deletion: expired capsules are absent from listings and undownloadable even while their blob is
still around. Without read-side filtering, the window between expiry and the reaper running would
hand clients a capsule that may vanish mid-checkout, so a client can never observe a capsule it
cannot rely on. It also means the reaper is a pure storage-reclamation concern and can lag or fail
without affecting correctness. Capsules should also be constrained by max size cap eg: 100 MiB on upload.

###### Storage location

Capsules get their own object storage location (`duo_session_capsules`) rather than reusing the
shared `uploads` bucket. They carry repository contents, and the local `uploads` storage path lives
under `public/`, so reuse would place source code at a guessable path in the publicly served tree.

###### Upload transport

Uploads are workhorse-accelerated and direct-uploaded to object storage, as for every other file type
GitLab stores: the route is registered in workhorse's route table, the client obtains a pre-signed
upload from `workhorse_authorize` (which also enforces the size cap before any bytes are accepted),
and Rails only records the finished object. This is part of the design, not an option. The prototype
skipped it — its route is not in the workhorse table, so Rack parses the multipart body in-process —
purely to shorten the proof of the store-and-serve contract.

###### API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/ai/duo_workflows/workflows/:workflow_id/capsules` | store a boundary capsule: multipart `file`, plus optional `thread_ts` |
| GET | `/ai/duo_workflows/workflows/:workflow_id/capsules` | list a session's capsules, newest first, optionally filtered by `thread_ts` |
| GET | `/ai/duo_workflows/workflows/:workflow_id/capsules/:id\|latest/download` | fetch a capsule, `latest` resolving to the newest unexpired one |

`latest` exists so a client resuming a session does not need a prior listing round trip, and so the
`/sessions` → checkout flow in the sequence diagram above is a single request.

###### What remains to build

The prototype covers store-and-serve only. Every property the rejected options would have inherited
from existing GitLab machinery has to be built here:

- the workhorse route with direct upload described above, and the type registered in
  `ObjectStoreSettings::SUPPORTED_TYPES` and consolidated configuration (Omnibus, Charts, GDK);
- a Geo replicator and verifier;
- a backup task;
- storage accounting;
- a reaper with two-phase deletion, so a failed object-storage delete cannot orphan a blob;
- `dependent:` handling, so cascading a workflow or project deletion removes the blob and not only
  the row.

Three gaps follow from storing an opaque blob rather than pushing to the repository. Each is a
requirement above that the selected store does not satisfy out of the box:

- **Secret scanning of capsule contents** (requirement 9). A push is scanned synchronously by secret
  push protection and refused; an upload has no equivalent refusal point, and scanning server-side
  would mean unpacking the tar and inspecting the bundle and patch out-of-band — which contradicts
  "Rails should not need to understand the capsule", and needs a quarantine state and a notification
  path because the rejection arrives after the client has uploaded.

  **The leading alternative is to scan client-side, before the capsule is built**, which matches the
  two guards the client already applies at the same point — the prerequisite check and the refusal to
  encapsulate without a baseline. The files are open there anyway, and interactive surfaces can feed
  the results into the per-file selector they already offer. Three things remain open: what a headless
  CI leg does when it cannot prompt (refuse the leg, encapsulate and warn into the session, or
  redact), which scanner and ruleset to use, and the cost of scanning a large worktree at every
  boundary.

  A client-side check is a safety net against accidents, not a control: the client can be modified or
  can crash, and Rails cannot verify that a scan happened. Two facts bound the residual risk — a
  capsule is owner-only with a 30-day TTL, so the exposure is narrower than a push that reaches every
  repository reader; and `add -A` honours `.gitignore`, so the usual secret files never enter a
  capsule. The sharper risk is that restoring a capsule places a secret on a CI runner, where it can
  reach logs or build output.
- **Concurrent legs are not detected** (requirement 7). Two surfaces encapsulating at once both
  succeed and produce two "latest". There is no `--force-with-lease` equivalent, so this needs the
  locking mechanism noted under the drift risk above.
- **The blob and its row are two writes with no transaction.** A failed row insert after the blob is
  stored orphans the blob; the reaper and `dependent:` handling exist to mop that up rather than
  prevent it.

The **maximum capsule size** of 100 MiB used in the prototype was
picked arbitrarily. However after collecting [initial data](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/merge_requests/6673#note_3816302955) about capsule size on GitLab Rails repository (~7 MiB) the proposed limit of 100 MiB is deemed sufficient.

##### Rejected alternatives

The options described below — the hidden refs and the registry — have been rejected. They are kept within this ADR for documentation purposes.
Rejected options are described as a contrast to selected one: [the bespoke capsule](#selected-option-bespoke-capsule-store).

##### Option: hidden refs

Prototype:

- CLI: [gitlab-org/editor-extensions/gitlab-lsp!4032](https://gitlab.com/gitlab-org/editor-extensions/gitlab-lsp/-/merge_requests/4032)
- Rails: [gitlab-org/gitlab!253973](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/253973)
- [demo](https://gitlab.zoom.us/rec/share/cbvS9EyU2KjXETD-4SI_LoMHnqN2YMPSBcvh8fSrLSq7iH42qcyBX-U_7DHOr-6R._cAtlwfukruZ0W96)

**No new storage: each capsule becomes a synthetic commit under a per-session ref in the project's
own repository, so every surface stores and fetches it with plain `git push`/`git fetch`.**

Read this option against [the bespoke capsule](#selected-option-bespoke-capsule-store) one: it keeps the same capsule contents and the same
manifest, and changes only where and how they are stored.

| Concept | Bespoke capsule store (tar) | Hidden refs |
| --- | --- | --- |
| Session's storage | rows in `duo_workflow_session_capsules` + blobs in a bucket | one ref: `refs/duo-session/<workflow_id>` |
| One capsule (one leg) | a tar: bundle + patch + `manifest.json` | one commit on that ref |
| Capsule contents | bundle = new commits; patch = dirty worktree; manifest | parents = HEAD + every branch tip the baseline says is new or moved (+ previous leg); tree = dirty worktree; message = manifest |
| Capsule history, `latest` | rows newest first; `latest` resolved by Rails | the ref's ancestry; `latest` is the ref tip |
| Prerequisites across legs | avoided by encapsulating cumulatively against a session root: each capsule is self-contained, but re-ships every leg's work and depends on the remote holding the base commits | none — ordinary fetch negotiation sends whatever the receiver lacks |
| Concurrent legs | two capsules, both "latest" | `push --force-with-lease` rejects the second writer |
| Transport | whole tar per leg, direct-uploaded to object storage via workhorse | thin packs through workhorse → Gitaly; only objects the server lacks are sent |

How it works. Encapsulation uses the baseline enumeration described in the Clients section: the leg builds one
commit whose parents are HEAD, every local branch new or moved since the baseline, and the previous
leg commit; whose tree is the dirty worktree from the throwaway index (`write-tree`); and whose
message is the manifest naming which parent is HEAD and which are branches. It pushes that commit to
the session ref with `--force-with-lease`. Restoring fetches the ref, reads the tip's manifest,
`update-ref`s each listed branch, checks out the HEAD parent and reproduces the dirty worktree the
way `git stash` does (`checkout <leg>` then `reset --mixed <leg>^1`). The per-file selector is
`git diff <leg>^1 <leg>` plus `git restore --source=<leg> -- <paths>`. The leg commit is bookkeeping,
never checked out as a branch or merged; push-rule commit checks (message regex, committer email,
signatures) apply only to branch and tag refs and do not reject it (Jira commit verification runs on
all changes and needs checking).

What Rails builds. No bytes pass through Rails; it keeps a small metadata layer so that clients do not
have to discover state from the repository, and so that the store has a lifecycle:

| Piece | Shape |
| --- | --- |
| `duo_workflow_session_legs` | `workflow_id` (FK, cascade), `namespace_id` (sharding key), `leg_sha`, `parent_leg_sha`, `thread_ts`, `created_at`, `refs_deleted_at`. One row per leg; no blob columns |
| `POST /ai/duo_workflows/workflows/:id/legs` | called by the client after its push succeeds, with `leg_sha`. Rails verifies through Gitaly that the session ref points at `leg_sha` and that the leg commit's previous-leg parent equals the last registered `leg_sha` (409 otherwise — the server-side half of `--force-with-lease`), records the client-supplied `thread_ts` (required, and checked to be a checkpoint of this session) — the client's executor is the only party that knows which checkpoint its leg ended at, so Rails must not substitute "latest" for it — applies the eligibility gate, and caps legs per session as backpressure |
| `GET …/legs`, `GET …/legs/latest` | listing, and the newest leg's `leg_sha` + `thread_ts` so a restore is one request; `latest` also reports whether the session's newest checkpoint is past the leg's `thread_ts`, so a restoring client can detect the drift described below instead of discovering it later |
| Cleanup | the session ref is deleted when the workflow is destroyed (`DestroyWorkflowService`, before the row cascade) and when the session is archived (`Workflow#archived?`, 30 days), both through `Repository#async_delete_refs` → the `BatchedGitRefUpdates` queue, which is durable and retried; a low-frequency sweep over `refs/duo-session/*` in projects with recent sessions catches refs Rails never learned about. Every piece is an existing pattern: `Ci::PersistentRef` (lifecycle-bound deletion), `MergeRequest::CleanupSchedule` + `MergeRequests::CleanupRefsService` (TTL after a terminal state), `BatchedGitRefUpdates::ProjectCleanupService` (batched Gitaly deletes with retry) |
| Repository plumbing | if the read-access decision requires hiding the namespace, either a Gitaly allowlist or a server-side write (see the read-access discussion above). Note `duo-session` is deliberately **not** added to `Repository::RESERVED_REFS_NAMES`: that list is the keep-list `Projects::AfterImportWorker` preserves after an import, and capsules should not survive one (product decision 10) |

What comes free. GitLab already relies on this shape — DAP CI starts every run from
`refs/workloads/<hex>`, pipelines pin their SHA with `Ci::PersistentRef` — so Geo, backup and
repository storage accounting need nothing new; secret push protection scans every leg; blobs are
captured directly, which removes the `.gitattributes`/CRLF drift listed under known limitations; and
the two objections in the alternatives table weaken: "the CLI must know which ref the agent used" is
answered by the baseline, and "a synthetic tip must be unwound by guesswork" does not apply to a
commit whose manifest says exactly what it is.

What it costs. Encapsulation requires `push_code` (Developer), so a user who cannot push a branch cannot
teleport a session. Ref cleanup is a lifecycle to build — `Ci::PersistentRef` plus `async_delete_refs`
is the template — and the bar is higher than DAP's own `refs/workloads/*`, which
`Ci::Workloads::Workload#cleanup_refs` deletes on finish/fail synchronously and best-effort, so a
Gitaly error or a workload stuck in `created` leaks it. Project export (`CreateBundle`) bundles every
ref, so unreaped session state travels in exports as `refs/keep-around` does today (push mirroring is
unaffected). Capsules must not survive an export: per product decision 10 they follow the session's
checkpoints, which are not exported, so a capsule restored into a copied project would be unrestorable
anyway — its legs table and checkpoints did not come with it. Today that is already the behaviour, because
`Projects::AfterImportWorker` deletes every ref outside `Repository::RESERVED_REFS_NAMES` after an import;
note that list is a **keep**-list, so `duo-session` must deliberately **not** be added to it.
If a future change makes the sweep insufficient, the export can exclude the namespace
directly by moving `RepoSaver` to `CreateBundleFromRefList` with `--exclude=refs/duo-session/*` ahead of
`--all` (the pseudo-option must precede `--all`, or it is silently ignored). Forks are unaffected:
`CreateFork` clones only the standard namespaces.

Single ref versus one ref per leg. The single-ref layout above depends on octopus commits — several
branch tips as parents of one commit, ordinary Git (`commit-tree -p … -p …`) but load-bearing here.
The alternative is a ref per leg, or per branch per leg:

| | Single session ref (octopus chain) | Ref per leg / per branch |
| --- | --- | --- |
| Refs per session | 1 | legs × (1 + branches) |
| Leg history | ancestry through the previous-leg parent; all legs kept until the session is archived | separate refs; needs a "keep newest K legs" policy and eager deletion |
| Finding `latest` | the ref tip | newest ref by naming convention or Rails lookup |
| Concurrent legs | detected by `--force-with-lease` | undetected; two "latest" legs |
| Cleanup per session | delete one ref | list the prefix, delete N refs |
| Ref advertisement growth | sessions per project | sessions × legs × branches |
| Complexity | manifest maps parents to branch names; octopus commit is unusual to readers | plain refs, obvious to inspect with `for-each-ref` |

**Open question — who may read a teleportation capsule.** Sessions are owner-scoped today; anything
under `refs/` is readable by everyone with `download_code`, as `refs/merge-requests/*` and
`refs/pipelines/*` are. Whether repository-reader visibility of session WIP is acceptable is a product
decision (question 2). If the answer is that it is acceptable, the layout above needs nothing further.
If it is not, the namespace has to be hidden — and hiding it interacts with how the leg is written.

**After conversation between product and security stage a decision has been made on the question 2 which states that capsules should be only visible to their owner. Which disqualified this option.**

##### Option: generic package registry

**Reuse the project's package registry as the blob store: the same tar the bespoke option uploads is
published as a generic package instead.**

Publish the tar as a generic package (`duo-session/<id>`, version = `thread_ts` or leg). Symmetric —
PAT locally, job token in CI — and everything is already built:
workhorse `requestBodyUploader` acceleration, object storage, Geo replication, backup, cleanup
policies, `packages_size` accounting. The costs are product rather than technical: capsules appear in
the project's package UI, the registry must be enabled on the project, publish requires Developer,
and the Package group would need to accept a consumer that treats the registry as a blob store.

**The registry is dominated — wherever it beats hidden refs (no push access, no
Gitaly ref growth) bespoke beats it too, and it is not scoped to the session owner either**

#### Clients

##### Role

The surfaces own the leg lifecycle. A client records where a leg starts, works out at the end what
the leg changed, capsules exactly that, and on the next surface turns a capsule back into a working
checkout. Rails never inspects a capsule, so everything in this section is client logic.

##### Leg lifecycle

| Moment | What the client does |
| --- | --- |
| Leg starts — including the first, however the session was created (TUI, `/new`, session switch, `duo run`) | records a **baseline** if the session has none: which local branches exist and where they point |
| Leg runs | nothing — the agent works with ordinary git; the client does not track what it does |
| Leg ends (`/teleport`, `duo run` completes, user asks to encapsulate) | enumerates what changed against the session's root baseline, builds a capsule covering everything the session has produced so far, stores it, registers it with Rails. The baseline is **kept** |
| Next leg starts on another surface | records **this machine's own** baseline **before** unpacking anything (see "The baseline is a privacy boundary"), fetches the newest capsule and **restores** it: non-destructive first, then an explicitly confirmed step that backs up local state and overwrites it |

Recording the baseline is a requirement on **every** surface, not only on the ones that capsule. A
session created in the TUI and never run headlessly still needs one, or encapsulation has no boundary and
refuses; the prototype hooks it to "session becomes active", which covers creation, `/new` and session
switching alike. IDE chat will need the same hook.

##### Baseline enumeration

**The encapsulation depend on: a snapshot of local git state at leg start, so
that at leg end "what did this leg produce" is a set difference rather than a guess.**

**Why.** The client must not need to know what the agent did — which branches it created, whether it
rebased, amended, merged or reset. Recording the state before and enumerating the state after gives
the exact delta regardless, with no semantic knowledge of the agent's actions. This mirrors the role
`keep_around` refs play server-side: pin a point in history so it can be referred to later.

**What is recorded.** The baseline is the **session root**, not
each leg's start: the first leg that finds none writes it, every later leg keeps it. See "What the
baseline scopes" below for the three jobs it does.

```plaintext
refs/duo-session-local/<workflow_id>/baseline/heads/<branch>
refs/duo-session-local/<workflow_id>/baseline/HEAD
```

Every local branch is copied (plus `HEAD` as a SHA, so a detached start is covered) into this private,
GC-protected namespace. Enumerate with the prefix `refs/heads/`, never the glob `refs/heads/*`: git's
ref globbing stops at a path separator, so the glob silently misses every branch whose name contains a
slash — 2 of 8 branches on a real checkout — and a baseline that omits branches leaks them into the
capsule (see the privacy boundary below).

All local bookkeeping (baselines, `incoming/*`, `local-backup/*`) lives under `refs/duo-session-local/`.

Remote-tracking refs are deliberately **not** snapshotted. They are excluded from the delta anyway
(below), so copying them buys nothing and costs a lot: a CI clone with `GIT_DEPTH: 0` carries every
branch of the project — ~28k remote-tracking refs on gitlab-org/gitlab — and the prototype's
one-`update-ref`-per-ref loop measured ~6.6 ms per ref on a developer laptop, ~3 minutes for 28k, at
the start **and** end of every CI leg, leaving 111 MB of loose ref files behind. Whatever is snapshotted
should be written in one `git update-ref --stdin` transaction. For the CI leg the baseline can be a
single SHA: the runner starts from a known commit (`refs/workloads/<hex>`).

Scoping every leg against the same root is what makes capsules **cumulative**: each one is
self-contained rather than a delta on its predecessor, which removes the prerequisite chain described
under "Sessions with multiple legs". Re-cutting the baseline per leg is precisely what produces that
chain. Two consequences, both intended: a capsule grows with the session's total output, and a leg
that fails to upload costs nothing, because the boundary never moved.

**What the baseline scopes.** The baseline does three jobs:

| Job | What it means for the bespoke store |
| --- | --- |
| Identify the branches the session touched | needed — the manifest names every branch the capsule carries |
| Exclude the receiving machine's unrelated work | needed — see "The baseline is a privacy boundary" |
| Scope the set of commits actually shipped | needed — a bundle must stand on its own, so the root has to stay fixed for the session's life, which is what makes capsules cumulative |

Its lifetime follows from the third job: the baseline must survive the whole session. If it is wrong
or missing, the result is an unrestorable capsule (missing prerequisites) or unbounded growth.

Because the capsule is a self-contained tar rather than a negotiated push, it carries cumulative
**semantics** with cumulative **transfer**: every leg re-ships the session's whole output. The two
sections below work through what that costs.

**What is derived at leg end.** Three things, all pure git:

1. **Moved and new branches** — `for-each-ref refs/heads/` compared with the baseline: every branch whose
   tip differs or did not exist. This is a **positive selection**, and deliberately so: a branch
   untouched since the baseline is the user's own and is left out entirely. This is the set of branches
   the capsule must carry.
1. **Commits the session has produced** — `rev-list <moved tips> <this session's incoming/*> HEAD --not
   --glob=<root baseline>/* --remotes <other sessions' refs>`. Three details are easy to get wrong.
   `--all` must not be used, because it sweeps private bookkeeping into the delta. All exclusions must
   share a **single** `--not`, because in rev-list `--not` **toggles** the sense of everything that
   follows — `--not --glob=<baseline> --not --remotes` excludes the baseline and then re-includes
   remotes. And the bookkeeping exclusion must be scoped to **other** sessions, enumerated explicitly:
   excluding this session's own namespace wholesale would drop its `incoming/*` refs, which under
   cumulative encapsulation hold the earlier legs' commits, silently cutting each capsule back to one
   leg's work.
1. **The dirty worktree** — staged, unstaged and untracked changes, captured through a throwaway index
   so the user's real HEAD, index and worktree are never touched. Point `GIT_INDEX_FILE` at a
   temporary file, **seed it by copying the real index** (it carries the stat cache; staged changes
   are wanted anyway), then `add -A`. Starting from an empty index via `read-tree` instead forces git
   to re-hash every file: measured 19.4 s against 1.5 s on this repository's ~110k files. `add -A`
   honours `.gitignore`, which is the source of the ignored-files limitation below. The result is a
   `diff --cached --binary` patch.

**Afterwards.** The baseline is **not** deleted — cumulative encapsulation depends on it surviving for the
session's life. It is dropped when the session is finished with, and a TTL fallback should collect the
baselines of sessions that never got that far (crash, killed job); the prototype implements neither
yet, and the same applies to `incoming/*` and `local-backup/*`.

##### The baseline is a privacy boundary, not only a size optimisation

A capsule must carry what the session produced and nothing else. The user's unrelated branches — an
unmerged spike, a half-finished refactor — must not travel with it. Two rules keep them out, and they
fail independently:

1. **The baseline must be the receiving machine's own.** A capsule's `baselineRefs` describe the
   **sending** surface. On a CI → CLI hop, CI cannot know about a laptop's private branches, so adopting
   CI's baseline as the boundary excludes nothing local. Restore therefore snapshots the local checkout
   **before** unpacking; afterwards the machine's prior state is indistinguishable from the session's.
1. **Select positively, do not subtract.** The rev-list's included side is only branches new or moved
   since the baseline. Taking every local branch and relying on exclusions means anything the boundary
   fails to name gets encapsulated — which is what makes the `refs/heads/*` globbing trap above a privacy
   bug rather than a cosmetic one.

Measured, not hypothetical: with the boundary adopted from the sending surface, a CI → CLI leg on a
laptop holding two unrelated branches encapsulated and uploaded both.

##### A cumulative capsule is self-contained relative to the remote, not absolutely

The boundary excludes `--remotes`, which treats "a remote-tracking ref covers this commit" as "the
receiver can fetch it". That is a proxy, and it fails in two unrelated ways, with two unrelated
symptoms and two unrelated guards.

**Unpushed pre-session commits — the capsule cannot be restored anywhere else.** A commit made locally
before the session sits **below** the baseline (not session output, so excluded from the bundle) and
**above** the remote (no clone can fetch it). It becomes a prerequisite that does not exist anywhere the
receiver can reach. Any session started on a feature branch with unpushed commits is affected, which
is the normal state of one.

**Guarded by the prerequisite check.** Before a capsule is returned, `git bundle verify` lists its
prerequisites and each is checked against the remote with `ls-remote`. An unfetchable one aborts
encapsulation on the sending machine, naming the commit, instead of surfacing on the receiver as
`Repository lacks these prerequisite commits`. A check, not a fix: the user has to push the branch and
capsule again.

**The CI checkout has almost no remote-tracking refs — the capsule would be enormous.** The runner
builds its workspace from `refs/workloads/<hex>`, a hidden ref rather than a remote-tracking one, and
only the default branch gets a remote ref. `--remotes` therefore excludes almost nothing on a runner.
What keeps a CI leg's capsule scoped is not `--remotes` at all but the baseline, which covers the
session's base directly.

**Guarded by refusing to encapsulate without a baseline.** With no baseline the rev-list falls back to
`--remotes` alone, which on CI yields not a slightly coarse capsule but one that sweeps in whole
branch histories and blows the size cap. This refusal is worth keeping whatever else changes: a
capsule cut against no boundary has also lost its privacy boundary and its branch selection, so the
failure is never only about size.

Neither guard turns the proxy into a fact; both remain checks, not fixes.

##### Cumulative capsules carry abandoned work

Earlier legs' commits stay reachable through `incoming/*`, so a commit that a later leg rewound is
still shipped. "Cumulative" means everything the session ever made, not everything it currently has.
Harmless on restore — nothing points at the abandoned commits — but surprising when reading a capsule.

##### Capsule contents

Logically a capsule is always the same three things, so that any surface can restore it without
guessing:

| Part | Contents |
| --- | --- |
| Manifest | schema version, session id, `thread_ts`, which ref is HEAD (branch name, or SHA when detached), the other branches carried and their tips, the commit uncommitted changes apply to, the baseline the capsule was cut against. A client refuses a capsule whose schema version it does not understand, rather than guessing |
| Commits the session produced | everything reachable from the moved tips and this session's `incoming/*`, and not from the **root** baseline or remotes — i.e. cumulative, every leg's work, not just this leg's |
| Dirty worktree | staged, unstaged and untracked changes, flattened (everything arrives unstaged) |

The manifest is not optional bookkeeping: a bare set of commits does not say which to check out, nor
what the uncommitted changes apply to. Recording both makes restore deterministic and lets a wrong
base fail loudly instead of fuzzing changes into place.

Physically a capsule is a tar:

| Part | Form |
| --- | --- |
| Container | a tar: `manifest.json`, `session.bundle`, `uncommitted.patch` (the last two optional) |
| Commits | `git bundle create` over the rev-list above; omitted when empty, since `git bundle` refuses to create an empty bundle |
| Dirty worktree | `diff --cached --binary` against HEAD from the throwaway index — new files as `new file mode` hunks, binaries as base85 |
| Manifest | `manifest.json` entry |
| Inspectable with | `tar -tvf`, `git bundle list-heads` |

Uncommitted state is deliberately **not** materialized as a commit inside the bundle: a synthetic tip
there is anonymous, so every receiver would have to recognise and unwind it.

The per-file selector the interactive surface offers works on the patch, which is filterable by path.

##### Restore

**Semantics.**

1. **Fetch first, touch nothing.** Commits land in a private namespace
   (`refs/duo-session-local/<id>/incoming/*`), never on
   the user's branches, so a restore is inspectable before it is destructive.
1. **Then an explicitly confirmed step.** The interactive surface asks; headless takes a flag
   (`--checkout`) as the confirmation. This step moves HEAD, recreates the carried branches
   (`update-ref` from the manifest) and reproduces the dirty worktree.
1. **That step overwrites, and backs up first.** `git checkout` and `git apply` refuse rather than
   override, which contradicts what the user was told. Restore therefore snapshots the local state —
   `git stash create` pinned under `refs/duo-session-local/<id>/local-backup/<ts>` — resets conflicting
   paths to HEAD, and then applies, so "override" is both true and reversible. Implemented in the
   prototype, with recovery verified by reading the content back out; the recovery command
   (`git stash apply <sha>`) should be on stdout rather than only in the log.
1. **Never move a branch over the user's own commits.** If the encapsulated tip does not descend from the
   local branch (`merge-base --is-ancestor` fails), `checkout -B` would silently discard local work.
   Refuse, or offer a fresh branch name.
1. **Record a baseline.** The restore is the start of the next leg.

**Mechanics.**

| Step | How |
| --- | --- |
| Fetch | `git fetch <bundle> refs/heads/*:refs/duo-session-local/<id>/incoming/heads/*` — `refs/*` must not be used: a cumulative capsule carries the previous leg's `incoming/*`, which the wildcard re-maps under the prefix again, nesting one level deeper per hop |
| Branches | from the manifest and `git bundle list-heads` |
| Dirty worktree | `git apply` unstaged; on failure retried with `--3way`, which resolves a moved base but stages what it applies; an unapplied patch is left on disk |
| Empty capsule | a bundle-less capsule can only be restored where its base commit already exists; checked up front |

##### Sessions with multiple legs

A session is not one hand-off. The user story alone is CLI → CI → CLI, and nothing stops a fourth or
fifth leg, a CI → CI continuation, or the same session being picked up on a second machine. The leg
lifecycle above is what makes this tractable — one baseline at each start, at most one capsule at each
end — and the questions below are about how capsules compose. The store already copes (it resolves
the newest capsule), so the open points are all client semantics.

**Incremental capsules form a prerequisite chain — resolved by cumulative encapsulation.** A bundle scoped
against **each leg's** start has the previous leg's tips as its prerequisites: commits that were never
pushed and exist only in the checkout that made them and in the previous capsule. Walking the user
story through that design makes the consequence concrete:

| Step | Outcome |
| --- | --- |
| Leg 1, laptop: commits `C1..Cn` on `feature`, uncommitted `U1`. Capsule `P1` = bundle(`C1..Cn`, prerequisites = origin) + patch `U1` | restorable anywhere |
| Leg 2, fresh CI clone: restore `P1`, baseline = `Cn`, commits `Cn+1..Cm`, `U1` still uncommitted. Capsule `P2` = bundle(`Cn+1..Cm`, **prerequisite `Cn`**) + patch `U1 ∪ U2` | built |
| Leg 3, the same laptop: restore `latest` = `P2` | fetch succeeds only because this laptop made `Cn`; then `checkout -B feature Cm` **refuses** — `U1` modifies tracked files that changed between `Cn` and `Cm` — and, had it passed, `git apply` of `U1 ∪ U2` onto a tree already containing `U1` refuses too |
| Leg 3′, a second laptop or a fresh CI → CI clone: restore `latest` = `P2` | `git fetch <bundle>` fails: `Cn` is neither on origin nor in `P2`. Unrestorable without first restoring `P1` — the case cumulative encapsulation removes |

So an incremental design works only when the receiving checkout is the immediately previous surface
and is clean, and every additional leg lengthens the chain a fresh checkout would have to replay.

**The prototype now encapsulates cumulatively**: one root baseline per session, kept for its whole life,
with every leg scoped against it and earlier legs' commits pulled in through `incoming/*`. Each
capsule is therefore self-contained and one download restores anywhere — at the cost of capsules that
grow with the session's total output and carry work later legs abandoned. The alternative considered
and not taken was **chain restore**: keep incremental bundles, have the receiver run `git bundle verify`
and replay older capsules, with a `parent_capsule_id` on the Rails row so the chain is explicit rather
than inferred from timestamps.

Note that "self-contained" holds only relative to the remote — see "A cumulative capsule is
self-contained relative to the remote, not absolutely".

**The origin's dirty worktree is never reconciled.** Because uncommitted work travels as a patch and
stays uncommitted where it was made, the origin is left dirty with the very content the next capsule
will try to re-apply on return. The design needs an explicit answer for what `/teleport` does to the
origin's uncommitted state: leave it (and make restore reset the worktree), stash it under a session
ref, or commit it. This is a product decision as much as a technical one, because it changes what the
user sees locally after handing off.

**Restore must be allowed to overwrite, and must back up first.** The confirmation text promises that
restoring "might override your local uncommitted changes", but `git checkout` and `git apply` refuse
rather than override. Before moving HEAD, restore should snapshot the local state — `git stash create`
pinned under `refs/duo-session-local/<id>/local-backup/<ts>`, or a commit on a backup branch — and then reset
the worktree to the encapsulated state, so "override" is both true and reversible. Local **commits** are a
separate case: if the encapsulated tip does not descend from the local branch (`merge-base
--is-ancestor` fails), `checkout -B` would silently move the branch pointer over the user's own work.
Restore should refuse, or offer a fresh branch name, rather than doing that.

**Empty capsules should not become `latest`.** Headless encapsulation uploads even when the run changed
nothing (manifest only). `latest` then points at a capsule whose HEAD lives in some earlier capsule,
and on a fresh clone the base-commit check fails with a message about a capsule that carries nothing.
Skip the upload, or store the encapsulated HEAD on the Rails row so `latest` can be resolved to the newest
capsule that actually moves the receiver.

##### Known limitations

- The staged/unstaged distinction is flattened: everything arrives unstaged.
- A capsule carries everything the session ever produced, including work later legs abandoned.
- Files excluded by `.gitignore` are not captured, so an agent-created file matching an ignore rule
  does not survive the teleportation. Inherent to `add -A`.
- The patch round-trips through `.gitattributes` clean/smudge filters and CRLF normalization, so a
  receiver configured differently from the origin can see drift. Inherent to shipping the dirty
  worktree as a patch; the rejected hidden-ref store captured blobs directly and avoided it.

##### Alternatives considered

| Option | Why discarded |
| --- | --- |
| Long-lived branch per checkpoint, pushed to canonical repo | Assumed the CLI knows which ref the agent used, and put transient state on ordinary branches. The baseline removes the first objection, but the capsule keeps session state out of the repository entirely, which the selected store does by construction |
| `git format-patch` / patch series **as the sole mechanism** | Linear only — can't represent multiple/divergent branches, merges, or ref identity the agent may create. A patch is still used inside the capsule, but only for uncommitted state, where there is no history to represent |
| Uncommitted state materialized as a commit inside the bundle | Inside a bundle the synthetic tip is anonymous, so every receiver must know which commit to unwind |
| PVC / container snapshot | Not portable — can't be reapplied on a local CLI or IDE environment; captures far more than git state |
| `--not --remotes` as the sole exclusion boundary | Proxy, not a fact — breaks with shallow clones, stale or absent remote-tracking refs, or mid-session fetches; the baseline is the exact boundary |
| Server-side Gitaly bundle RPCs (`CreateBundleFromRefList`) as primary mechanism | Operates on the canonical hosted repo only — has no visibility into local-only branches/commits that were never pushed |

##### Surfaces

**Duo CLI (interactive).** A built-in slash command encapsulates the local state and hands the session to
the cloud; because the user may have unrelated local changes, it offers a per-file selector over the
dirty worktree. Encapsulation is also useful on its own, without teleporting, as a way to save a session's
state. A restore command warns that local changes will be backed up and overwritten, and asks for
confirmation. Built as `duo session capsule`, `duo session capsules` and `duo session restore`; the
selector is designed but not built.

**Duo CLI headless.** The same mechanism without a selector: everything non-ignored is encapsulated.
Exposed as `duo run --capsule-session`, which records the baseline before the run and encapsulates on successful completion. Failures reconciliation is a broader related matter, which should be handled in a follow-up. Encapsulation is best-effort and never masks the run's own outcome, which is why its own failures must be
reported into the session rather than only to stderr.

**IDE chat.** The same mechanism as the interactive CLI with UX adjustments; runs inside the language
server shared with the editor, so its memory footprint matters most here.

#### DWS

Impact of DWS is smaller than on the other components.

There are two requirements that DWS must provide:

1. A new message signaling leg completion to clients. That message should be emitted only after a leg run has settled and a final checkpoint has been emitted, as it's `thread_ts` should be forwarded down to a client. See: https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/2860
1. Eligibility - DWS is the only place that resolves flow configs which includes information if a flow is resumable (has environment equal to `chat` or `chat-partial`). Therefore DWS should expose gRPC handler for clients and Rails to call into, to check eligibility on demand. See: https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/work_items/2861

An extra quality of life improvement is to expose current execution environment via additional context envelope,
so that flow author could use conditional expression to control pieces of prompts tailored to specific types of environments

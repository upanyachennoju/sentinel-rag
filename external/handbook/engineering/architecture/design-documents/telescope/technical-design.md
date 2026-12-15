---
title: "Telescope: Technical design"
description: "Engineering design for the GitLab retrieval plane: the request contract, authorization inside the index, indexing policy, symbols, freshness, ranking, the agent interface, capacity, latency budget, SLOs, threat model, and privacy."
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

{{< note >}}
This page is the engineering companion to the design document [Project Telescope: Next-generation code search experience, ranking and retrieval for GitLab](/handbook/engineering/architecture/design-documents/telescope/), which holds the problem statement, the user journeys, the goals, and the proposal. Fleet counts, node shapes, costs, and GitLab.com traffic volumes are internal under the [SAFE framework](/handbook/legal/safe-framework/) and live on the [internal evidence page (internal only)](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/telescope/). Figures in this page are drawn from the Mermaid sources kept in this repository, so the diagram and the text stay in sync.
{{< /note >}}

## Summary

Sections follow the path of a request and then the path of the data: what a caller sends, how permissions are applied, what is in the index and how it stays current, how results are ranked and returned to people and agents, and then how the fleet is sized, budgeted, measured, and protected. Where this page refers to phases: the first 90 days establish the baselines and turn on what already exists, Phase 1 puts the plane over the Zoekt lane with completeness, authorization inside the index, branch indexing, and the sandbox overlay, Phase 2 takes the decisions gated on those measurements (the content-addressed layout, tombstones, object-storage durability, the precise SCIP tier), and Phase 3 covers history search and the engine checkpoint. Terms are defined in the [glossary](#glossary). Numbered references are listed at the [end of the page](#references). The engine itself, and why the plan stands on Zoekt, has its own page: [Telescope: the engine underneath](/handbook/engineering/architecture/design-documents/telescope/engine-underneath/).

## The request contract

The contract is the center of the design: everything above it translates into it, and everything below it is an implementation detail. What follows is a sketch rather than a schema, enough to show what a caller sends and what it gets back.

How to read it: `principal` is who is asking (a person, a service account, or an agent acting for a person). `scope` is where to look, including which refs (git's word for branches and tags) to include. `lanes` are which kinds of results to return. `budget` is how much the caller can afford in results, tokens, and time. `pack` says how to cut the answer: whole files, individual functions, or just outlines. On the way back, `completeness` is the block every response carries, and `coverage_record` is the signed summary a security engineer can keep.

```yaml
request:
  principal:
    type: user | service_account | agent_on_behalf_of_user
    id: ...
    token_scopes: [read_repository, read_api]   # evaluated at the gateway, before any engine is asked
  scope:
    organization: ...
    groups: [...]                # optional narrowing
    projects: [...]
    refs: [default, protected, open_mr, "release/*", "feature/payment-retry"]
    overlay_session: ...         # optional; adds the caller's uncommitted changes
  query:
    kind: literal | regex | glql | question | symbol
    text: "PaymentProcessor"
    operators: { definition: ..., references: ..., implements: ..., lang: ..., path: ... }
  lanes: [code, symbols, work_items, comments]
  mode: interactive | exhaustive
  budget:
    max_results: 50
    max_tokens: 6000
    deadline_ms: 500
    max_index_age_s: 60          # fail loudly, in the completeness block, if the index is older
  pack:
    unit: file | function | outline
    include_signatures: true

response:
  lanes:
    - name: code
      hits:
        - span: ...
          location: { project, path, ref, commit }
          rank: 3
          provenance: { visibility, vendored, generated, author_membership, age, overlay, precision: precise | syntactic }
          also_in_visible_locations: 213
  completeness:
    matched: 12431
    returned: 50
    skipped: [ { reason: file_over_size_limit, count: 201 }, { reason: over_trigram_limit, count: 53 } ]
    engines: [ { name: zoekt, status: ok }, { name: symbols, status: ok } ]
    branches_not_indexed: []
    authorization: exact | post_filtered     # never silent
    index_as_of: { manifest: 9f2c, age_s: 38 }  # digest of (project -> indexed commit, generation) for the scope
    overlay: { included: true, changed_files: 37 }
  coverage_record:
    id: ...
    scope_digest: ...
    as_of: ...                   # index manifest digest; per-project commits available on request
    skipped_summary: ...
    signature: ...               # signed by the instance; tamper-evident, not an audit attestation
  cursor: ...
```

Two rules follow from the sketch. First, the existing search REST and GraphQL APIs keep working and become translators onto the contract; the contract itself is versioned and follows GitLab's API deprecation process. Second, every field in `completeness` is populated on every response, including from the PostgreSQL fallback. A field the fallback cannot know is reported as `unknown`, never omitted.

A third rule follows from the first. For contract-backed responses the gateway owns authorization, and the GraphQL layer does not redact the results again; the response's `authorization` field says which path produced them. The code-search GraphQL types already work this way: they declare no type-level authorization because it is handled while the results are fetched, so for the code lane this records the status quo. Lanes whose node types do carry type-level authorization, meaning work items, merge requests, and issues, take the choice between delegating to the gateway and keeping per-type redaction one lane at a time, and any widening of the exemption goes through AppSec review.

GLQL is the one translator with semantics of its own. Its filters compile onto the contract, but GLQL also sorts and aggregates, and the contract carries ranking, a token budget, and pagination with no group-by or aggregate functions. For the first iteration GLQL keeps evaluating sorting and aggregation above the plane, over contract results. Whether the contract should grow aggregates is an open question.

The lifecycle of one interactive request, from the caller's request to the assembled response. The three engine calls in the middle run at the same time, which is why their latencies do not add up (see [Latency budget](#latency-budget)). "Scatter, hedged" means the gateway sends the query to every shard that holds part of the scope and, if one shard is slow to answer, sends a duplicate request to a replica and takes whichever comes back first.

```mermaid
sequenceDiagram
    autonumber
    participant C as Caller
    participant G as Gateway
    participant A as Authorization sets
    participant Z as Zoekt shards
    participant S as Symbol index
    participant E as Elasticsearch
    C->>G: Contract request: scope, query, lanes, budget
    G->>G: Class C checks: token scope, IP rules, session
    G->>A: Cached authorization set for the caller
    A-->>G: Set and version (age reported)
    G->>G: Plan, rewrite, cost estimate
    par Lanes run in parallel
        G->>Z: Query with class A filters and caller set (scatter, hedged)
        Z-->>G: Hits and per-shard skip statistics
    and
        G->>S: definition / references lookup
        S-->>G: Symbols and reference counts
    and
        G->>E: Work-items lane
        E-->>G: Ranked work items
    end
    G->>G: Rank fusion by position, budget cut, packing
    G-->>C: Lanes, completeness block, coverage record
```

Figure 1. One interactive request, and where the 500 ms p95 goes.

## Authorization inside the index

This is the riskiest change in the plan and the one this document has to be most precise about. The requirement is not simply to filter inside the engine. It is that the engine evaluates a predicate exactly equivalent to what Rails would decide for this caller, or the response says it did not.

{{< note >}}
**In plain terms: filtering inside the index versus after it.** You may see 100 of a group's 2,000 projects. Filtered after: the engine finds 1,000 matches everywhere, we discard the 900 you cannot see, and the count you saw was wrong, the second page is mysteriously short, and a defect in the discard step could expose content. Filtered inside: the engine only ever looks at your 100 projects, the count is true, and there is no discard step to get wrong.
{{< /note >}}

GitLab's authorization rules live in the monolith, are expressed partly in code, and are being extracted into a dedicated service by a separate effort. Some rules are set membership (is this project in the list of projects you may read?); some depend on the request (which IP address did it come from, what can this token do?); some depend on state the index cannot see. Treating them all as set membership is how a filter defect exposes content. The design therefore names three rule classes and treats each differently.

| Class | Examples | Where evaluated | Exactness |
| --- | --- | --- | --- |
| A. Index-native | Project visibility level; group ancestry through traversal IDs; repository and feature access levels; archived and pending-deletion state | As filters inside the engine, from fields written at index time and updated through the change log | Exact |
| B. Materialized per caller | Direct, inherited, and shared-group memberships with code-read access, as GitLab already materializes in `project_authorizations` | The caller's authorization set is materialized, cached at the gateway as a compact set, and pushed into the engine query; refreshed on authorization change with the same 60 s objective as index removals | Exact while the set is fresh; set age is reported |
| C. Request- or context-dependent | IP restrictions on groups; token scopes; SAML session enforcement; 2FA enforcement; banned or blocked users; admin mode; custom roles with fine-grained code permissions; external users | At the gateway before any engine is asked: deny, or narrow the scope, or fold into the materialized set at materialization time | Exact when the rule can be reduced to a scope change; otherwise the response degrades to superset-filter-plus-redact and reports `authorization: post_filtered` |

A few terms in the table. Traversal IDs are how GitLab stores each group's ancestry: a list of IDs from the top-level group down, so "everything under group 42" becomes a simple prefix match that an engine can apply as a filter. Materialized means computed ahead of time and stored, rather than worked out on every request; GitLab already keeps a table (`project_authorizations`) of which users may access which projects, and the plane reuses it. A superset filter is a deliberately loose filter that may let through a few results the caller cannot see, which is why it must be followed by a redaction step.

Rules that are discovered not to fit any class are added to a published residual list, and callers subject to them always receive post-filtered, approximate counts, stated as such. The one failure mode this design rules out is silence: every response says how its permissions were evaluated.

The flow below shows the decision path for one request. Class C rules are checked first, at the gateway, because they can deny the request outright or narrow its scope. Then the gateway checks whether the caller's materialized set is fresh. If it is, and no residual rule applies, the engine gets exact filters and the response says so. If not, the response falls back to the loose filter plus redaction, and says that too.

```mermaid
flowchart TD
    R["Request at gateway"] --> C{"Class C: request-dependent rules"}
    C -->|deny| X["Refused"]
    C -->|narrow or pass| B{"Class B: caller's materialized set fresh?"}
    B -->|yes| Q["Engine query: class A filters + caller set"]
    B -->|"stale beyond objective, or residual rule applies"| Q2["Engine query with superset filter, then redaction"]
    Q --> L["Location-level evaluation over the deduplication side table"]
    Q2 --> L
    L --> O1["completeness.authorization = exact, true counts"]
    Q2 -.-> O2["completeness.authorization = post_filtered, approximate counts"]
    RL["Published residual list"] -.-> Q2
```

Figure 2. Permissions inside the index: three rule classes, one rule against silence.

Four further requirements:

- **Location-level evaluation.** Once content is deduplicated, one physical document maps to many (project, path, ref) locations. The predicate is evaluated per location, and any count ("also present in N repositories") is computed over locations the caller may see. Otherwise a private repository's existence leaks through a count.
- **Shadow before cutover.** Both paths run in production on every query for at least 30 days. Any divergence is a Severity 1 incident (GitLab's highest incident severity), and the early signal is any non-zero divergence in the first two weeks.
- **Differential testing beyond shadow.** Shadow traffic tests the queries people actually run; it never exercises a rule class nobody hits. Property-based tests generate random membership graphs (groups, shared groups, custom roles, IP rules, token scopes) and compare the engine's answer with Rails' on each. That is what finds the class C rule nobody enumerated, it runs in CI, and it costs a fraction of the shadow harness.
- **Dependency, not blocker.** The authorization-extraction effort is the eventual single source of rule definitions, and it has not committed to providing the interface described below. The plane consumes that interface if it arrives and does not wait for it; in the meantime, class C is enumerated by hand with the authorization architecture group and tested against the same shadow harness.

What the plane asks of that effort is one call that returns rules as data for a caller and a scope: ask for a permission, a group, and a user, and get back the conditions to apply, for example the projects to exclude and the flags that narrow the query. Three properties make the answer usable here. Rules come back as data rather than as code to run, because the engine cannot run GitLab's policy code. The answer carries a version or freshness stamp, so a response can report the age of what it filtered on. And a rule that cannot be expressed as a filter says so explicitly, so the plane degrades to post-filtering and reports it rather than guessing. The authorization and Knowledge Graph groups call this rules-as-data interface the AST, and the most recent discussion, the "Long term" section of [the Knowledge Graph permissions thread](https://gitlab.com/gitlab-org/orbit/knowledge-graph/-/work_items/992#note_3888509469), records interest but no commitment. This paragraph is an ask of that effort, not a plan of record.

Evaluating a class C rule means a request from the gateway into the monolith, and so does redaction on the post-filtered path; with no committed replacement, this is a standing cost of the design, not a transition. That is a synchronous dependency on every request where a class C rule applies, and it is why class C has its own line in the [latency budget](#latency-budget) rather than being absorbed into the gateway's own time. Three things follow. The outcome of a class C evaluation is cached per caller and scope with a short lifetime, and its age is reported the same way the materialized set's age is. The exact path has to stay the common case, because the post-filtered path pays for redaction as well. And the share of requests that degrade to post-filtering is published, since the p95 objective depends on that share staying small.

## Indexing policy

Indexing policy is the set of decisions about what goes into the index: which branches, which files, whether identical files are stored more than once, and what to do about content the index chooses to skip.

### Which branches

Zoekt carries a 64-bit branch mask per indexed file version, so one repository's index covers up to 64 branches while storing each unique version once.

{{< note >}}
**In plain terms: branch masks.** Each stored version of a file carries 64 on-off bits, one per branch. If `config.rb` is identical on `main`, `release-1.2`, and `feature/payment-retry`, it is stored once with three bits switched on. A search scoped to `feature/payment-retry` keeps only the versions whose bit for that branch is on. This is why indexing more branches costs far less than "more branches times the whole repository": most files are the same on most branches.
{{< /note >}}

The policy for filling those 64 slots:

1. The default branch and all protected branches, always.
1. Branches matching an instance- or group-configurable release pattern (for example `release/*`, `stable-*`).
1. Source branches of open merge requests, ranked by most recent activity (commit or pipeline), filling the remaining slots.
1. Eviction is least-recently-active. A branch that is not indexed is named in `branches_not_indexed`, and a query scoped to it is served by the overlay path or, in exhaustive mode, a raw scan.

Repositories with hundreds of concurrently active branches are the stress test; `gitlab-org/gitlab`, GitLab's own largest repository, is the dogfooding case (dogfooding is GitLab using GitLab). It has on the order of a thousand open merge requests at any time, so the open-MR category alone asks for more than the whole budget of 64 slots, and eviction would run constantly. For repositories of that shape the working assumption is therefore to represent one repository as several logical Zoekt repositories partitioned by branch group, with the eviction policy above as the fallback rather than the plan. The layout is not free. Inside one logical repository the branch mask still stores each unique file version once, so extra branches within a group are nearly free; across groups that sharing is lost, so the floor is about one copy of the repository's unique content per group, a multiple of the number of groups rather than of branches. Evicting a branch clears a mask bit; rebuilding or re-partitioning a group reindexes that group's branches, bounded by the group rather than the repository. No published example of that layout is known, so [a spike in the first 90 days](https://gitlab.com/gitlab-org/search-team/team-tasks/-/work_items/304) decides it: the storage multiple per group as measured, shard count and resident memory per branch group, the cost of a group rebuild, the cost of fanning one query across a repository's groups and the latency distribution of merging the results, and whether eviction still thrashes once groups exist. The load implication is the bigger question either way: every push to an indexed branch becomes an indexing event, and on an active monorepo pushes to MR branches outnumber default-branch pushes many times over. The 90-day measurements include the event multiplier, indexer throughput, and Gitaly fetch load (Gitaly is the service that stores and serves git repositories; every indexing job has to fetch from it), and indexing is coalesced per branch (pushes within a short window produce one indexing job) before branch indexing is enabled beyond dogfooding.

### Session overlay

The overlay is an ephemeral index of only the files that differ between a working tree and the nearest indexed ref, found by a content-hash tree diff and searched together with the main index.

{{< note >}}
**In plain terms: content-hash tree diff.** Give every file a fingerprint (a hash: a short code that is identical for identical bytes). Then give every directory a fingerprint made from its children's fingerprints, all the way up to one fingerprint for the whole tree. Two trees with the same root fingerprint are identical. If they differ, compare the children and descend only into the parts that differ. Finding the changed files in a workspace of 100,000 files takes a few hundred comparisons rather than 100,000, which is how the overlay is built in about a second.
{{< /note >}}

Where the working tree lives changes everything about its data flow, so the design names the topologies explicitly:

- **A. Agent Platform sandbox.** The working tree already lives in GitLab-controlled compute. The overlay is built and searched inside that boundary, never persisted beyond the session, and discarded at session end. No new data flow is involved, which is why it comes first.
- **B1. IDE, local merge.** The developer's working tree is on their machine. The IDE extension or language server searches the dirty files locally and merges those hits with the plane's results client-side. No source leaves the machine. This is the default for IDE surfaces.
- **B2. IDE, uploaded overlay.** Dirty-file diffs are uploaded to build a server-side overlay. This is a new data flow from a customer device to GitLab and is not in scope until it has completed privacy, legal, and residency review and has an explicit opt-in; it is listed here so nobody assumes it is implied by A or B1.

In every topology the overlay is treated as the most sensitive content the plane handles: uncommitted work is where credentials and half-finished secrets live. Overlay content is never written to a durable index, is subject to the same secret-detection redaction Duo already applies, and is never included in any log.

```mermaid
flowchart LR
    subgraph A ["A. Agent Platform sandbox: comes first"]
        WA["Working tree in GitLab-controlled compute"] --> OA["Overlay index built in the sandbox"] --> GA["Gateway merges overlay with main index"]
    end
    subgraph B1 ["B1. IDE, local merge: IDE default"]
        WB["Working tree on the developer machine"] --> LB["Local search of dirty files"]
        GB["Plane results from the main index"] --> MB["Merged in the IDE; no source leaves the machine"]
        LB --> MB
    end
    subgraph B2 ["B2. IDE, uploaded overlay: deferred pending review"]
        WC["Working tree on the developer machine"] -. "diffs leave the machine" .-> OC["Server-side overlay"]
    end
```

Figure 3. Session overlay: where the working tree lives decides the data flow.

### Deduplication

Zoekt's shards are per repository, so a library vendored into 200 repositories is indexed 200 times, and branch masks cannot help across repositories. Deduplication means a content-addressed layout: documents keyed by a content hash, with a side table recording every (repository, path, ref) where that content appears.

{{< note >}}
**In plain terms: deduplication.** Two hundred repositories each carry a copy of the same library, so today we index the same files two hundred times and show them two hundred times. Deduplication fingerprints each file by its content, stores one copy per fingerprint, and keeps a side table of where that fingerprint appears: which repositories, paths, and branches. A search hits the file once, and the result says "also present in 213 other repositories." The side table is also where a permission check can ask, cheaply, whether any of those places is one the caller may see.
{{< /note >}}

```mermaid
flowchart LR
    subgraph today ["Today: one shard set per repository"]
        RA["Repository A shard: vendor/lib.rb"]
        RB["Repository B shard: vendor/lib.rb"]
        RC["Repository C shard: vendor/lib.rb"]
        RN["... about 200 more copies of the same content"]
    end
    subgraph proposed ["Proposed: documents keyed by content hash"]
        DOC["One indexed document per content hash"] --> ST["Location side table: (repository, path, ref) x 213"]
        ST --> PP["Permission predicate evaluated per location"]
        PP --> CNT["also_in_visible_locations = count over locations the caller may see"]
    end
    GATE["Gate: duplication ratio measured on a 2% blob sample"] -.-> proposed
```

Figure 4. Index layout: per-repository shards versus content-addressed documents.

It is an index-format change, in effect a fork of the Zoekt index layout that upstream does not have, and it must be designed together with location-level authorization because the side table is where the permission predicate is evaluated. It is gated on the duplication ratio measured in the first 90 days on a 2% sample of blobs. The sample is drawn across projects rather than uniformly over blobs, because duplicates arrive in clumps (forks, vendored directories) and a uniform sample can miss or overweight them, and the result is reported with a confidence interval. GitHub published 115 TB of content holding 28 TB of unique content, roughly four to one \[8\]. If GitLab.com's ratio is near that, fund the layout and build it in the open with upstream; if it is near one, buy disks and revisit yearly.

### Skip accounting

The 1 MB file limit, the 20,000-trigram limit, and the 500,000-file project limit are configuration, and raising them is not free: very large or high-entropy files (minified JavaScript, generated code, data files, anything with an unusually large number of distinct three-character fragments) inflate the index and slow every query. Reporting what was skipped is free. Upstream Zoekt records skip reasons at index time and returns per-search statistics; confirming that GitLab's Zoekt build and search API surface them is a 90-day item, and the completeness report is built on top of them.

## Symbols

The symbol index is a lookup table built from SCIP output \[1\]: where each symbol is defined and every place it is directly referenced, answering `definition:`, `references:`, and `implements:` in one hop. It is not a graph and does not model relationships beyond direct reference. ("One hop" means one step: where is this thing, and who uses it directly. Following the chain onward, through services and pipelines and owners, is a multi-hop question and belongs to the Knowledge Graph.)

The hard part is not the lookup; it is the supply of SCIP data. Precise indexers are per language and generally need the project's dependencies resolved, which means a CI job per project and real compute and flakiness. Coverage will be near zero unless there is a default-on path. The design therefore has three sources, and every symbol result carries its precision tier in provenance:

1. Existing code-intelligence artifacts uploaded from CI, where projects already produce them.
1. Syntactic indexing run server-side on indexed content for a set of languages, producing SCIP without a build. Lower precision, zero setup, and enough to make every identifier a link and to compute reference counts for static ranking. (Syntactic means the indexer reads the code's structure without compiling it; it can tell a definition from a use but may confuse two things with the same name across packages. A precise indexer resolves names fully.)
1. Precise indexers through CI templates that projects opt into, upgrading their tier.

The Knowledge Graph already holds cross-project definitions and import-level references from the default branch. Two teams maintaining two SCIP-derived stores is the wrong outcome. The decision this document requests is a single SCIP symbol store with a single owning team, consumed by both the plane (one-hop lookups, per-push freshness, all indexed branches) and the graph (relationship queries). The plane's requirements on that store are per-push freshness, branch awareness, and location-level permission evaluation; if the shared store cannot meet them, the plane hosts it and publishes it for the graph to consume.

## Freshness, the change log, and removals

The index is a second copy of everything ever pushed, so removal matters as much as addition: a deleted repository, a project made private, a force push that removes a leaked key, a revoked membership. Today removals propagate on four independent schedules and no removal lag is published. (Lag here means the time between the event, say a push, and the moment search reflects it.)

The change log is an ordered, durable record of index-relevant events (push to an indexed ref, ref created or deleted, visibility or feature-access change, project deleted or transferred, blob unreachable after a force push, authorization change), consumed by every indexer and by the authorization-set cache. Think of it as one shared to-do list that every index reads from, instead of four indexes each watching for changes in their own way.

Its implementation is the existing Zoekt task queue, generalized: an ordered outbox in the Zoekt orchestrator's own PostgreSQL database rather than on the main GitLab.com primary. (The orchestrator is the GitLab component that schedules indexing work for the Zoekt fleet. An outbox is a plain database table that records events in order for other components to read; it needs no new software to run.) That queue sits on the main primary today at about 24 inserts and 50 updates per second and about 27 million rows \[2\]. Branch indexing multiplies that write rate by the measured event multiplier, so moving the queue off the main primary is a prerequisite, and a conversation with the Database team, before branch indexing leaves dogfooding. Three properties are required of the log, and all three are missing today \[2\]:

- Every task carries the commit it should index, so indexing is idempotent and content-addressed rather than "whatever the repository holds when the task runs."
- Every task carries a lane. Interactive work runs before bulk work and bulk work is never starved, so a group rename that fans out across a hierarchy cannot queue a developer's push behind it.
- Requests for the same repository coalesce onto one queued task, without ever making it run later than the newest request asked for.

Additions and removals carry the same 60 s p99 objective, both lags are published beside latency, and both appear in the coverage record. The removal path itself is measured in the first 90 days: whether a blob removed by a force push leaves results before compaction folds the delta shards. (When a push changes a few files, the indexer writes a small delta shard for just those files and layers it over the existing ones; compaction later folds the layers back into one shard. Both are described under [Capacity, sizing, and hardware](#capacity-sizing-and-hardware).) If a removed blob lingers until compaction, file-level tombstones, markers in a delta shard that say "this file is gone," become a Phase 2 format change, designed together with the content-addressed layout so there is one fork surface rather than two.

```mermaid
flowchart LR
    P["Push to an indexed ref"] --> LOG[("Change log")]
    V["Visibility or feature-access change"] --> LOG
    D["Project deleted or transferred"] --> LOG
    F["Force push: blob no longer reachable"] --> LOG
    M["Membership or role change"] --> LOG
    LOG --> Z["Zoekt indexer"]
    LOG --> S["Symbol indexer"]
    LOG --> E["Elasticsearch indexer"]
    LOG --> SEM["Semantic indexer"]
    LOG --> AC["Authorization-set cache"]
    Z --> T1[["Freshness lag: log timestamp to searchable"]]
    E --> T1
    AC --> T2[["Removal lag: log timestamp to gone or revoked"]]
    Z --> T2
```

Figure 5. One change log, one freshness lag, one removal lag.

## Ranking and quality

Federated search systems built at scale share one rule: scores from different engines are not comparable, and blending them produces a list nobody trusts.

{{< note >}}
**In plain terms: why raw scores do not blend.** Zoekt might score a hit 0.92, the symbol index 17.3, and Elasticsearch 4.1. Those numbers live on different scales and mean nothing side by side. Reciprocal rank fusion ignores the scores and uses positions: a result that came first in one list and third in another gets 1/(60+1) + 1/(60+3), and the merged list is sorted by that sum. It is crude, it is fair across engines, and it is the only blending the plan allows outside the planner.
{{< /note >}}

The plane returns lanes (code, symbols, work items) each ranked by its own engine. Fusion happens in exactly two places: by rank position (reciprocal rank fusion), never by raw score, when a single list is unavoidable; and in the planner when a human asked a question rather than typed a query. The gateway's merge step is a router with a budget, not a scoring model.

One optional stage sits outside that rule and outside the interactive budget. For `kind: question` queries on the Duo agent lane, an existing (pre-trained) cross-encoder reranker (a model that reads the query and one candidate together and scores how well they match) may reorder the top 50 candidates, running where Duo's models already run, under the agent lane's own deadline rather than the 500 ms interactive budget, gated on a measured precision@5 uplift, and unavailable where the AI gateway (the GitLab service that brokers calls to models) is not deployed. It is inference under Duo's existing terms, not training.

Within the code lane, two signals are added: BM25F, which upstream Zoekt has supported since 2025 \[3\] and whose presence and status in GitLab's Zoekt build is a 90-day configuration check, and static rank from reference counts held by the symbol index. (BM25 is the standard formula for ranking documents against a text query: a term counts for more when it appears often in a document, when it is rare across the whole corpus, and when the document is short. The F means fielded: a match in the filename or a symbol name is weighted more heavily than one buried in the body.) Signals available only to the system of record (recent merge activity, CODEOWNERS ownership, incident-closing changes, pipeline status on the searched branch) are candidates for later phases and are listed so their data can be preserved.

Quality is measured before anything ships:

- A golden set of a few hundred real queries with hand-marked answers, built from GitLab's own public repositories, synthetic queries, and design-partner data under signed agreements, so labelers never see customer code they are not entitled to.
- Weekly evaluation of recall@10 and precision@5 per lane, with no-regression as the cutover condition.
- Production interleaving for ranking changes. (Interleaving shuffles two rankers' results together for the same user and counts which ranker's results get used. It detects small ranking differences far faster than showing each ranker to half the users.)
- An agent gate: the agent lane's precision@5 must clear a threshold on Duo's evaluation harness before any agent traffic is routed to it, because retrieval below a precision bar makes agents worse \[4\]. The threshold is set from the baseline and published with the evaluation.

## Agent interface

The plane exposes three MCP tools, `find`, `fetch`, and `symbol`, with batching so several lookups are one round trip and a token budget on every call. Descriptions are written for an agent choosing between this catalog and the Knowledge Graph's: these tools find; those explain connections. Every span carries provenance; an "instruction-like content" flag is added on the way out, because the plane is the one choke point through which everything an agent reads passes, and screening there is cheap while screening inside every agent is not. (The flag marks text that reads like instructions to a model rather than like code, the raw material of prompt-injection attacks, so the agent can treat it with suspicion.)

Agents write worse queries than people (a regular expression with no literal gives a trigram index nothing to narrow with, so the engine has to scan every document) and never get tired. The gateway therefore has per-caller budgets, fair-share scheduling per tenant (no single customer's agents can starve another's queries), a query cost estimate before execution with expensive shapes rewritten or refused, and audit events for service-account queries. Exhaustive mode is never available interactively.

## Exhaustive mode

Exhaustive mode is the only path that touches raw files. It runs as a queued background job with per-namespace concurrency limits and an explicit Gitaly fetch budget, writes its results to an export artifact with the coverage record attached, reports progress and an estimate, and can be canceled. Instance administrators can cap its scope. It streams every indexed match first and scans skipped files second, so partial results are useful before the job completes.

The job has to outlive its worker. Sidekiq, the background queue GitLab runs today, is not crash safe, so a lost worker would mean a lost scan and a coverage record that quietly says less than it should. The requirement therefore sits on the job rather than on the framework: progress is checkpointed per scope unit so a restart resumes where it stopped, the ticket shows the job's state, and a job that cannot finish is reported as incomplete instead of disappearing. A durable, resumable background framework would replace the checkpoint table (the Data Insights Platform with NATS is one candidate); until one exists, the checkpoint table does the work.

## Capacity, sizing, and hardware

Public figures only; fleet counts, node shapes, costs, and traffic volumes are on the [internal evidence page (internal only)](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/telescope/). This section answers a question every reviewer should ask: is the design sized for the data we have, the hardware we can buy, and the growth we should expect? It starts with where GitLab.com stands, sets that against the systems that define the category, and then draws conclusions.

{{< note >}}
**In plain terms: the storage and memory words used below.** A shard is one file of index on disk. Memory-mapped means the operating system loads parts of that file into RAM as they are needed and keeps the frequently used parts there, so a "hot" shard behaves as if it lived in memory and a "cold" one costs a disk read. Network-attached disk (`pd-balanced` on Google Cloud) is storage reached over the network; local SSD is a drive physically in the machine, many times faster for the small random reads an index does. IOPS is input/output operations per second, the measure of how many of those small reads a disk can serve. Page-fault path is the moment a query needs a part of the index that is not in RAM and has to wait for the disk.
{{< /note >}}

**Where GitLab.com stands.** Exact Code Search runs on a fleet of Zoekt nodes on GKE, Google's managed Kubernetes service. Each node is a StatefulSet pod (a pod with a stable identity and its own disk) with a fixed-size persistent volume on network-attached storage (`pd-balanced`), running one Zoekt binary; primary nodes both index and serve, replicas serve only \[5\]. A namespace is assigned to one node, and sharding a single namespace across nodes is not yet supported \[5\]\[6\]. Observed index size is about 0.4 to 0.5 times repository git size (worst case 2.8 times the non-binary text) \[5\]\[7\]. A full reindex from scratch takes about 48 hours for the majority of repositories plus a several-day long tail, and the runbook notes that a full reindex of the current fleet does not overload Gitaly \[5\]. Search results are cached for five minutes \[7\].

**What the fleet does today.** Over a recent seven-day window each Rails-to-Zoekt call fanned out to about 2.23 shard searches; the webserver's own search time was p50 119 ms, p95 1,206 ms, p99 2,262 ms, with group-scope searches at a p50 of 1,176 ms against 358 ms for project scope, and no metric measures the end-to-end time of a Zoekt-served search. On the write side, the indexing task queue takes about 24 inserts and 50 updates per second on the main GitLab.com database primary, holds about 27 million rows, is served strictly first-in-first-out, and its tasks carry no commit identifier \[2\]. Request volumes are on the internal evidence page.

**Reference points.** GitHub (2023): 115 TB of content became a 25 TB index (28 TB unique) on 32 hosts of 64 cores; per-shard p99 around 100 ms; a query occupies one core for about 100 ms, so roughly 640 queries per second per host as an upper bound; ingest of 120,000 documents per second; a full reindex in about 36 hours, or 18 with delta indexing \[8\]. GitHub has since described a corpus of more than 480 TB across more than 180 million repositories \[9\]. Sourcegraph's guidance: to hold an entire Zoekt index in RAM, allocate about 2.7 times the size of all non-binary text; otherwise rely on the page cache and fast SSD \[10\]. Current storage-optimized cloud hardware on the platform GitLab.com runs on offers up to 176 vCPUs, 1.4 TB of RAM, and 36 TiB of local SSD per VM, 72 TiB on bare metal, with millions of IOPS \[11\].

The diagram contrasts today's node model with the proposed one. Today, one node does everything for the namespaces assigned to it. Proposed, a pool of serve-only replicas answers queries, each namespace is spread over several nodes, and indexing happens in its own pool.

```mermaid
flowchart TB
    subgraph now ["Today"]
        R1["Rails wrapper"] --> N1["Node 1: indexer + webserver, namespace X, network disk"]
        R1 --> N2["Node 2: indexer + webserver, namespace Y, network disk"]
        R1 --> N3["Node N: one namespace per node"]
    end
    subgraph plan ["Proposed"]
        GW["Gateway: scatter-gather, hedging, budgets, fusion"] --> SP["Serving pool: replicas on local SSD, each namespace spread across several nodes"]
        IX["Indexing pool: builds shards from Gitaly and the change log"] --> SP
    end
```

Figure 6. Fleet topology: hardware is not the constraint, topology is.

**What the numbers say.**

1. **Hardware is not the constraint; topology is.** The entire current index would fit on a handful of storage-optimized nodes with room for two replicas. RAM across such a fleet could hold a hot set larger than any plausible measured heat. CPU is the thinner margin: at the measured mean of 248 ms of core time per shard search (GitHub publishes about 100 ms), a 16-core node saturates near 60 shard searches per second; the fleet's aggregate capacity is far above today's load, but a namespace pinned to one node saturates at that node's 60, which is exactly where agent traffic concentrates \[2\]. The binding constraints are architectural: network-attached storage on the page-fault path, a namespace pinned to a single node, indexing and serving on the same node, and the Rails wrapper.
1. **Single-node namespaces cap the tail.** A large enterprise namespace's every query runs on one node, and that customer's agents concentrate on that node. Sharding a namespace across nodes, with scatter-gather in the gateway (send the query to every node holding part of the namespace, gather the answers), is a prerequisite for the p95 objective at organization scope and for per-tenant fair share. [Goal G2](/handbook/engineering/architecture/design-documents/telescope/#goals) is therefore measured on the largest namespaces, not the median. The unit of placement in Phase 1 is a namespace's shard set spread across several nodes, and it is an abstraction in the gateway's routing table because the Phase 2 layout decision may change the key (see the decisions requested under [Design and implementation details](/handbook/engineering/architecture/design-documents/telescope/#design-and-implementation-details)). Splitting by range does not help when the heat is one repository, so hot monorepos need intra-repository parallelism or branch-group partitioning regardless, as [Which branches](#which-branches) already contemplates.
1. **Split reads from writes.** Branch indexing multiplies indexing events. Queries are served only from serve-only replicas; indexing runs in its own pool and publishes shards. Hot namespaces get at least two serving replicas, which also gives hedged requests something to hedge to.
1. **Local SSD for serving; object storage for durability and distribution, never for query-time tiering.** Two questions are easy to conflate: where the durable copy of a shard lives, and whether cold shards should be read from cheap storage at query time. The second answer is no ([lesson 7 of the lessons carried in](#appendix-lessons-carried-in)). The first is a Phase 2 decision request: today a lost node is reallocated and reindexed from Gitaly, which sits badly beside a 48-hour rebuild and a 60-second removal objective; with compacted shards (finished shards; see point 7) in an object-storage bucket, a lost node is a download in minutes and a new replica needs no Gitaly traffic. Fresh delta segments (the small shards written for recent pushes) must bypass the bucket and go directly to serving replicas, or push-to-searchable pays an upload and a download. This is placement logic around Zoekt, not a format change, so it does not grow the fork. Self-managed: object storage is already an optional GitLab dependency (artifacts, LFS, uploads) and local-disk mode stays the default. Dedicated: an in-region bucket.
1. **Cache by index generation, not by clock.** A five-minute result cache cannot coexist with a 60-second freshness objective. The gateway caches by (query, scope, authorization-set version, index generation), invalidates on indexing events, and reports `cache_age` in the completeness block. (An index generation is a counter that advances every time the index changes, so a cached answer is reused only while the index it came from is still current.)
1. **Rebuild time becomes a target.** Majority of repositories in 24 hours and the long tail in 72, by parallelizing within large repositories and bounding the work with an explicit Gitaly budget; change-log replay handles incremental recovery so a full rebuild is rare.
1. **Compaction becomes deterministic.** Probabilistic force-reindexing to bound memory-mapped shard handles is replaced with a maximum delta-shard count per repository and scheduled compaction, with handle counts measured, because branch indexing will raise shard churn. (When a push changes a few files, the indexer writes a small new shard for those files and layers it over the old ones rather than rebuilding everything. Those layers pile up and slow queries, so a periodic compaction folds them back into one shard. Today that happens by rolling a random dice on each indexing task; the plan replaces the dice with a rule, and a compaction-debt measure, delta shards outstanding per repository, joins the SLO table.)

**Sizing model.** Parameters are measured in the first 90 days; the model is stated so the measurements have somewhere to go.

| Quantity | Model | Inputs to measure |
| --- | --- | --- |
| Index size | I = r × G, where G is the git size of indexed repositories and r is observed at 0.4 to 0.5; with branch indexing I × (1 + b); with deduplication I × (1 − d) | r per repository size class; b (expected 0.05 to 0.15); d from the 2% blob sample |
| RAM for the serving pool | ≥ H ÷ 0.8, where H is the hot set (index bytes touched in 24 hours) | H from the shard-heat measurement |
| Query capacity | QPS ≈ cores ÷ t, with t the core time per shard search: measured mean 248 ms on GitLab.com (GitHub publishes about 100 ms); for a namespace pinned to one node, that node's cores bound that customer's QPS, about 60 per second on a 16-core node | t after sharding and local SSD; per-node CPU skew; fan-out ratio (2.23 shard searches per request today) |
| Agent load | Q = tasks per day × searches per task × peak factor | Duo task volume; searches per task from traces (expected to fall once budgets are in the contract); peak factor from the traffic measurement |
| Indexing events | E = default-branch pushes × multiplier m from branch indexing, coalesced per branch | m per repository size class |

**Growth.** Industry corpora have grown quickly: GitHub's described corpus went from 115 TB in 2023 to more than 480 TB in 2026 \[8\]\[9\], and AI-assisted development is raising commit volume. Planning uses three scenarios. Values are multiples of today's index; the internal evidence page carries the absolute numbers.

| Scenario | 1 year | 3 years | 5 years | 5 years with branch indexing (b = 0.10) and deduplication (d = 0.40) |
| --- | --- | --- | --- | --- |
| 25% per year | 1.25× | 1.95× | 3.05× | 2.0× |
| 40% per year | 1.40× | 2.74× | 5.38× | 3.55× |
| 60% per year | 1.60× | 4.10× | 10.5× | 6.9× |

Trigram selectivity degraded for GitHub at hundreds of terabytes of content \[8\]. (Selectivity is how much a trigram narrows the search. Common fragments such as `the` or `for` appear in almost every file, so once a corpus is large enough their lookup lists are enormous and intersecting them narrows almost nothing; the index stops doing its job.) Under the 60% scenario without deduplication, GitLab.com's index approaches that order within about five years; with deduplication it stays clear of it beyond the planning horizon. That is why the engine checkpoint sits in Phase 3 and why deduplication is gated on a measurement.

## The gateway

The gateway is its own service, deployed with the serving pool, not code inside the Rails monolith. Its job on every request is the loop the [request lifecycle](#the-request-contract) shows: evaluate the request-dependent authorization rules, scatter the query across the shards that hold the scope, hedge the slow ones, and merge lanes under a budget. Running that loop inside Rails would put the monolith's own per-request cost on the path the [latency budget](#latency-budget) protects; the budget treats a call into the monolith as the expensive hop, which is only coherent if the gateway itself is not one.

For packaging, the gateway ships in the same deployment unit as the search stack GitLab already distributes: the `gitlab-zoekt` chart and operator for self-managed, and the same unit on Dedicated. Running the search stack is the hosting decision; there is no second service to install or size separately.

The gateway owns no state that cannot be rebuilt from somewhere else:

- **Result cache: ephemeral by construction.** Keyed by (query, scope, authorization-set version, index generation), so a restart means a cold cache and slower answers for a short while, never recovery or migration.
- **Routing table: a projection, not the source.** The authoritative record of namespace-to-shard placement belongs to the indexing control plane, stored with the index metadata; the gateway refreshes its copy from there.
- **Budgets and counters: the store rate limiting already uses.** The limits themselves stay defined in the monolith, and the gateway consumes them as data; it reads limits, it does not redefine them.
- **Exhaustive-mode queue: not the gateway's.** Exhaustive requests are enqueued into existing background processing on the serving side; the gateway enqueues the job and returns a ticket. The job is checkpointed and resumable, as [Exhaustive mode](#exhaustive-mode) describes.

Two interactions follow the same pattern. Authorization: class C evaluation and redaction are calls into the monolith with no committed replacement, as [Authorization inside the index](#authorization-inside-the-index) states, and the latency budget carries that hop as its own line. Billing: the gateway emits per-caller, per-lane usage events into the existing usage-data pipeline; it meters, and it does not own billing logic.

## Latency budget

A p95 objective is only credible as a budget allocation, and this one is not met today: inside the Zoekt webserver alone, p95 is 1,206 ms and the mean core time per shard search is 248 ms, so the code lane's allocation below is about 2.5 times tighter than today's mean before the tail is counted \[2\]. The table therefore shows two things: what each stage is allowed, and what it measures today where a number exists. The right-hand column names the change that closes each gap; the G2 gate, measured on the largest namespaces, decides whether it did. Stages that run at the same time are listed once and do not add to the total. The envelope is measured at the gateway. Callers that reach it through Rails, today the search UI and GLQL, add a Rails hop that the plane does not control and that sits outside this table; that is one reason the design wants those surfaces on the contract directly over time. Interactive code query, organization scope, measured at the gateway:

| Stage | Budget (ms) | Measured today | What closes the gap |
| --- | --- | --- | --- |
| Ingress, TLS, routing to the owning Cell | 30 | Not measured end to end | Cells router, not the plane |
| Class C authorization checks (a call into the monolith; no committed replacement) and cached authorization-set lookup | 10 | Rails adds at least 141 ms mean per call, most of it per-request authorization computation \[2\] | Materialized, versioned authorization sets cached at the gateway; set refreshed asynchronously; age reported. Warm path only: a cold gateway or a just-invalidated set pays a materialization against the monolith, covered under SLOs and observability |
| Planning, rewrite, cost estimate | 10 | Not present today | Expensive shapes refused here |
| Code lane: scatter-gather across the namespace's shards, hedged | 250 | Webserver mean 248 ms per shard search; p95 1,206 ms; group scope p50 1,176 ms against project scope 358 ms; 2.23 shard searches per request; connection setup and timeout handling in the Rails client add to the tail \[2\] | Namespace sharding so one query's shards run in parallel on several nodes; local SSD off the page-fault path; connection pooling; a 100 ms per-shard deadline; hedge to a replica at 60 ms; per-node circuit breakers; cost-based admission |
| Symbol lane and work-items lane | run in parallel | Not present; not measured | 30 ms and 150 ms; not additive |
| Rank fusion, budget cut, packing, completeness | 30 | Rails redaction and rendering today, inside the 141 ms above | Reciprocal rank fusion only; no model in this path |
| Serialization and response | 20 | One materialized JSON body today | Streaming where the caller supports it |
| Reserve for tail effects | 150 | | Cold pages, GC pauses, replica failover |
| Total | 500 | Webserver-only p95 today: 1,206 ms | |

## SLOs and observability

An SLI (service level indicator) is something we measure; an SLO (service level objective) is the target we hold it to. The objectives below follow from the sizing and latency budget in the two sections above. They are engineering objectives, not contractual service level agreements. The table lists each indicator, where it is measured, and what it means for the design. Cold starts and mass invalidation count against the error budget rather than being excluded from it. The result cache is ephemeral by construction, so a cold gateway answers correctly and more slowly; the authorization set is the one that must not stampede, so it is refreshed asynchronously with one in-flight refresh per caller.

| SLI | Measurement point | Objective | Notes |
| --- | --- | --- | --- |
| Interactive latency | Gateway, per lane, organization scope | p50 ≤ 200 ms, p95 ≤ 500 ms; p99 published | Inside a scope and load envelope defined from the 90-day baseline; hedged requests to replicas for the tail. Baseline inside the webserver: p50 119 ms, p95 1,206 ms, p99 2,262 ms \[2\] |
| Freshness lag | Push accepted to searchable on the indexed ref | p99 ≤ 60 s | Published per engine until the change log exists, then once |
| Removal lag | Deletion, visibility change, or force-push to gone; authorization change to set refreshed | p99 ≤ 60 s | Both appear on the coverage record |
| Availability | Gateway success rate for interactive requests | Aligned with GitLab.com's published availability targets | Degradation reported per engine, never silent |
| Completeness | Share of responses with a fully populated completeness block | 100% | A correctness invariant; a missing field is a bug |
| Authorization divergence | Shadow comparison, index-evaluated versus Rails | 0 | Severity 1 on any divergence |
| Result quality | Golden-set recall@10 and precision@5 per lane | No regression at cutover; agent gate before agent traffic | Weekly report |
| Agent efficiency | Tokens-to-correct-context and rounds on Duo evaluations | −25% tokens on resolved tasks | Phase 1 exit criterion |
| Rebuild time | Full re-index from nothing | Measured and published; replay from the change log is how it becomes hours | About 48 hours plus a long tail today; a download from object storage is how a lost node stops needing it |
| Compaction debt | Delta shards outstanding per repository | Bounded by the per-repository maximum; published | Rises before query latency does |
| Query mix | Share of navigational, exploratory, and structural queries | Measured | Decides where to invest: instant jump-to-one-result if most queries are navigational, ranking quality if most are exploratory |
| Cold or stale authorization set | Share of interactive requests served before the caller's set is materialized, or on a set past its freshness objective | Measured and published | Rises on cold starts and mass invalidation; the number that says whether one in-flight refresh per caller is enough |

## Security and threat model

A threat model lists the ways the system could be attacked or fail in a way that exposes data, what stops each one, and how we would check that the protection works. The mitigations are design requirements for the proposed system, not descriptions of current behavior.

| Threat | Mitigation | Verification |
| --- | --- | --- |
| Authorization bypass through a filter defect | Three rule classes with a published residual list; location-level evaluation; 30-day shadow comparison; Severity 1 on divergence | Shadow harness in production; AppSec review before cutover |
| Cross-tenant inference through deduplication (counts or hashes revealing that a private repository contains known content) | Counts computed only over visible locations; hashes never surfaced; side table evaluated inside the engine | Test suite with mixed-visibility fixtures |
| Prompt injection through retrieved content | Provenance labels (fork, non-member author, generated, vendored, overlay) and an instruction-like content flag on every span | Red-team set in the evaluation harness |
| Pathological queries (regex without literals, catastrophic backtracking) | Cost estimate before execution; rewrite or refuse; per-query timeouts; hedging never retries an expensive shape | Load tests with agent-generated query logs |
| Resource exhaustion through MCP or exhaustive mode | Per-caller budgets; per-tenant fair share; exhaustive mode queued with Gitaly budgets and concurrency caps | Load model from the 90-day agent-traffic measurement |
| Secrets in overlays and logs | Overlays ephemeral, encrypted in transit and at rest, never durably indexed, never logged; existing secret-detection redaction applied; query logs classified under GitLab's data classification standard with retention and redaction to match | Privacy and security review of the logging design before any collection |
| Stale authorization | Authorization-set refresh under the 60 s objective; set age reported in completeness | Removal-lag SLI |
| Untrusted SCIP artifacts | CI-produced artifacts trusted only for the project that produced them; server-side syntactic indexing runs on indexed content only | Provenance carries precision tier and source |
| Service-account misuse of MCP tools | Token scopes evaluated at the gateway; audit events; budgets | Audit event coverage test |

## Privacy and data handling

This plan does not change GitLab's published position on AI data usage, which states that GitLab does not train generative AI models and describes how Duo retains and protects input and output \[12\]. Specifically:

- No model training is in scope. Any future proposal to train a retrieval or ranking model would be a separate design document, would require updating the published AI data-usage documentation before any collection for that purpose, and would complete privacy and legal review first. Nothing in this plan assumes it.
- Quality measurement uses data GitLab is entitled to use: GitLab's own dogfooding data, where GitLab is the customer; aggregated or de-identified usage metrics through the existing telemetry path and its existing controls; and customer data only where a customer has enabled the existing extended logging for Agent Platform workflows or has a signed design-partner agreement.
- Query logs contain code. They are classified under the [data classification standard](/handbook/security/policies_and_standards/data-classification-standard/), retention follows that standard, secrets are redacted, and the logging design is reviewed by Privacy and Security before collection begins.
- Overlays follow the topology rules above; the uploaded-overlay path (B2) is out of scope until reviewed.
- Provenance labels are classifications, never identities, and reveal nothing the caller could not already see.
- Residency. Every component of the plane runs within the residency boundary of the instance that owns the data, on all three deployment topologies.
- Legal review. The [Legal Risk Checklist (internal only)](https://internal.gitlab.com/handbook/legal-and-corporate-affairs/legal-and-compliance/legal-risk-checklist/) is completed at the design and plan stages of the [product development flow](/handbook/product-development/how-we-work/product-development-flow/). The uploaded-overlay topology (B2), query-log collection, provenance labeling of author membership, and the optional reranker inference are each raised there before implementation, because each touches personal data, customer content, or an AI feature.

## Glossary

- **Index manifest.** The list of (project, indexed commit, generation) behind a scope. Its digest is what `index_as_of` and the coverage record carry, because a single commit cannot describe coverage across many repositories.
- **Lane.** One engine's ranked results (code, symbols, work items, comments), returned side by side rather than blended by score.
- **Reciprocal rank fusion.** Merging lists by rank position (a result gets 1/(k + rank) from each list) rather than by raw scores, which are not comparable across engines.
- **Zoekt.** GitLab's exact code search engine: a trigram index (every three-character sequence in every file) with posting lists, memory-mapped shards on local disk, a 64-bit branch mask per file version, and ctags-derived symbols. A posting list is the list of files and positions where one trigram occurs; ctags is a tool that pulls out the names of functions, classes, and methods from source files.
- **Trigram limit, size limit, file-count limit.** Configuration in Zoekt that skips files with too many distinct trigrams (minified or generated code), files over a size threshold, and projects over a file-count threshold. Reported, not silent, under this plan.
- **Branch mask.** The 64-bit field on each indexed file version marking which branches contain it; how one repository's index covers up to 64 branches without storing a version twice.
- **Content-addressed index.** Documents keyed by a hash of their content, with a side table of every (repository, path, ref) where that content appears, so identical files are stored once across repositories.
- **Session overlay.** An ephemeral index of the files an agent or developer has changed but not committed, searched together with the main index.
- **Content-hash tree diff.** Hash every file, then every directory's child hashes, up to one root hash; descend only into subtrees whose hashes differ. How the overlay finds changed files in hundreds of comparisons rather than one per file.
- **SCIP.** An open format that language tools emit to describe a codebase's symbols precisely. The symbol index is a lookup table built from it \[1\].
- **Symbol index.** Where every symbol is defined and every place it is directly referenced. Answers `definition:`, `references:`, `implements:` in one hop. Not a graph.
- **Precision tier.** Whether a symbol result came from a precise (build-aware) indexer or a syntactic one; carried in provenance.
- **Traversal IDs.** A group's ancestry stored as a list of IDs from the root down; "everything under group 42" becomes a prefix match the engine can evaluate as a filter.
- **Authorization set.** The materialized set of projects a caller may read code in, as GitLab already maintains; cached at the gateway and pushed into engine queries.
- **Change log.** The ordered, durable record of index-relevant events consumed by every indexer and the authorization cache.
- **Zoekt orchestrator.** The GitLab component that schedules indexing work for the Zoekt fleet; its task queue is the seed of the change log.
- **Delta shard and compaction.** When a push changes a few files, the indexer writes a small shard for just those files and layers it over the existing ones; compaction periodically folds the layers back into one shard. Compaction debt is the number of layers waiting.
- **Tombstone.** A marker in a delta shard that says a file is gone, so search hides it before compaction rebuilds the shard.
- **Golden set.** A few hundred real queries with hand-marked correct answers, used to measure relevance before shipping.
- **Interleaving.** Shuffling two rankers' results for the same user and counting which get used; detects small ranking changes faster than a split test.
- **Hedged request.** Sending a duplicate request to another replica when the first has not answered within a set time and taking whichever answers first; a standard tail-latency technique \[13\].
- **Completeness block.** The part of every response that states what matched, what was returned, what was skipped and why, which engines were degraded, how permissions were evaluated, and how old the index was.
- **Coverage record.** A signed, tamper-evident summary of a search's scope and coverage at a point in time. Not an audit attestation.
- **Token budget.** A field on the request, set by the caller, bounding how many tokens the response may consume; the plane packs the answer to fit and reports what did not.
- **Context packing.** Returning the smallest set of functions that answers a question, cut to the token budget, with the signatures of the helpers they call.
- **Provenance.** Labels on every returned span: visibility, vendored or generated, author membership, age, overlay, and symbol precision tier.

## Appendix: Lessons carried in

Most of what this plan proposes has been tried elsewhere, and the failures are instructive. These are the lessons carried into the design, recorded once so the choices above have a visible rationale.

1. **Half a second, not two.** Below roughly 400 ms people stop batching their requests and start exploring \[16\]. Code search has one extra rule: it must be faster than the developer's own grep, or they use grep. Half a second at p95 is the threshold, not a stretch goal.
1. **Know your rebuild time.** A corrupt shard format, a bad indexer release, a schema change: one day a full re-index is required. Measure it, publish it beside freshness, and make change-log replay the way it becomes hours.
1. **Measure the mix before you rank.** Query logs are a large head of navigational queries (a file name, a symbol, a project: the user wants one exact result, instantly) and a long tail of exploratory ones where ranking matters. Which product this is depends on the mix, and it has never been measured.
1. **The plane is the agent's immune system.** Everything an agent reads passes through one choke point. Label fork, non-member, generated, vendored, and instruction-like content there; it is cheap at the gateway and hard to bolt on inside every agent.
1. **"Where" is followed by "since when."** The second question in every security incident is when the vulnerable version arrived and whether it shipped. Zoekt indexes the current tree. History search is Phase 3; git pickaxe in exhaustive mode is the slow, complete path meanwhile.
1. **Agents want outlines, not bodies.** A budgeted outline of two hundred files fits in a few thousand tokens; two hundred bodies do not fit at all \[17\]. Outlines by default, bodies on request.
1. **Cold storage fights the tail.** A query that touches a cold shard pays an object-storage round trip no half-second target survives. Size the hot set from measured heat; load cold shards asynchronously and say so in the completeness block.
1. **Raw scores do not blend.** A 0.92 from Zoekt, a 17.3 from the symbol index, and a 4.1 from Elasticsearch mean nothing side by side. Fuse by rank position or not at all.
1. **Precision has a threshold.** Retrieval that is fast but imprecise makes an agent worse than no retrieval \[4\]. Gate agent traffic on measured precision, not on latency alone.

## References

1. SCIP, the code intelligence protocol: [sourcegraph/scip](https://github.com/sourcegraph/scip).
1. GitLab Search team specifications and seven-day production measurements, September 2026: [gitlab-org/search-team/artifacts, `specs/`](https://gitlab.com/gitlab-org/search-team/artifacts/-/tree/main/specs) (`zoekt-query-authorization-api`, `zoekt-query-grpc-contract`, `zoekt-query-traffic-drain`, `zoekt-indexing-priority-lanes`, `zoekt-index-task-coalescing`, `zoekt-orchestrator-task-state`, `zoekt-index-freshness-metrics`) and [epic gitlab-org&23581](https://gitlab.com/groups/gitlab-org/-/epics/23581). Source of the webserver latency, Rails overhead, fan-out, and task-queue figures.
1. Sourcegraph, [Keeping it boring (and relevant) with BM25F](https://sourcegraph.com/blog/keeping-it-boring-and-relevant-with-bm25f), April 2025.
1. Chen, W., Yang, Y., Cao, Y., Lin, Y. [CodeGrep: An RL-Trained Retrieval Agent for LLM Coding Agents](https://arxiv.org/abs/2608.05886). arXiv:2608.05886, August 2026. Source of the 631K-token and 23-round figures and the precision-threshold finding.
1. GitLab runbooks, [Exact code search service](https://runbooks.gitlab.com/zoekt/): node model, namespace-to-node assignment, observed index ratio, reindex timeline, Gitaly impact.
1. GitLab epic on Zoekt sharding and replication: [gitlab-org&11382](https://gitlab.com/groups/gitlab-org/-/epics/11382).
1. GitLab documentation, [Zoekt](https://docs.gitlab.com/integration/zoekt/): storage estimation, `pd-balanced` storage class, five-minute result cache, indexing settings.
1. GitHub Engineering, [The technology behind GitHub's new code search](https://github.blog/engineering/architecture-optimization/the-technology-behind-githubs-new-code-search/), February 2023. Source of the 115 TB, 25 TB, 28 TB unique, and 32-machine figures.
1. GitHub Engineering, [Don't stop early: Case-folding source code at memory speed](https://github.blog/engineering/architecture-optimization/dont-stop-early-case-folding-source-code-at-memory-speed/), July 2026. Source of the 480 TB and 180 million repository figures.
1. Sourcegraph documentation on scaling indexed search and Zoekt memory: [Search administration](https://sourcegraph.com/docs/admin/search) and [Kubernetes scaling](https://sourcegraph.com/docs/self-hosted/deploy/kubernetes/scale).
1. Google Cloud, [storage-optimized (Z3) machine family](https://docs.cloud.google.com/compute/docs/storage-optimized-machines).
1. GitLab documentation, [GitLab Duo data usage](https://docs.gitlab.com/user/gitlab_duo/data_usage/): retention, sub-processors, and the statement that GitLab does not train generative AI models.
1. Dean, J., Barroso, L. A. The Tail at Scale. Communications of the ACM, 2013.
1. Zoekt upstream repository, [sourcegraph/zoekt](https://github.com/sourcegraph/zoekt), and GitLab's [gitlab-zoekt-indexer](https://gitlab.com/gitlab-org/gitlab-zoekt-indexer).
1. Sourcegraph documentation: [Code Search](https://sourcegraph.com/docs/code-search), [precise code navigation](https://sourcegraph.com/docs/code-navigation/precise_code_navigation), and the [MCP server](https://sourcegraph.com/mcp).
1. Doherty, W. J., Thadani, A. J. The Economic Value of Rapid Response Time. IBM, 1982.
1. Aider, [Building a better repository map with tree-sitter](https://aider.chat/2023/10/22/repomap.html).

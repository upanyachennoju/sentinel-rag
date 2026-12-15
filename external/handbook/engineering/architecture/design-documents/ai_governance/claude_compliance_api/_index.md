---
title: Claude Compliance API Ingestion
status: proposed
creation-date: "2026-08-19"
authors: [ "@hraghuvanshi" ]
coaches: []
dris: ["@nrosandich", "@khornergit"]
owning-stage: "~devops::security governance"
participating-stages: []
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

{{< engineering/design-document-header >}}

## Summary

Anthropic's Claude Compliance API exposes Claude Code session transcripts — every prompt, response and tool call — across a whole Claude Enterprise organization.

This document proposes that GitLab pull those sessions and show them in AI Governance, in the tables that already hold GitLab Duo sessions.

| | |
| --- | --- |
| In scope | Claude Code local sessions |
| Out of scope | Cowork, remote sessions, the Activity Feed. See [Non-Goals](#non-goals) |
| One session becomes | One `ai_governance_sessions` row. No Duo Workflow row is created |
| One content block (text, tool call or tool result) becomes | One `AuditEvents::AiAuditEvent` row, under `ai_claude_*` event names |
| Attached to | A top-level group, not a project |
| Requires | A Compliance Access Key from the customer |

## Problem Statement

AI governance for Claude Code means being able to see what an agent actually did: the prompts a developer sent, the responses Claude gave, and every tool call in between. GitLab records none of it today, so a compliance reviewer has nothing to look at.

### Goals

- Reuse the existing tables and UI rather than building a second set
- Show sessions and their tool calls, which is what customers ask for

### Non-Goals

| Not doing | Why |
| --- | --- |
| Cowork and remote sessions | Same endpoints, same pipeline. Adding them later changes a filter, not the design |
| Activity Feed ingestion | Metadata only, and no fit for the session model. `AuditEvents::AiAuditEvent` requires a session key, so a sessionless event is invalid rather than merely invisible, and `claude_chat_viewed` is not a session, so there is nothing to point it at without inventing rows. Also keeps the key at one scope |
| A customer-push client | The ingest endpoint exists, but it is project-scoped and an agent the customer runs is still needed. See [Alternative Solutions](#alternative-solutions). Still right for self-managed instances that block `api.anthropic.com` |
| Deletion | We never request `delete:compliance_user_data` and never delete anything at Anthropic |

---

## Proposal

The customer creates a Compliance Access Key and gives it to GitLab. GitLab stores it encrypted, polls Anthropic on a schedule, and writes into the shared AI session and audit event tables.

Ingestion lists local sessions and keeps the ones where `product_surface` is `claude_code`.

Each kept session becomes one row in `ai_governance_sessions`, the table [agreed in the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247) to hold every AI session, Duo and external agent alike. No `duo_workflows_workflows` row is created. The Governance page lists Compliance-sourced sessions next to GitLab AI Governance (GAIG) hook-sourced ones because both are `ai_governance_sessions` rows.

## Design and implementation details

### Upstream API surface

All endpoints sit under `https://api.anthropic.com/v1/compliance/*` and use an `x-api-key` header.

#### Key types

| Key | Prefix | Works here? |
| --- | --- | --- |
| Compliance Access Key | `sk-ant-api01-` | Yes. Created in claude.ai by the parent-organization primary owner |
| Console Admin API key | `sk-ant-admin01-` | No. Limited to `read:compliance_activities`, reaches the Activity Feed only |
| Claude API key | `sk-ant-api03-` | No. Rejected outright |

#### API Scopes

This design needs `read:compliance_user_data` only.

#### Endpoints used

| Endpoint | Returns |
| --- | --- |
| `GET /apps/sessions/local` | Session metadata. Filters: `created_at.gte`, `created_at.lt`, `updated_at.gte`. Ordered newest-first by `created_at`. `limit` max 500 |
| `GET /apps/sessions/local/{id}/messages` | One transcript. `order=asc` or `desc`. `limit` max 1,000 |

All requests for one parent organization share 600 requests per minute, across every key and every linked organization.

---

### Ingestion architecture

#### What we reuse

| Component | What it already does |
| --- | --- |
| The write path inside `Ai::DuoWorkflows::ProcessAuditEventsWorker` | ClickHouse buffer or PostgreSQL `bulk_insert!` on `unique_by: %i[cloud_event_id created_at]`, the `ai_audit_events_storage_enabled` gate, SIEM streaming, audit JSON log. Already resolves `namespace_id`. We reuse the logic, not the worker. See [How events are written](#how-events-are-written) |
| `ai_governance_sessions` and its GraphQL queries | One row per AI session, replicated to ClickHouse by Siphon (the tool that copies PostgreSQL rows into ClickHouse). The AI Governance page reads ClickHouse. A PostgreSQL fallback for instances without ClickHouse is [in review](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259922). Duo rows are mirrored into it from `duo_workflows_workflows`; we insert ours directly |

Nothing after the write path needs building. Claude sessions have no Duo workflow row, so the Duo mirroring code is not involved.

One timing consequence. `ai_governance_sessions` has no backfill, so it starts empty and fills from live traffic. `duoWorkflowSessionArtifacts` stays the dashboard's source for Duo history meanwhile, which makes the page two connections rather than one sortable list: Claude sessions from the new queries, older Duo sessions from the existing ones. That resolves itself as the table accumulates, and it is why the Duo deprecation in [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247) is not a next-milestone item.

#### What we build

| Component | Responsibility |
| --- | --- |
| `Ai::Compliance::Anthropic::Integration` (`ai_compliance_anthropic_integrations`, `namespace_id` sharding key) | Encrypted key, Anthropic organization UUID (not populated yet), enabled flag, failure count, last error, last successful sync, and `disabled_reason`, set only when GitLab disables the integration itself. Its `list_cursor` column is unused and can be dropped later. See [Page tokens differ between the endpoints](#page-tokens-differ-between-the-endpoints) |
| `Ai::Compliance::Anthropic::Session` (`ai_compliance_anthropic_sessions`, `namespace_id` sharding key) | Transcript walk state for one `clls_` session: the watermark and `walk_started_at`, keyed back to the `ai_governance_sessions` row. Its namespace must match its integration's namespace. Deduplication is not its job. See [Deduplicating sessions](#deduplicating-sessions) |
| `Ai::Compliance::Anthropic::Client` (`ee/lib`) | HTTP through `Gitlab::HTTP`, pagination, timeouts |
| `Ai::Compliance::Anthropic::ScheduleIngestionWorker` (cron) | Runs every 6 hours. Enqueues one `SyncSessionsWorker` per enabled integration whose group has the feature flag on |
| `SyncSessionsWorker(integration_id, page_token, params)` | One page of the session list, then enqueues itself. The page token and the window start travel in the job arguments, so every page of one walk asks for the same window |
| `SyncTranscriptWorker(integration_id, ai_governance_session_id, session_xid, page_token, candidate_watermark)` | One page of one transcript, carrying the newest `clsm_` id forward so the job that finishes the walk can commit it. Creates the walk-state row on its first walk of a session. Both ids ride along: `session_xid` addresses the transcript at Anthropic, `ai_governance_session_id` is what the events are stamped with. Writes the page's events itself. See [How events are written](#how-events-are-written) |
| Audit event write service | Extracted from `ProcessAuditEventsWorker`: store, stream and log a list of events. Called inline by `SyncTranscriptWorker`, and by `ProcessAuditEventsWorker` for Duo. See [How events are written](#how-events-are-written) |
| `Ai::Compliance::Anthropic::TransformService` | Messages and content blocks into `AiAuditEvent` attribute hashes, each stamped with `ai_governance_session_id` and truncated on the way. See [Truncating event content](#truncating-event-content) |
| `Ai::Compliance::Anthropic::UserResolver` | Finds the GitLab user and checks group membership. See [Identity resolution](#identity-resolution) |
| `Ai::Compliance::Anthropic::Sessions::CreateService` | Inserts the `ai_governance_sessions` row, or reads back the existing one. It does not touch walk state. See [Deduplicating sessions](#deduplicating-sessions) |

#### How events are written

The transcript job writes its own events. `SyncTranscriptWorker` transforms a page of messages and passes the events to a write service extracted from `Ai::DuoWorkflows::ProcessAuditEventsWorker`. Both workers call that service, so the storage gate, SIEM streaming and audit log keep one implementation.

It does not enqueue `ProcessAuditEventsWorker`. We are working through issues with that worker ([scaling issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/604202)). Claude ingestion arrives in bursts, and on the [estimated volume](#rate-limits-and-volume) it would be the larger writer, so writing inline keeps that load out of it. No events travel in job arguments.

The draft [transcript sync MR](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261034) currently enqueues `ProcessAuditEventsWorker` in batches of 500 and saves the watermark once those jobs are queued. It changes to this design before it merges.

| Rule | Why |
| --- | --- |
| Before writing a page's events, check `ClickHouse::WriteBuffer.pending('ai_audit_events')`. Above a limit, the job reschedules itself a few minutes later with the same page token, without moving the watermark | Duo's events keep priority on the shared buffer |
| Write in chunks of about 100 events | A 500-message page of large events does not become one huge insert. An event can reach about 10 KB: text is capped at 500 bytes, each `tool_result` entry at 1,000 or 2,000, and each tool input value at 2,000, but the number of keys and entries is not capped. Anthropic's 10,000-byte input caps bound the total |
| Save the watermark only after the writes for the walk succeed | A failure part way through a page means the page is read again on the next attempt. That is safe because events are deduplicated by `cloud_event_id`: PostgreSQL has the unique index `(cloud_event_id, created_at)` with `skip_duplicates`, and ClickHouse reads drop duplicates |
| Truncate in `TransformService` | Fewer bytes per row. See [Truncating event content](#truncating-event-content) |
| Count reschedules caused by buffer pressure in a metric | A stall, where the buffer stays full, is visible. A stall shorter than the 12-hour window only delays ingestion; a longer one can lose messages, see [Accepted data loss](#accepted-data-loss) |
| If a rescheduled job finds its messages page token expired (`400`), restart the walk from the newest page | Safe because the watermark has not moved, so a stall past 24 hours does not break the walk |

The limit is a tuning value, not fixed in this document.

Streaming does not change: `AuditEvents::AiAuditEvents::Streamer.stream` already enqueues one `AiAuditEventStreamingWorker` per event.

#### Truncating event content

The compliance question is which tools ran against which files, not the prose around them. So we store a bounded record and leave the full transcript at Anthropic.

| Field | Limit |
| --- | --- |
| Tool name, and the keys of a tool input when it parses | Never truncated |
| `tool_use` input values | 2,000 bytes |
| `tool_result`, success | 1,000 bytes |
| `tool_result`, error | 2,000 bytes |
| User and assistant text | 500 bytes |

We truncate after parsing rather than lowering Anthropic's `tool_use_input_max_bytes`, which cuts the serialized document and leaves it unparseable, and we cut with `truncate_bytes` rather than `byteslice`, which can split a multibyte character into a string PostgreSQL rejects.

We leave `tool_use_input_max_bytes` at Anthropic's 10,000-byte default rather than raising it, because we cut to 2,000 anyway and the server maximum is about 1 MiB per string. An input already over their cap arrives cut and no longer parses, so we store a flagged raw prefix instead of values; the block's `name` is a separate field, so the tool is still identified.

Every truncated value carries a flag and its original byte size, so a shortened command is never read as the whole command.

#### One page per job

Every worker reads one page, then enqueues itself. One job must never walk a whole customer's data: it takes hours, and a long Sidekiq job cannot be retried safely.

Workers use `concurrency_limit` to cap parallelism, plus `defer_on_database_health_signal :gitlab_main, [:ai_audit_events]`, the same as `ProcessAuditEventsWorker`. The list worker sets `retry: 0`. The transcript worker keeps a few Sidekiq retries, which is safe because events are deduplicated by `cloud_event_id`. A failed transcript job saves no watermark, so a retry or the next run reads those messages again; see [When calls fail](#when-calls-fail).

#### Flow diagram

```mermaid
sequenceDiagram
    autonumber
    participant Cron as ScheduleIngestionWorker
    participant Sessions as SyncSessionsWorker
    participant API as Anthropic Compliance API
    participant Transcript as SyncTranscriptWorker
    participant Store as ClickHouse or PostgreSQL

    Cron->>Sessions: one job per enabled integration
    Sessions->>API: GET /apps/sessions/local (updated_at.gte window, page)
    API-->>Sessions: sessions with clls_ ids, next_page
    Note over Sessions: keep product_surface claude_code,<br/>discard the rest (no server-side filter)
    Sessions->>Sessions: insert or read back the ai_governance_sessions row
    Sessions->>Transcript: enqueue only sessions the taper says are due
    Sessions->>Sessions: re-enqueue self with the page token until next_page is null

    Transcript->>Transcript: find or create the walk-state row
    Transcript->>API: GET /apps/sessions/local/{id}/messages (order=desc)
    API-->>Transcript: messages with clsm_ ids, next_page
    Note over Transcript: stop at stored watermark,<br/>transform blocks to AiAuditEvent attributes
    Note over Transcript: buffer above the limit: reschedule self<br/>with the same page token, watermark unchanged
    Transcript->>Store: chunks of about 100 events, ClickHouse buffer<br/>or PG bulk_insert! skip_duplicates
    Transcript->>Transcript: stream to SIEM destinations, write audit JSON log
    Transcript->>Transcript: save the watermark once the walk's writes succeed
```

### Data model mapping

One Claude local session (`type: compliance_local_session`, id prefix `clls_`) becomes one `ai_governance_sessions` row:

| Upstream field | `ai_governance_sessions` column | Notes |
|---|---|---|
| `id` (`clls_...`) | `external_xid` | Unique with `namespace_id` and `source`, so this is what deduplicates sessions. See [Deduplicating sessions](#deduplicating-sessions) |
| `created_at` | `session_started_at` | From upstream on first sight, never changed. See [Why Start time is pinned](#why-start-time-is-pinned) |
| n/a | `source` | `claude_code_compliance_api`. A Rails enum on an existing smallint, agreed in [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247) alongside `claude_code_glab`, the other Claude Code feed. The two feeds write separate rows for the same wall-clock session on purpose, because they record different activity |
| n/a | `agent_type` | `'claude-code'`, matching `AgentIdentity::AGENT_TYPES`. Nothing validates it: that inclusion validation is on `AgentIdentity`, which we cannot use |
| n/a | `flow_type` | `'claude_code'`. Replaces `workflow_definition`, whose `software_development` default means nothing here. Underscored where `agent_type` is hyphenated, because each follows its own column's existing values: `workflow_definition` is snake_case, and `agent_type` has to match `AGENT_TYPES` |
| n/a | `status` | `finished`, from first sight. Set directly, not through a state machine event. See [Why status is always finished](#why-status-is-always-finished) |
| `user.email_address` | `user_id` | `null: false`, so a session we cannot match cannot be stored. Looked up every session, never stored. See [Identity resolution](#identity-resolution) |
| `organization_uuid`, `workspace_id` | not used | `namespace_id` comes from the integration record. See [Namespace scoping](#namespace-scoping) |

A local session object only has `type`, `id`, `organization_uuid`, `workspace_id`, `user`, `product_surface`, `created_at` and `updated_at`. `ai_governance_sessions` is small enough that little goes unused: `project_id`, `workflow_id`, `session_finished_at` stay null, and `credits_used` and `model_used` keep their defaults because nothing fills them for Duo rows either.

Nothing carries a readable session label. `goal`, `title` and `summary` are all deliberately absent from `ai_governance_sessions`, so **AI Item** shows the agent and the client type and nothing else. That is the table's own rule — add a column when something consumes it — and it removes two workarounds this design used to need: truncating a first user message into `goal`, and setting `title` explicitly so `before_create` did not render the raw source slug. A reviewer scanning the list distinguishes rows by user and start time; the prompts themselves are in the session drawer as `ai_claude_user_input_received` events.

#### Why Start time is pinned

`session_started_at` is the Start time column, and it is also the keyset pagination key. Two consequences:

- Let Rails fill it, and the page shows when GitLab ingested the session, not when it ran
- Refresh it on later syncs, and Start time drifts later every time, because upstream `created_at` moves forward as old calls age out. It would also reorder the list under a reader mid-page, which is why `ai_governance_sessions` paginates on `session_started_at` rather than `updated_at`

So set it from upstream once and never update it.

#### Why status is always finished

Anthropic gives local sessions no status. `ai_governance_sessions.status` reuses the Duo state machine's integer values, of which an external agent session can only reach `created`, `running`, `finished`, `failed` or `stopped`. Once a session drops out of the trailing window nothing runs for it again, so there is no later moment to change the status without a cleanup job for that alone.

Cost: a row says `finished` while we keep appending events to it, for as long as the session stays active. `session_finished_at` stays null for the same reason, so nothing should read a duration from it.

#### Entity relationship diagram

```mermaid
erDiagram
    NAMESPACE ||--o| ANTHROPIC_INTEGRATION : configures
    ANTHROPIC_INTEGRATION ||--o{ ANTHROPIC_SESSION : tracks
    AI_GOVERNANCE_SESSIONS ||--o| ANTHROPIC_SESSION : "walk state, ai_governance_session_id"
    NAMESPACE ||--o{ AI_GOVERNANCE_SESSIONS : scopes
    AI_GOVERNANCE_SESSIONS ||--o{ AI_AUDIT_EVENTS : ai_governance_session_id
    USERS ||--o{ AI_GOVERNANCE_SESSIONS : "user_id, not null"

    ANTHROPIC_INTEGRATION {
        bigint namespace_id "sharding key, top-level group"
        text api_key "encrypts"
        text anthropic_organization_uuid
        boolean enabled
        text list_cursor "unused, to be dropped"
        integer consecutive_failure_count
        smallint disabled_reason "set only when we disable it"
        text last_error
        timestamp last_successful_sync_at
    }
    ANTHROPIC_SESSION {
        bigint namespace_id "sharding key, matches the integration's"
        bigint anthropic_integration_id
        bigint ai_governance_session_id "the session this walk belongs to"
        text session_xid "the clls_ id, for reading a stalled walk"
        text message_watermark "newest clsm_ id ingested"
        timestamp walk_started_at "null between walks"
    }
    AI_GOVERNANCE_SESSIONS {
        bigint namespace_id "sharding key, project_id stays null"
        smallint source "claude_code_compliance_api"
        text external_xid "the clls_ id, unique with namespace_id and source"
        text agent_type "claude-code"
        text flow_type "claude_code"
        timestamp session_started_at "upstream created_at, pinned"
    }
    AI_AUDIT_EVENTS {
        bigint ai_governance_session_id "new column, workflow_id stays null"
        uuid cloud_event_id "UUIDv5 of the Anthropic id"
        text event_name "ai_claude_ prefixed"
        text details "content, plus anthropic_user_id"
    }
```

**Schema changes.** Three. Two are new tables of ours; the third is on an existing table and is owned by [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247), not by this document:

| Change | Table |
|---|---|
| New table for `Ai::Compliance::Anthropic::Integration`, `namespace_id` as sharding key | new |
| New table for `Ai::Compliance::Anthropic::Session`, `namespace_id` as sharding key. Holds transcript walk state, keyed to the `ai_governance_sessions` row. See [Deduplicating sessions](#deduplicating-sessions) | new |
| `ai_governance_session_id` on `ai_audit_events`, and relaxing `validates :workflow_id, presence: true` to require one of the two keys. Merged | existing |

`ai_governance_sessions` itself is not ours to build. It arrives with [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247) and this design consumes it. Nothing changes on `duo_workflows_workflows` or `duo_workflow_session_artifacts`.

Accepted with the relaxed validation, and stated in that issue: requiring one of two keys is a model-level rule with no database equivalent, so a bulk insert that bypasses validations can still write a row with neither key set.

#### Changes to existing code

Ingestion cannot ship before these land. Most have merged. The [tracking issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/632323) has the live status.

| Change | Where | State | Why |
| --- | --- | --- | --- |
| Supply `traversal_path` on insert | `AiAuditEvent#to_clickhouse_csv_row` | Merged | Otherwise re-sent events land twice and never collapse |
| Make the streamed payload session-aware | `AuditEvents::AiAuditEvent#target_id`, `#target_type`, `#target_details` | Merged | `target_type` was the literal string `'Ai::DuoWorkflows::Workflow'` and `target_details` interpolated `workflow_id`, so with no workflow the customer's SIEM received a null target and the text `"Unknown session "` |
| Add `ai_governance_session_id` to `STREAMABLE_ATTRIBUTES` | `AuditEvents::AiAuditEvent` | Merged | That list is decoupled from `column_names` on purpose, so a new column does not reach the stream on its own |
| New `ai_governance_sessions` GraphQL queries, and the dashboard reading them | AI Governance page | Merged, behind `ai_governance_sessions_api`, [now on by default](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259993) | `duoWorkflowSessionArtifacts` reads a table we never write, so our sessions were invisible without these queries |
| PostgreSQL fallback for the session queries | Session resolvers | [In review](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259922) | Instances without ClickHouse cannot show sessions otherwise |
| Extract the write path into a shared service | `Ai::DuoWorkflows::ProcessAuditEventsWorker` | Planned | Otherwise the storage gate, SIEM streaming and audit log get a second implementation. See [How events are written](#how-events-are-written) |
| Return a `web_path` and Session ID for namespace-scoped sessions | Session type | Open | One early return blanks both for sessions from sources other than Duo, so Compliance sessions have no session link and no Session ID. One fix covers both |

The remaining work splits into two tracks. The write side is the extracted write service; ingestion can be built and tested against it before any UI exists. The read side is the PostgreSQL fallback and `web_path`, which decide where and how ingested sessions are visible.

`agent_type` is a first-class column on `ai_governance_sessions`, and `source` is what the session drawer renders as Client type, so neither has to be copied from a workflow or inferred from a definition slug.

#### The ClickHouse sort key

ClickHouse `ai_audit_events` sorts on `(traversal_path, workflow_id, created_at, id)`. Every row we write has a null `workflow_id`, so all external agent events in a namespace cluster together and a per-session read scans more than it should.

The [shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247) accepts this while Claude Code volume is low. The [volume estimate](#rate-limits-and-volume) in this document does not describe a low volume: one large customer produces roughly 1.5 million rows a day, every one of them with a null `workflow_id`. We keep the accepted cost rather than reopen it, because changing the sort key means rebuilding the table over all AI audit history and that needs a plan of its own. The estimate above is what that premise should be checked against. The trigger to revisit is per-session reads for external agent sessions showing up in query times.

#### Deduplicating sessions

Ingestion re-reads a 12-hour trailing window on every run, so two runs regularly see the same upstream session. Overlap is the normal case, not the exception.

`ai_governance_sessions` handles it. Its unique index is `(namespace_id, source, external_xid) WHERE external_xid IS NOT NULL`, and all three are ours to fill: `namespace_id` from the integration record, `source` is `claude_code_compliance_api`, `external_xid` is the `clls_` id. A `clls_` id is unique at Anthropic, so the triple identifies a session within one group. A duplicate run loses the insert, reads the existing row back, and reuses it.

One key per group is enforced by a unique index on `namespace_id`. But `anthropic_organization_uuid` is not populated yet and not unique, so the same Anthropic organization could feed several groups, and its sessions would be ingested once per group. We accept that risk for the beta. The follow-up is to capture the UUID and enforce uniqueness.

The index is partial because Duo rows have no external id, and `source` is in the key on purpose: the `glab` feed writes its own row for the same wall-clock session, deliberately.

Deduplication would otherwise have needed a table of ours, because `duo_workflow_session_artifacts.workflow_id` is `NOT NULL` so its rows only exist once a workflow does, and `duo_workflows_workflows` enforces uniqueness only per project — its index is `(project_id, user_id, idempotency_key) WHERE idempotency_key IS NOT NULL AND project_id IS NOT NULL`, which never applies to a group-scoped row. `RecordNotUnique` would not fire, both runs would insert, and the Governance table would show two rows each holding a subset of one session's events.

Walk state still needs a row of ours, because `ai_governance_sessions` holds no ingestion mechanics:

| Column | Purpose |
| --- | --- |
| `ai_governance_session_id` | The session this walk belongs to, and what a transcript job looks the row up by |
| `session_xid` | The `clls_` id, kept so a stalled walk can be read without joining out to find which upstream session it was. Not a uniqueness constraint: `ai_governance_sessions` is the only place session identity is enforced |
| `message_watermark` | Newest `clsm_` id ingested |
| `walk_started_at` | Set when a transcript walk begins, cleared when it commits |

`Ai::Compliance::Anthropic::Sessions::CreateService` inserts only the `ai_governance_sessions` row. The transcript worker creates the walk-state row the first time it walks a session, through `Ai::Compliance::Anthropic::Session.find_or_create_for!`, which reads back the winner if two walks race. A missing walk-state row is harmless: no watermark means walk the transcript from the newest message, which is what a first walk does anyway. A model validation requires the row's namespace to match its integration's namespace.

Walk-state rows are kept for 30 days from creation, because the data retention framework counts from creation. The policy is declared in [the walk-state table MR](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/254795) and pruning is tracked in [a follow-up issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628488). Losing a row only causes a re-read, never duplicate events, because deduplication does not live here.

That re-read has one visible edge. A session listed again after its row was pruned — it became active again, or a backfill — keeps its `ai_governance_sessions` row but gets a fresh walk-state row with no watermark, so its transcript is walked from the top. No duplicate rows are stored, because `cloud_event_id` prevents that, but the whole session is re-sent to the customer's SIEM. See [Delivery is at-least-once](#delivery-is-at-least-once).

### Namespace scoping

A local session tells us `organization_uuid` and sometimes `workspace_id`, and nothing else about where it ran. So sessions attach to a group:

- `namespace_id` is the top-level group that set up the key
- `project_id` stays null
- `ai_governance_sessions` is built for this: `namespace_id` is `null: false` and `project_id` is nullable, so a group-only row is the table's normal shape. `duo_workflows_workflows` has the opposite arrangement, a `num_nonnulls(namespace_id, project_id) = 1` check, which would have left every group-level query over our rows needing a join
- `check_547b01c40f` on `ai_audit_events` requires only one of the two, so the event rows are valid group-scoped as well

#### Consequences

| Consequence | Detail |
| --- | --- |
| Project shows `—`, download hidden | The resolver returns early with no project. Projectless Duo Chat sessions already look like this and still show their events |
| Session ID needs a fix first | The same early return blanks Session ID, which Duo Chat rows already hit as a bug. Every Compliance session is namespace-scoped, so all of ours would render blank. Covered by the `web_path` and Session ID row in [Changes to existing code](#changes-to-existing-code) |
| Cannot use `Ai::ExternalAgents::Sessions::CreateService` as it stands | It builds a project-scoped `Workflow`. It may gain an `ai_governance_sessions` path of its own for the `glab` feed, which is worth checking before we write a second one. See below |
| Cannot use `Ai::ExternalAgents::AgentIdentity` at all | Its `project_id` is `NOT NULL`, so Compliance sessions have no agent identity record, unlike GAIG hook sessions |

#### Authorization

Replacing that service is a swap, not a missing piece.

Its `authorized?` is `current_user.can?(:create_ai_agent_session, project)`, and `current_user` is the session's own user, so it asks whether the developer is in the project. The membership check in [Identity resolution](#identity-resolution) asks the same thing about the group, so that check **is** our per-session authorization.

Setting up the key is authorized separately: only a top-level group Owner can do it.

Our version drops `valid_identity?`, which cannot pass because `AgentIdentity.project_id` is `NOT NULL`, and leans on the `ai_governance_sessions` unique index for duplicates rather than the project-keyed workflow index.

### Identity resolution

We look up the GitLab user on every session and store nothing.

Anthropic recommends joining on its stable `user.id`, but GitLab has never seen one, so email is the only shared key. Looking it up every time needs no extra table, and picks up email, account and membership changes on the next session.

#### The lookup

| Step | What happens | Why |
| --- | --- | --- |
| 1 | Read `user.email_address` from the session list, and stop if it is null | The messages endpoint always returns null here, and the list returns null for a deleted account or a user outside the organizations the key can read |
| 2 | `User.by_any_email(email, confirmed: true)` | The flag is not the default. Without it someone claims a colleague's address as an unconfirmed primary and takes over their sessions |
| 3 | Exactly one match, or drop | `by_any_email` is a `from_union` with no `ORDER BY`, and `index_on_users_lower_email` is not unique, so picking a row is non-deterministic |
| 4 | `group.member_of_self_or_descendant?(user)`, or drop | Otherwise the lookup covers the whole instance, and someone unrelated appears in a customer's audit log |
| 5 | On failure log the reason, the Anthropic `user.id` and the `clls_` id | Never the email. Often it belongs to a non-GitLab user |

Both lookups are index probes, checked on a production clone. The membership check costs the same for five namespaces or six thousand, because it starts from the user. Membership results are cached in memory for one page job only, inside one `UserResolver`; nothing is kept between jobs.

Dropping is not a policy choice at this point. `ai_governance_sessions.user_id` is `null: false`, so a session we cannot resolve to a GitLab user cannot be stored at all.

#### Why sessions get dropped

Each reason is tracked as its own Internal Event, keyed on the namespace, not as a counter column on the integration record. A single combined number would not say what to do about it. `Gitlab::InternalEvents.track_event` takes a `namespace:` keyword, so drops stay attributable per customer; GitLab.com Prometheus metrics cannot do that, since high-cardinality labels like a namespace id are not allowed there, so Prometheus only gives a fleet-wide aggregate. The consequence: that data lands in GitLab's Snowflake warehouse, so drop reasons are visible to GitLab but not to the customer in the settings UI, and drop triage is support-assisted in this version. Counter columns were rejected on their own terms too: they count sessions rather than people, so one contractor working daily inflates them by hundreds, and they never reset once the customer fixes the problem.

| Reason | What happened | What the customer can do |
| --- | --- | --- |
| `no_anthropic_email` | Anthropic returned no email at all, so there is nothing to look up. The Claude account was deleted, or the user is no longer in an organization the key can read. `user.id` is still present | Usually nothing. Often a former employee |
| `no_gitlab_user` | No GitLab account has that email | Usually nothing. A contractor, or a personal account |
| `not_namespace_member` | Account exists, not in the group | Add the user to the group |
| `ambiguous_match` | Two or more accounts matched | Investigate. This case also logs the matched GitLab user ids, which are internal integers rather than personal data, because the Anthropic id alone does not say which accounts collided |

Only `no_anthropic_email` could be closed later. Anthropic's `user.id` survives account deletion, so caching it against the email while the user is still a member would keep their later sessions attributable. That means storing emails, which this version avoids, so it stays follow-up work.

#### Provenance

The Anthropic `user.id` goes into `ai_audit_events.details`, so a row records who Anthropic said did this, not only who we matched. The id is opaque, so unlike the email it is not personal data. `details` is not indexed, so this is a record, not a lookup.

---

### Event vocabulary

`AuditEvents::AiAuditEvent::STREAMABLE_ATTRIBUTES` has no provider field. Reusing the Duo names would leave a SIEM reader unable to tell a Duo tool call from a Claude Code one, except through `agent_type` on the joined `ai_governance_sessions` row, which most SIEM consumers never see. So we add prefixed names, which puts the answer in the event name with no schema change.

| Transcript content | `event_name` |
| --- | --- |
| Session first seen. Not emitted yet; session creation will emit it on first insert | `ai_claude_agent_session_started` |
| User `text` content block | `ai_claude_user_input_received` |
| Assistant `text` content block | `ai_claude_response_received` |
| `tool_use` content block | `ai_claude_tool_invoked` |
| `tool_result` block, `is_error: false` | `ai_claude_tool_response_received` |
| `tool_result` block, `is_error: true` | `ai_claude_tool_execution_failed` |
| Message with `provenance.type: content_unavailable` | `ai_claude_content_unavailable` |

Each name has a registry YAML under `ee/config/audit_events/types/` and an entry in `AuditEvents::AiAuditEvent::ALLOWED_EVENT_NAMES`, both already on the default branch. Unlisted names are silently dropped, so this changes nothing for Duo.

#### Building `cloud_event_id`

`cloud_event_id` is a `uuid` column, but Anthropic's ids are prefixed strings (`clsm_`, `toolu_`), and a `text` or `tool_result` block has no id of its own. So we build it: a UUIDv5 over a fixed namespace UUID plus a key.

| Block | Key |
| --- | --- |
| `tool_use` | The `tool_use` id |
| Anything else | Message id, plus the block's position and type |

Position and type are what stop a `tool_result` block colliding with the `tool_use` block whose `tool_use_id` it shares.

`created_at` must be the upstream message timestamp, never our ingestion time. The unique index is `(cloud_event_id, created_at)`, so an ingestion timestamp would make every re-list insert a fresh copy of everything.

### Synchronization strategy

#### Why a forward cursor walk does not work

Anthropic's documentation answers this directly:

- Local sessions have no `status`, so nothing marks a session complete
- `created_at` is the timestamp of the session's oldest **still-kept** call, and it moves forward as old calls age out
- The list is ordered newest-first by `created_at`, so a session that gains messages after we first read it never reappears in a later `created_at` window

Anthropic's advice is to re-list a trailing window at least as long as your longest session, re-read the transcripts it returns, and drop duplicates by `id`.

We follow it with one change: the list filters on `updated_at.gte`, not `created_at`. A session that gained messages has a recent `updated_at`, so it comes back in the next run however long ago it started. That removes the "longest session" limit. We keep no cursor between runs, so the `created_at` ordering does not matter: each run lists the whole window from the start. See [Page tokens differ between the endpoints](#page-tokens-differ-between-the-endpoints).

#### The trailing window

12 hours of `updated_at`, as a constant in code.

Sessions longer than 12 hours are covered: as long as a session keeps gaining messages, its `updated_at` stays inside the window. Anthropic does not drop sessions either: local sessions are retained for [6 years by default](https://platform.claude.com/docs/en/manage-claude/compliance-sessions#retention-and-deletion), or the customer's own conversation retention period when they set a shorter one.

The bound is how long ingestion can be down. If no run completes for longer than 12 hours, a session whose last activity falls in that gap is outside every later window, and nothing tells us we missed it. See [Accepted data loss](#accepted-data-loss).

Window length and re-read cost are separate problems:

| Setting | Affects |
| --- | --- |
| Window length | How many list calls |
| Taper | How many transcript calls, which are the expensive ones |

#### Page tokens differ between the endpoints

| Endpoint | Token behavior |
| --- | --- |
| List | An old token works but is re-checked against the retention boundary, so a walk over 24 hours can quietly skip sessions about to age out. Carried in job arguments for one walk only, never saved |
| Messages | Expires 24 hours after that walk's first page, then returns `400` telling us to restart without `page` |

A list walk that fails part way is not resumed. The next cron run lists the window again from the first page. That is safe because both writes skip duplicates: sessions on the `ai_governance_sessions` unique index `(namespace_id, source, external_xid)`, and audit events on the UUIDv5 `cloud_event_id` with the unique index `(cloud_event_id, created_at)`. So the integration's `list_cursor` column is unused and can be dropped later.

#### Keeping re-reads cheap

**Read newest first, stop at a watermark.** The messages endpoint takes `order=desc`. The newest `clsm_` id is stored per session in our own table, not on the integration row, or every transcript job for that customer would write to one record. An idle session then costs one page and produces no rows.

The watermark moves only when a whole walk finishes; per page would let an interrupted walk skip everything below the first. Reading newest first puts that id on the first page, so it travels through the chain in the job arguments and is committed by whichever job reaches a stop: `next_page` null, or a message whose id matches the stored watermark exactly. If that message is gone upstream, nothing matches and the whole transcript is walked again. A broken chain commits nothing: Sidekiq retries the failed job, and once those run out the next run walks the session again, if it is still in the list window. `walk_started_at` is what makes that visible: a broken chain leaves it set, and anything still set after 24 hours has stalled, because the page cursor has expired by then anyway.

**Back off as a session goes quiet.** Key the taper on the last message, not session age. Age gives up on a long session that is still active; a quiet session backs off however old it is.

| Quiet for less than | Wait at least this long since the last finished walk |
| --- | --- |
| 1 hour | No wait |
| 6 hours | 1 hour |
| 12 hours | 3 hours |
| Longer | 6 hours |

These are first guesses, not measured. A session with no finished walk, or with a walk still in progress, is always due.

With a 6-hourly cron and a 12-hour list window, these waits skip no walks: about 6 hours pass between runs, which meets every wait, and a session quiet for longer than 12 hours is not listed at all. So expect about 20,000 transcript calls a day for ~10,000 active sessions, as in [Rate limits and volume](#rate-limits-and-volume). We keep the taper and tune it after [the volume validation issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/623183) measures real volume.

#### Delivery is at-least-once

`cloud_event_id` prevents duplicate **rows**, not duplicate **deliveries**. Streaming and logging are not deduplicated, so every re-read re-sends those messages to the customer's SIEM and re-writes them to the audit JSON log. Because this design re-reads deliberately, that is normal rather than exceptional.

Both sinks carry `cloud_event_id`, so consumers can deduplicate on it, which is what Anthropic advises for its own feed. Duplicate log lines also multiply the exposure in [Data handling and retention](#data-handling-and-retention).

Normal re-reads resend a page or two. The one case that resends a whole session is a pruned walk-state row for a session that gets listed again, described in [Deduplicating sessions](#deduplicating-sessions). Nothing breaks, but a SIEM operator sees a full replay rather than an overlap, so it is worth knowing the shape exists.

---

### Data handling and retention

Anthropic masks nothing. URLs, credentials and personal data come through as they were sent, and `CLAUDE.md` and other instruction files arrive as ordinary user messages.

We store it, because the Governance UI already does for Duo: `ai_llm_input_sent` has a `Prompt content` field holding the whole prompt. Storing only tool names would make Claude rows worse than Duo rows in the same table, without protecting anything the current behavior does not already expose.

| Decision | Value |
| --- | --- |
| Text blocks | Stored, in the same field the drawer already reads |
| `tool_use_input_max_bytes` | 10,000, the default |
| `tool_result_max_bytes` | 10,000, the default |
| Storage gate | `resource.ai_audit_events_storage_enabled`, already off by default. Gates storage only, see below |
| Retention | Undecided for `ai_governance_sessions` and `ai_audit_events`, tracked in [the session retention issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/630493). The current `indefinite_retention` declaration is a placeholder. [The dashboard backend decisions issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/632557) decided only that sessions of deleted workflows are kept for the audit trail. Claude rows follow whatever is decided |
| Walk-state retention | 30 days from creation. Pruning is tracked in [a follow-up issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628488). See [Deduplicating sessions](#deduplicating-sessions) |
| Storing transcript content | Pending AppSec and privacy sign-off in [the data handling issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/623181) |

We keep the byte defaults: lowering them cuts a `tool_use` input mid-string and leaves broken JSON, costing us readable tool inputs without removing what matters.

The gate and the retention rule combine in one way worth stating. The gate stops events being stored, not sessions being recorded, so a namespace with it off collects session rows and no event rows: the Governance page lists sessions whose drawers are empty, while the SIEM stream still carries everything. That is how Duo behaves today for the same setting, so Claude sessions introduce no new behavior here, only more rows.

### Credential storage

The key is encrypted at rest with `ActiveRecord::Encryption` through the `encrypts` macro.

#### Why its own table, not `ai_settings`

Two reasons:

- `Ai::Setting` is one row per organization, enforced by `validates :organization_id, uniqueness: true`, so it cannot hold keys for a customer with more than one Claude parent organization
- Ingestion needs changing state next to the key: failure count, timestamps, last error. That is sync state, not settings, and writing it into a single settings row on every poll is the wrong shape

#### Setup and shutdown

- A top-level group Owner enters, replaces or removes the key
- On entry, GitLab calls the local session endpoints before saving, and refuses a key that fails authentication or lacks the scope
- Exception: `404 Local sessions are not available.` means the key is fine but the feature is off for that Claude organization. Save the key, leave the integration off, show that reason
- The Owner can turn the integration on and off at any time
- One key per top-level namespace in the first version

#### Managing the credential

Setup is GraphQL, matching the rest of group-level Duo settings. Three mutations on the top-level group:

| Mutation | Effect |
| --- | --- |
| `anthropicComplianceIntegrationCreate` | Validates the key against Anthropic, then saves it |
| `anthropicComplianceIntegrationUpdate` | Replaces the key, or turns the integration on and off |
| `anthropicComplianceIntegrationDelete` | Removes the key and the integration record |

The key is write-only. `encrypts` protects the key at rest, and nothing should hand it back out: it reads every Claude Code transcript in the customer's parent organization, not only the sessions GitLab ingests.

State is read through a field on `Group`:

```graphql
anthropicComplianceIntegration {
  enabled
  disabledReason
  lastSuccessfulSyncAt
  updatedAt
}
```

It is null when no key is set, and on subgroups. Only Owners can read it, the same as the mutations. There is no "configured by" field in the beta: the audit event for each change records who made it.

Mutations return a typed error reason as well as a message, so the UI can show the right fix: `invalid_key`, `rate_limited`, `verification_failed`, `blank_key` or `invalid_integration`.

| Concern | Decision |
| --- | --- |
| Authorization | A new ability, held by Owners of a top-level group. Subgroups are refused rather than resolving upward. The service that sets the key does no permission check of its own, so each mutation must check |
| Audit | Each mutation raises an audit event, as does an integration we disable ourselves |
| Validation timeout | The create call reaches Anthropic inside a web request, so it takes a short timeout and reports the failure rather than holding the request open |
| Rate limiting | Create and update are rate limited per namespace and per user. Without it GitLab is an oracle for testing stolen Anthropic keys |
| Deletion | Sessions and audit events already ingested stay. Walk-state rows go with the integration, since their watermarks mean nothing without it |

#### When calls fail

Treating all failures the same would send customers to replace a working key.

| Response | Meaning | What we do |
| --- | --- | --- |
| `401`, `403` | Key invalid, revoked, or wrong type | Turn off, save the reason, show it |
| `404 Local sessions are not available.` | Key fine, feature off for that organization | Turn off, save that specific reason |
| `429` | Rate limited, often because the customer's other tools used the shared budget | Retry on the next run. Does not count toward turning off, so it never disables the integration. The client raises `RateLimitedError`, a `BackoffError` deliberately kept apart from `TransientError` |
| `503`, `5xx`, timeouts | Temporary | Increment `consecutive_failure_count`, turn off at a threshold, reset on success |

The list worker sets `retry: 0`. The trailing window already handles recovery: a failed run's sessions are still inside the next run's window. Transcript jobs get a few Sidekiq retries first, then recover the same way, because the watermark is saved only after the writes succeed. So the cron interval is our retry interval, and the schedule matters for more than freshness.

#### Accepted data loss

Turning the integration off does not pause ingestion, it ends it for whatever was in flight. A session whose last activity happened while the integration was off, and has since left the trailing window, is never ingested, and nothing afterwards reports it as missing.

Sessions are only missed when ingestion is down for longer than the window: an integration we disabled, or one the customer disabled. Buffer pressure and failed writes cause no loss while they last less than the window: the transcript job reschedules or retries without moving the watermark, so those messages are read again. If the buffer stays full, or writes keep failing, for longer than 12 hours, a session that has gone quiet is no longer listed and its unwritten messages are lost. The reschedule metric makes that case visible. See [How events are written](#how-events-are-written).

We accept it rather than close it. The sessions are still at Anthropic, which retains them for years, so a wider catch-up window on resume would find them. We do not widen it: every run asks for the same trailing window, and making resume a special case is work this version does not take on.

What we do instead is make the gap visible. The last successful sync is shown whether or not anything is wrong, so a reviewer reading an empty page can tell no activity from no ingestion. See [What the customer sees](#what-the-customer-sees).

---

### What the customer sees

An empty Governance page reads the same whether nobody used Claude Code or ingestion stopped three weeks ago. Those lead to opposite conclusions, so integration state is shown, not only stored.

| Surface | Shows |
| --- | --- |
| Group settings, where the key is entered | Enabled state, last successful sync, and the reason if we turned it off |
| The AI Governance page | Last successful sync, and a banner when the integration is off |
| An audit event when we disable an integration | Reaches a SIEM without anyone opening a page |

Drop reasons are not shown here, because they are Internal Events rather than stored counters, so `not_namespace_member` — the one reason with a real customer fix, adding the user to the group — is not self-serve in this version. See [Why sessions get dropped](#why-sessions-get-dropped).

The disable event is an ordinary audit event through `Gitlab::Audit::Auditor`, not an `AuditEvents::AiAuditEvent`. That model requires a session key, `workflow_id` or `ai_governance_session_id`, and disabling an integration has no session behind it.

Last successful sync shows whether or not anything is wrong. It is what lets a reviewer read an empty page as no activity rather than no ingestion.

Each reason in [When calls fail](#when-calls-fail) needs its own message, because the actions differ:

| Reason | What the customer does |
| --- | --- |
| Key invalid, revoked, or the wrong type | Create a new Compliance Access Key and enter it |
| Local sessions not available for that Claude organization | Contact Anthropic, the key is fine |
| Repeated transient failures | Re-enable it. If it turns off again, raise a ticket |

Being turned off is not the same as being complete up to that moment, so the banner reports when we last synced rather than implying everything before it was captured. See [Accepted data loss](#accepted-data-loss).

---

### Rate limits and volume

The 600 requests per minute belongs to the parent organization and is shared with every other tool the customer points at the Compliance API. We cannot see those tools, so competing for the budget is permanent, not something we fix by polling less often.

Rough estimate for one customer with 1,000 Claude Code developers, at 10 sessions per developer per day and ~100 messages per session. **None of this is measured yet.**

| Quantity | Per day |
| --- | --- |
| Sessions | 10,000 |
| Messages | 1,000,000 |
| Audit event rows, at ~1.5 content blocks per message | 1,500,000 |
| Session list calls, 12 hour window every 6 hours at `limit=500` | ~40 |
| Transcript calls, about two walks per session | ~20,000 |

#### Request budget

- 20,000 calls a day is ~14 requests per minute, about 2 percent of the budget
- Cost grows in step with developer count, so 10,000 developers needs ~140 per minute, still inside the limit
- The budget is shared with tools we cannot see, so headroom on paper is not headroom in practice
- A shorter interval costs proportionally more, so it stays available if we ever need fresher data

---

### Rollout

Two flags, because the table and the polling roll out independently.

| Flag | Gates |
| --- | --- |
| `ai_governance_sessions_api`, [now on by default](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/259993) | The `ai_governance_sessions` GraphQL queries the dashboard reads |
| `claude_code_compliance_api_ingestion`, a beta flag, default disabled, checked per top-level group | Anthropic polling |

Ours does nothing until the shared one is on, which is a dependency rather than a second switch on the same thing. The separation is what lets us stop polling a customer without reverting their dashboard, and lets a customer have `ai_governance_sessions` without GitLab holding an Anthropic key.

If the streams in [Non-Goals](#non-goals) arrive later, each gets its own flag, so turning on Claude Code ingestion does not sign a customer up for them.

## Alternative Solutions

| Option | Verdict |
| --- | --- |
| **The customer pushes instead of GitLab pulling** | Rejected for now, but closer than it was. [`POST /api/v4/projects/:id/ai_agent/audit_events`](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/249450) already exists, so the ingest endpoint no longer needs building. It is project-scoped and takes an existing `session_id`, so push would still need a group-scoped variant plus session creation, and the agent the customer runs is the larger cost. A push feed would get its own `source` value on `ai_governance_sessions`, the way `claude_code_glab` does. Worth keeping in reserve because GitLab never holds the key, and it works where `api.anthropic.com` is blocked |
| **Create a `duo_workflows_workflows` row per session** | Rejected in [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247), and the original plan of this document. It put rows describing no flow execution into the flow execution table, only to satisfy `ai_audit_events.workflow_id`, and its uniqueness index is project-keyed, so deduplication needed a table of ours regardless |
| **Make `workflow_id` nullable on `duo_workflow_session_artifacts`** | Rejected in [the shared session table issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247), which originally proposed it. That table is a denormalized copy of `duo_workflows_workflows` down to column names like `workflow_created_at`, so making the workflow optional leaves Duo naming on rows that have no Duo workflow |
| **Store a map from Anthropic user id to GitLab user** | Rejected in favor of looking up the email every session. Cost: deleted Claude accounts have no email and cannot be matched |

## Related work

- Epic: <https://gitlab.com/groups/gitlab-org/-/work_items/21540>
- Implementation tracker: <https://gitlab.com/gitlab-org/gitlab/-/work_items/632323>
- Shared session table: <https://gitlab.com/gitlab-org/gitlab/-/work_items/628968#note_3857947247>
- Spike issue: <https://gitlab.com/gitlab-org/gitlab/-/work_items/603764> (confidential)
- Proof of concept: [Claude compliance data in AI audit events](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/246731)
- Client Type alignment: <https://gitlab.com/gitlab-org/gitlab/-/work_items/617274> (confidential)
- Complementary design: [Agent Identity Implementation Plan](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20111)
- Upstream: [Compliance API](https://platform.claude.com/docs/en/manage-claude/compliance-api), [session transcripts](https://platform.claude.com/docs/en/manage-claude/compliance-sessions), [integration patterns](https://platform.claude.com/docs/en/manage-claude/compliance-integration-patterns)

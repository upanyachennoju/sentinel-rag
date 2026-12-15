---
title: MCP Tool Call Audit Events
description: "Audit events for every tool call an external agent makes through the GitLab MCP server, grouped into inferred sessions."
status: ongoing
creation-date: "2026-09-14"
authors: [ "@harsimarsandhu" ]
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

Every tool call an external agent makes through the GitLab MCP server (`POST /api/v4/mcp`) is invisible in the audit log today. An agent can read issues, create merge requests and edit work items with no server-side record that an agent did it.

This document proposes hanging audit events off the finish hook the MCP tool dispatcher already calls for every tool, with no new call site in any tool. Each inferred session is stored as a row in `ai_governance_sessions`, a table shared by every AI session source, and closed by a cron worker once its window lapses.

| | |
| --- | --- |
| In scope | Every tool registered on the GitLab MCP server, reached through the single `CallTool#invoke` entry point |
| Out of scope | The Orbit MCP server (`/api/v4/orbit/mcp`), which has its own handler, and identity verification of the agent. See [Non-Goals](#non-goals) |
| One inferred session becomes | One `Ai::Governance::Session` row, `source: :mcp` |
| One tool call becomes | `ai_tool_invoked`, plus `ai_tool_execution_failed` when the call fails or is denied |
| Attached to | A project or group the caller is a member of, or else the caller's default namespace |
| Requires | One partial index for the session sweeper. Everything else it writes to was added by other changes, all merged. See [Schema changes](#schema-changes) |

## Problem Statement

[MCP Server Audit Event Coverage for Agent Actions](https://gitlab.com/groups/gitlab-org/-/epics/22496) asks for every MCP tool call to emit an audit event carrying actor, action, resource and timestamp, with metadata marking the action as agent-initiated. Closing that gap needs no client instrumentation, because every call already passes through GitLab.

### Goals

1. Instrument every MCP tool call with an audit event, without touching the individual tool classes
1. Mark the event as agent-initiated, which is the epic's core requirement
1. Record a best-effort agent name where one is available

### Non-Goals

| Not doing | Why |
| --- | --- |
| Policy enforcement | Tool rules already block calls before the tool runs. This design records the outcome, including a denial, and never blocks anything itself |
| Non-MCP agent traffic | GAIG hook-sourced sessions and the Claude Compliance API are separate designs. See [Related work](#related-work) |
| The Orbit MCP server | `/api/v4/orbit/mcp` has its own call-tool handler and is not covered by this design |
| ClickHouse-specific work beyond the existing pipeline | `ProcessAuditEventsWorker` already does the buffering, the PostgreSQL fallback and the storage gate. Nothing new is built there |
| Verifying agent identity | The epic itself lists this as a non-goal. It was partly relaxed by the cross-project alignment in [#617274](https://gitlab.com/gitlab-org/gitlab/-/work_items/617274), which asks all three client-type projects to populate `agent_type`. We populate it on a best-effort basis: the value is client-declared and unverified, never used for authorization. See [Agent identity](#agent-identity) |

## Proposal

`API::Mcp::Handlers::CallTool#invoke` already calls two no-op CE stubs around every tool call, `track_start_event` and `track_finish_event`, which EE overrides with `prepend_mod` for internal event tracking. Auditing hangs off `track_finish_event`, so every event carries a known outcome rather than one that nothing later resolves.

Every call emits `ai_tool_invoked`. A call that fails, or that a tool rule denies, also emits `ai_tool_execution_failed`. That keeps blocked calls in tool usage stats, which count only `ai_tool_invoked`, and matches the Claude Compliance events, where a failed tool call is also an invocation followed by a failure.

Because MCP carries no session id, a session is inferred from caller identity, the container and a sliding time window, and is stored as an `Ai::Governance::Session` row. No `Ai::DuoWorkflows::Workflow` row is created and nothing syncs an artifact. A cron worker closes sessions whose window has lapsed and emits `ai_agent_session_ended`.

## Preliminary Threat Model

Each item below is detailed in its own section. They are collected here because this is an audit control, and a reader needs one place that states what it can and cannot be trusted for.

1. **Security boundary.** Every decision is server-side, inside `CallTool#invoke`. A client cannot suppress an event, because the event is emitted from the finish hook once the outcome is known, and it cannot pick its own audit stream, because the container is resolved from the call's arguments and then permission checked. Auditing never blocks a call; blocking stays with tool rules. See [Non-Goals](#non-goals)
1. **Spoofable agent name.** The OAuth application name is declared by the client at registration and GitLab never verifies it, so `agent_type` is attribution, not authentication, and is never read for authorization. The unverified claim and the application id both stay in `details`, so a reader can compare them. See [Agent identity](#agent-identity)
1. **Argument leakage.** Arguments are recorded as the agent sent them, so a secret passed as a tool argument would reach the audit log and every SIEM destination. They pass through `API::API::LOG_FILTERS` and are dropped whole above 10 kilobytes or on invalid UTF-8. The filter list over-redacts rather than under-redacts, which is the safe direction for this control. See [The event vocabulary and details payload](#the-event-vocabulary-and-details-payload)
1. **Event routing into a foreign audit stream.** A readability check would put a non-member's username, IP address and tool arguments into the audit stream of any public project they touched. Membership is required instead, so an outsider's activity stays in their own namespace. See [Scoping](#scoping)
1. **Session mixing between callers.** The window key is scoped to user, OAuth application and container, and `external_xid` is minted by GitLab, so one caller can neither join nor name another caller's session
1. **Residual risk, silently dropped events.** The rescue in `capture_audit_events` and a failed enqueue in the sweeper both lose events without the governance reader seeing a gap, and nothing counts them today. See [Observability](#observability)
1. **Residual risk, denials the blocking group never sees.** A tool rule denial against a non-member is audited in the caller's namespace, so the group whose rule fired holds no record of it. See [Scoping](#scoping)

## Design and implementation details

### The single entry point

`CallTool#invoke` is the one method every MCP tool call passes through, in `lib/api/mcp/handlers/call_tool.rb`:

```ruby
def invoke(request, params, current_user = nil, context: nil, tool_name_prefix: nil, client_info: nil)
  ...
  tool = fetch_tool(tool_name, request_id, current_user, params)
  track_start_event(tool_name, request_id, current_user, tool: tool, params: params)
  configure_tool_credentials(tool, current_user)
  enforce_tool_governance!(tool, tool_name, request_id, current_user, params)
  execute_tool_with_tracking(tool, request, params, tool_name, request_id, current_user)
end
```

`track_finish_event` is reached on every path:

| Path | Events |
| --- | --- |
| The tool succeeds | `ai_tool_invoked`, outcome `success` |
| The tool raises | `ai_tool_invoked` and `ai_tool_execution_failed`, outcome `error` |
| The tool returns `isError: true` | Same. CE wraps the response in a synthetic `ToolResponseError`, added in merged [!251428](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/251428) |
| A tool rule denies the call | Same, with `failure_reason: unauthorized`. The tool never runs |
| The tool name is unknown | Same, with `failure_reason: not_found` |
| The call names too many containers, or several where only one is allowed (`mcp_container_lookup_cap`) | Same, with `failure_reason: bad_request`. The containers cannot be resolved, so the call is audited in the caller's default namespace |

`track_start_event` records nothing for audit. It only memoizes the arguments as the agent sent them, because aggregated tools such as `save_merge_request` reassign `params[:arguments]` to the shape they dispatch, and a later read would see that instead.

Auditing never raises. `capture_audit_events` rescues `StandardError` and reports it to `Gitlab::ErrorTracking` tagged with the tool name. A governance gap is preferable to breaking a tool call. The gap is silent to whoever reads the audit log, which is what the proposed counter in [Observability](#observability) is for.

### Session inference and the sliding window

MCP is stateless. Session ids were removed from the MCP specification in the 2026-07-28 revision, so there is nothing on the request to group calls by. `Mcp::Audit::ResolveSessionService` infers a session from a sliding window held in `Gitlab::Redis::SharedState`:

| Setting | Value | Effect |
| --- | --- | --- |
| `IDLE_EXTENSION` | 15 minutes | Each call pushes expiry to now + 15 minutes |
| `MAX_DURATION` | 30 minutes | Absolute cap from session start. The idle extension never pushes past it, so a continuously active agent rolls into a fresh session every 30 minutes |
| Redis key | `mcp:audit:session:<user_id>:<application_id or 'pat'>:<container class>:<container id>` | One window per user, per OAuth application, per container |
| Payload | JSON: `session_id`, `started_at`, `expires_at` | |
| Open set | `mcp:audit:open`, a sorted set of session ids scored on expiry | What the sweeper reads. See [Closing sessions](#closing-sessions) |

Both bounds are evaluated in Ruby, not left to the Redis TTL. The TTL is a cleanup mechanism, not the source of truth, so a key that outlives its window cannot silently extend a session.

Minting a new session is create-then-claim: build the `Ai::Governance::Session` row, then claim the Redis key with `SET NX`. Losing the claim destroys the short-lived orphan row and resumes the winner's session instead. The reverse order, reserving the key first, would leave the losing tool call unaudited while the row is still being created. `Gitlab::ExclusiveLease#in_lock` is deliberately not used: it sleeps between retries and is documented as unsuitable for a webserver thread. `ai_agent_session_started` is emitted only once the claim is held, so a destroyed orphan never sends one.

If a resumed key points at a session row that no longer exists, the stale key is deleted before minting a replacement. Otherwise it would block the `SET NX` claim forever.

### The session row

`ai_governance_sessions`, model `Ai::Governance::Session`, was added by [!256344](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256344) and is shared by GitLab Duo sessions and every external-agent source: Claude Code through the Compliance API, Claude Code through glab, and MCP.

| Column or constraint | What it does |
| --- | --- |
| `namespace_id`, `NOT NULL` | The sharding key. A project-scoped row stores the project namespace id, so a group hierarchy lookup stays a single `namespace_id IN (...)`. `project_id` is recorded alongside it |
| `enum :source` | `gitlab_duo`, `claude_code_compliance_api`, `claude_code_glab`, and `mcp` |
| `enum :status` | Mirrors `Ai::DuoWorkflows::Workflow`'s state machine values. MCP sessions are only ever `running` or `finished` |
| `external_xid` | A GitLab-minted UUID for MCP, because the protocol carries no session identifier |
| `ExactlyOnePresentValidator` on `workflow_id`/`external_xid` | A row is either Duo-sourced or externally sourced, never both, never neither |
| `namespace_id` loose foreign key, `async_delete` | Deleting a namespace deletes its sessions, matching `ai_audit_events` |
| No foreign key on `project_id` or `user_id` | Audit data outlives the entities it describes |
| `agent_type`, text, limit 50 | The client slug |

Because `external_xid` is minted by us, the unique index on `(namespace_id, source, external_xid)` cannot catch two requests racing to open the same window. The Redis `SET NX` claim is the only thing that deduplicates.

Session rows are written whether or not the namespace has `ai_audit_events_storage_enabled`, as Duo and glab sessions are. That setting gates event storage, not sessions, and streamed events reference the session even when they are not stored. Volume is bounded to one row per user, application and container per 30-minute window.

**Pending change.** [!270253](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270253), open at the time of writing ([gitlab-org/gitlab#637670](https://gitlab.com/gitlab-org/gitlab/-/work_items/637670), confidential), gates the whole capture path on `ai_governance_enabled` for the receiving namespace, checked before the session row is written. It reuses the gate the project policy already applies to external agent sessions. The setting is off by default, so once it merges a call that falls back to a personal namespace on GitLab.com records nothing: no session row, no events, no streaming. The paragraph above describes the behaviour on master today, and this document is updated when that merge request merges.

### Agent identity

`clientInfo` arrives once, on `initialize`, and cannot be correlated to a later `tools/call` on a stateless protocol. The OAuth application behind the request is the only identity that survives, read from `Current.token_info[:token_application_id]`.

OAuth is the main way to connect an IDE or CLI to the GitLab MCP server, and most clients register through RFC 7591 dynamic client registration (`POST /oauth/register`, unauthenticated), where GitLab prefixes the declared name with `[Unverified Dynamic Application]`. A personal access token carries no application at all, so PAT callers collapse into one session per user and container and record `unknown`.

The declared name is mapped onto a canonical slug by an ordered regex table, first match wins:

| Slug | Pattern |
| --- | --- |
| `claude-code` | `/claude[\s_-]*code/i` |
| `opencode` | `/open[\s_-]*code/i` |
| `cursor` | `/\bcursor\b/i` |
| `codex` | `/\bcodex\b/i` |
| `unknown` | no pattern matches |

Short names are anchored on word boundaries, because an unanchored `/cursor/` claims "Precursor AI" and `/codex/` claims "Codexity". The slug space is shared with `Ai::ExternalAgents::AgentIdentity::AGENT_TYPES` and glab-driven sessions.

**The application name is declared by the client at registration and GitLab never verifies it.** A client can register as "Cursor" and be opencode. So `agent_type` is attribution, not authentication, and must never be used for authorization. The raw claim stays in `details` as `oauth_application_name`, alongside `oauth_application_id`, so the two can be compared.

#### Duo Agent Platform tokens

Duo Agent Platform hands composite tokens carrying the `ai_workflows` and `mcp` scopes both to its own executor and to the external agents it runs in CI. The scope cannot tell the two apart, and the epic's success criterion is that every MCP tool call produces an event. So these calls are audited like any other and tagged with `via: duo_agent_platform` and the `token_id`, never filtered. A consumer can line them up with the Duo Workflow Service's own events.

### The event vocabulary and details payload

Four event names, all already in `AuditEvents::AiAuditEvent::ALLOWED_EVENT_NAMES` and in the registry under `ee/config/audit_events/types/`. No new names:

| When | `event_name` |
| --- | --- |
| Session inferred and minted | `ai_agent_session_started` |
| Every tool call, once it finishes | `ai_tool_invoked` |
| The call raised, returned `isError`, was denied, or named an unknown tool | `ai_tool_execution_failed`, in addition |
| Sliding window lapses | `ai_agent_session_ended` |

`details` is built in `Mcp::Audit::CaptureEventService`, with nil keys compacted away:

| Key | Content |
| --- | --- |
| `mcp_server` | Constant `'core'` |
| `agent_initiated` | Always `true`. This is the epic's core requirement |
| `agent_name` | The normalised slug |
| `oauth_application_id`, `oauth_application_name` | Raw, unverified, prefix included |
| `tool_name` | As called, truncated to 255 characters |
| `dispatched_tool_name` | The sub-tool an aggregated tool routed to, for example `update_merge_request` behind `save_merge_request` |
| `outcome` | `success` or `error`, on both tool events. It follows the error, so the `ai_tool_invoked` event of a failed call says `error` |
| `failure_reason` | Why a call failed, for example `unauthorized` for a tool rule denial or `not_found` for an unknown tool |
| `duration_s`, `error_class`, `error_message` | Error message truncated to 255 |
| `arguments` | See below |
| `via`, `token_id` | Only for Duo Agent Platform tokens |

Arguments are recorded as the agent sent them, before any aggregated tool rewrites them. They pass through `ActiveSupport::ParameterFilter` with `API::API::LOG_FILTERS`, the same list the MCP request log uses, so tokens and secrets are redacted while resource ids are kept. They are then capped: if the JSON form exceeds 10 kilobytes, the whole hash is replaced with `{ 'omitted' => 'arguments exceeded size limit' }`. Invalid UTF-8 does the same.

Known gap: `LOG_FILTERS` is tuned for API request logging, not tool arguments, and over-redacts. An issue `title` came back as `[FILTERED]` in a real capture. An audit-specific filter list is outstanding work.

### Linking audit events to a session

[!256738](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256738) added `ai_governance_session_id` to `ai_audit_events`, and [!257843](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257843) added it to the ClickHouse table and its CSV row. Our events set it and leave `workflow_id` null. `AnyFieldValidator` and `check_ai_audit_event_has_workflow_or_session` require at least one of the two. The column is also in `STREAMABLE_ATTRIBUTES`, so streamed events carry it ([#630097](https://gitlab.com/gitlab-org/gitlab/-/work_items/630097)).

`ai_governance_sessions` itself replicates to ClickHouse as `siphon_ai_governance_sessions` through Siphon, added by [!256732](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256732). Siphon reads the PostgreSQL logical replication stream, so the sweeper's bulk `UPDATE` replicates like any other write.

### The write path

`CaptureEventService#execute` hands one attributes hash to the existing `Ai::DuoWorkflows::ProcessAuditEventsWorker`. That worker already applies the `ai_audit_events_storage_enabled` cascading setting (default **false**), the ClickHouse buffer or PostgreSQL `bulk_insert!`, SIEM streaming, and `audit_json.log`. It retries up to 9 times and dedupes on `cloud_event_id`. Nothing downstream is built for this design.

Sidekiq rejects non-native JSON, so `job_attributes` normalises three typecast values before enqueuing: `created_at` to `iso8601(6)`, `ip_address` to a string, and `details` through `as_json`. `job_attributes` is public so the sweeper can enqueue one job for a whole batch, and a failed call can send both of its events in one job.

The sibling [Claude Compliance API Ingestion](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20750) design extracts this write path out of `ProcessAuditEventsWorker` into a shared service, and our call site moves when that extraction lands. Reusing the worker as it stands was assumed to be affordable, because MCP volume is bounded by real interactive tool calls. At 100% on GitLab.com that assumption held for stored events but not for the worker, which now receives roughly one job per tool call, most of them storing nothing. See [Scale and capacity](#scale-and-capacity).

### Scoping

The session's container decides which customer's audit log and SIEM stream receives the session's events, so it is permission checked, unlike telemetry attribution.

The tool declares which argument names its container, through `Mcp::Tools::Concerns::GovernanceContainerResolver`. `get_pipeline` spells it `id` where `get_project` spells it `project_id`, so a call is scoped to the resource it touched rather than to the argument names telemetry happens to know. The same resolution is shared with telemetry and with tool rule governance and is memoized, so it runs once per call. Behind `mcp_container_lookup_cap`, one call can name at most 20 projects or groups by path, and an unknown tool triggers no lookups.

The container is then chosen in `audit_session_container`:

1. The resolved project, if the caller is a member of it
2. Otherwise the resolved group, if the caller is a member of it
3. Otherwise `current_user.user_preference.duo_default_namespace_with_fallback || current_user.namespace`

**Membership, not readability.** `read_project` passes for any signed-in user on a public project, so a readability check would put a non-member's username, IP address and tool arguments into the project owner's audit stream. Membership is `max_member_access_for_user >= GUEST`, which counts instance admins and organization owners as `OWNER`. Neither is an outsider: both already administer the resource.

The consequence, recorded for the follow-up: when a group's tool rule denies a call from a non-member, the denial is audited in the caller's own namespace, and the group that blocked it never sees it. An event type for non-member access, for example with a public suffix, is the proposed follow-up. It is tracked in [gitlab-org/gitlab#637671](https://gitlab.com/gitlab-org/gitlab/-/work_items/637671) (confidential), under the follow-up epic and owned by `group::ai governance`. The issue sits in the Backlog milestone and has no assignee, so no individual DRI is recorded for it yet.

Each event takes its scope from its session: `project_id` when the session is project-scoped, otherwise `namespace_id`. That satisfies `check_547b01c40f` (exactly one of the two) and keeps every event of a session in the same stream. It never uses a `Namespaces::ProjectNamespace` as the event scope, because `ai_audit_events_storage_enabled` cascades through groups and projects only, and events scoped to a project namespace were observed being silently dropped.

### Closing sessions

MCP clients never signal disconnection, so a session only ends by timing out. `Mcp::Audit::CloseIdleSessionsWorker` runs every 5 minutes and delegates to `Mcp::Audit::CloseIdleSessionsService`, which has two passes and stops after 3 minutes. Both passes read the oldest sessions first, so a run that stops early resumes where it left off.

| Pass | How it finds sessions | `session_finished_at` |
| --- | --- | --- |
| Lapsed | `ZRANGEBYSCORE mcp:audit:open 0 now`, 1,000 at a time | The instant the window lapsed, which is the sorted set score. The sweep runs minutes later, so its own clock would overstate every session |
| Stale | `Ai::Governance::Session.mcp.running` started over 1 hour ago, oldest first, 1,000 at a time | `session_started_at + MAX_DURATION`, capped at now |

The stale pass is the backstop for losing Redis, which holds the window. It is served by a partial index on `session_started_at` covering running MCP sessions only, so it stays small as the table grows across every session source.

For each batch:

1. Re-read the scores with one `ZMSCORE`. A tool call can extend a window between the range read and the close, and finishing a session that is live again would send the next call's events to a finished session.
1. Finish the batch in one statement, `Ai::Governance::Session.finish_running!`: an `UPDATE ... FROM (VALUES ...) ... WHERE status = running RETURNING id`. It sets `status`, `session_finished_at` and `updated_at`. It runs on the primary, because the load balancer sends `select_*` calls to a replica.
1. Enqueue one `ProcessAuditEventsWorker` job with an `ai_agent_session_ended` event for each session the statement actually finished. A run overlapping another, as a deferred run can, sends nothing for rows the other already closed.
1. Remove the ids from the open set. A lost `ZREM` is repaired on the next run, because ids with no running row left are pruned. That is also why the enqueue comes first: a lost enqueue is repaired by nothing.

The statement bypasses validations and callbacks on purpose. The table has no triggers and the model no callbacks, and Siphon replicates the change from the replication stream. One statement means a failure leaves no half-finished batch behind, so the next run retries the batch whole.

Worker config: `CronjobQueue` (so `retry: false`, and the schedule is the retry), `idempotent!`, `data_consistency :sticky`, `feature_category :audit_events`, `urgency :low`, `defer_on_database_health_signal :gitlab_main_org, [:ai_governance_sessions]`.

### Observability

Auditing is best effort by design, so a gap stays invisible unless something counts it. The only signal today is the `Gitlab::ErrorTracking` report from the rescue in `capture_audit_events`, which says an exception happened but not how many calls went unaudited. The sweeper's lost enqueues produce no signal at all.

Outstanding work, and the measurable criterion for the rollout: a counter incremented wherever an event is dropped, labelled by drop point and error class.

| Drop point | What a non-zero value means |
| --- | --- |
| The `capture_audit_events` rescue | A tool call ran and none of its events were enqueued |
| The sweeper's enqueue, after the batch update | A session is correctly finished, but its `ai_agent_session_ended` is lost |
| A session whose user was deleted | Expected rather than a fault, counted apart so it never inflates the two above |

The denominator already exists. `finish_mcp_tool_call` is tracked for the same calls, before `capture_audit_events` and outside its rescue, so the share of calls that reached the audit pipeline is measurable without a second instrumentation point.

Known gap: if the enqueue itself fails after the update, for example when Redis for Sidekiq is unavailable, that batch's `ai_agent_session_ended` events are lost while the sessions stay correctly finished. The same is true of every producer in the AI audit pipeline, which all enqueue through `ProcessAuditEventsWorker`. A follow-up proposes a deterministic `cloud_event_id` derived from the session, so the event can be safely re-emitted and deduplicated downstream. Sessions whose user was deleted are finished with no event, because there is nobody to attribute it to.

### Scale and capacity

The capture path costs one Redis read and one enqueue per tool call, which the rollout confirmed is affordable. The enqueue is what was underestimated.

Over the 24 hours to 2026-11-12, with the flag fully on, `ProcessAuditEventsWorker` took about 21 new jobs per second, roughly one per MCP tool call, against 0.06 per second over the weekend before the rollout started. It ran about 81 executions per second, 71% of them database-health deferrals re-running the same job. Running jobs averaged 208 and peaked at 4,376, and the concurrency-limit queue peaked at about 187,000 jobs on 2026-11-12. Only about 2.8 events per second were stored, because storage is opt-in per namespace and streaming is opt-in per organization, so most batches were built, queued in Redis and then discarded by `AuditEvents::AiAuditEvents::WriteService`. Reported on the rollout issue, [gitlab-org/gitlab#637966](https://gitlab.com/gitlab-org/gitlab/-/work_items/637966).

| Change | What it does | Status |
| --- | --- | --- |
| [!270814](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270814) | Skips the enqueue when the container has neither storage nor streaming enabled, mirroring the `stored_or_streamed?` guard the Duo Workflow ingest path already applies. The guard runs after the session is resolved, so session rows and `ai_agent_session_started` are unaffected, and those stay at one per window per caller | In review |
| [!267228](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267228) | Writes AI audit events straight to ClickHouse behind `ai_audit_events_direct_clickhouse_insert`, with a circuit breaker, an insert cap and a short retry window, instead of the Redis write buffer that reached 6.4 GB | In review |
| Audit event streaming over [NATS](/handbook/engineering/architecture/design-documents/audit_events_streaming_using_nats/) | The longer-term path for the pipeline as a whole, not specific to MCP | Proposed |

The skip removes the jobs that do nothing, not the calls. If storage is enabled broadly, the enqueue rate returns, so the pipeline work above is what keeps this design affordable at that point rather than anything in the capture path.

### Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Client as MCP client
    participant CallTool as CallTool#invoke
    participant Resolve as ResolveSessionService
    participant Redis as Gitlab::Redis::SharedState
    participant Capture as CaptureEventService
    participant Worker as ProcessAuditEventsWorker
    participant Tool as MCP tool

    Client->>CallTool: tools/call
    CallTool->>CallTool: fetch_tool, track_start_event (memoize arguments)
    CallTool->>CallTool: enforce_tool_governance!
    CallTool->>Tool: execute(request, params)
    Tool-->>CallTool: result, or raises, or isError: true
    CallTool->>CallTool: track_finish_event
    CallTool->>CallTool: Feature.enabled?(scope root, already resolved for logging)
    CallTool->>CallTool: audit container (membership checked)
    CallTool->>CallTool: Feature.enabled?(container.root_ancestor)
    CallTool->>Resolve: execute
    Resolve->>Redis: GET session key
    alt no session, or window lapsed
        Resolve->>Resolve: create Ai::Governance::Session row
        Resolve->>Redis: SET NX session key, ZADD mcp:audit:open
        alt claim lost
            Resolve->>Resolve: destroy orphan row, resume winner's session
        else claim held
            Resolve->>Capture: kind: session_started
            Capture->>Worker: perform_async
        end
    else within window
        Resolve->>Redis: SET session key, ZADD mcp:audit:open (extend)
    end
    CallTool->>Capture: kind: tool_invoked
    opt failed, denied, or unknown tool
        CallTool->>Capture: kind: tool_failed
    end
    CallTool->>Worker: perform_async (one job for the call's events)
    CallTool-->>Client: result
```

A denied or unknown-tool call raises before the tool runs, but still passes through `track_finish_event` first.

The cron sweeper runs independently of any request:

```mermaid
sequenceDiagram
    autonumber
    participant Cron as CloseIdleSessionsService
    participant Redis as mcp:audit:open sorted set
    participant DB as ai_governance_sessions
    participant Worker as ProcessAuditEventsWorker

    loop lapsed pass, until empty or 3 minutes
        Cron->>Redis: ZRANGEBYSCORE 0 now LIMIT 1000
        Cron->>DB: load running MCP sessions for those ids
        Cron->>Redis: ZMSCORE (drop sessions extended since)
        Cron->>DB: UPDATE ... SET status = finished ... RETURNING id
        Cron->>Worker: perform_async(session_ended for each finished row)
        Cron->>Redis: ZREM closed and dead ids
    end
    loop stale pass, until empty or 3 minutes
        Cron->>DB: running MCP sessions started over 1h ago, oldest first, LIMIT 1000
        Cron->>DB: UPDATE ... SET status = finished ... RETURNING id
        Cron->>Worker: perform_async(session_ended for each finished row)
        Cron->>Redis: ZREM ids
    end
```

### Data model

```mermaid
erDiagram
    USERS ||--o{ AI_GOVERNANCE_SESSIONS : "user_id"
    NAMESPACES ||--o{ AI_GOVERNANCE_SESSIONS : "namespace_id"
    PROJECTS ||--o{ AI_GOVERNANCE_SESSIONS : "project_id, optional"
    AI_GOVERNANCE_SESSIONS ||--o{ AI_AUDIT_EVENTS : "ai_governance_session_id"
    REDIS_WINDOW ||--o| AI_GOVERNANCE_SESSIONS : "session_id, points at"

    REDIS_WINDOW {
        string key "mcp:audit:session:user:app:container"
        string session_id
        int started_at
        int expires_at
    }
    AI_GOVERNANCE_SESSIONS {
        bigint namespace_id "NOT NULL, sharding key; project rows store the project namespace id"
        bigint project_id "optional, recorded alongside namespace_id"
        text external_xid "GitLab-minted UUID for MCP"
        smallint source "mcp"
        smallint status "running, then finished"
        timestamptz session_started_at
        timestamptz session_finished_at "set by the sweeper"
        text agent_type "claude-code, opencode, cursor, codex, unknown"
    }
    AI_AUDIT_EVENTS {
        uuid cloud_event_id
        bigint ai_governance_session_id
        bigint workflow_id "null for MCP events"
        bigint project_id "exactly one of project_id/namespace_id, taken from the session"
        bigint namespace_id
        text event_name "existing ai_ names, no new registry entries"
        text details "agent_initiated, agent_name, tool_name, dispatched_tool_name, outcome, failure_reason, arguments"
    }
```

`REDIS_WINDOW` is not a table. It is a Redis key with a TTL, shown here because it is what points a tool call at its session. The open set, `mcp:audit:open`, sits alongside it.

`DUO_WORKFLOWS_WORKFLOWS` and `DUO_WORKFLOW_SESSION_ARTIFACTS` are deliberately absent: this design writes to neither.

## Schema changes

| Change | Adds | Status |
| --- | --- | --- |
| [!256344](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256344) | The `ai_governance_sessions` table | Merged |
| [!256738](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256738) | `ai_governance_session_id` on `ai_audit_events` | Merged |
| [!256732](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256732) | ClickHouse replication of the table, `siphon_ai_governance_sessions` | Merged |
| [!257843](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257843) | `ai_governance_session_id` on the ClickHouse `ai_audit_events` table | Merged |
| [!260243](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/260243) | Partial index `index_ai_governance_sessions_on_started_at_mcp_running` on `session_started_at` where `source = 3 AND status = 1` | Merged |

The tool-call change, !260242, adds no migration.

## Product-visible surfaces

MCP sessions are readable through the governance sessions API: the GraphQL `SessionSource` enum includes `mcp`, the external agent filter includes it, and the session artifact export reads `siphon_ai_governance_sessions` with its audit events. The backend read path, [#630095](https://gitlab.com/gitlab-org/gitlab/-/work_items/630095) and [#630657](https://gitlab.com/gitlab-org/gitlab/-/work_items/630657), is closed.

Still open, and not ours: the AI Governance dashboard migration to the new table, [#630706](https://gitlab.com/gitlab-org/gitlab/-/work_items/630706), and counting external agent tool calls in the tool calls card, [#630971](https://gitlab.com/gitlab-org/gitlab/-/work_items/630971).

Because nothing of ours writes to `duo_workflows_workflows`, MCP sessions never appear in the `duoWorkflowWorkflows` list, never get a raw `mcp` title on the Agent Sessions page, and never feed the `agent_identity_id` agent metrics.

## Rollout

Behind feature flag `mcp_session_audit_events`, milestone 19.6, group `group::ai governance`, rollout issue [gitlab-org/gitlab#637966](https://gitlab.com/gitlab-org/gitlab/-/work_items/637966). The flag reached 100% of actors on GitLab.com on 2026-11-09, and [!269526](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269526) then changed it from `type: wip`, `default_enabled: false` to `type: beta`, `default_enabled: true`, which keeps a kill switch for GitLab Self-Managed.

The flag is checked against the root ancestor of the namespace the events go to, not against the user, so turning it off for a group covers every member's calls into that group and a group never sees a stream holding some members' calls and not others. It is checked twice: first against the root of the scope the logging code has already resolved, so an instance that has disabled it does no membership or default namespace lookups, and then against the namespace the events actually go to. Both checks pass by default, including for calls that fall back to the caller's own namespace.

Four gates now decide what a call records:

| Gate | Default | What it controls |
| --- | --- | --- |
| `mcp_session_audit_events` | On | The capture path as a whole. A kill switch rather than a rollout lever |
| `ai_audit_events_storage_enabled`, cascading through groups and projects | Off | Whether events are stored |
| Streaming destinations configured on the organization | None | Whether events leave GitLab. Independent of the storage setting |
| `ai_governance_enabled`, pending in [!270253](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270253) | Off | Proposed: the session row, the events and the streaming, all skipped unless the receiving namespace has AI Governance on. See [The session row](#the-session-row) |

Most GitLab.com calls therefore pass the flag and then store and stream nothing, which is the load [Scale and capacity](#scale-and-capacity) describes.

Flag removal criterion, replacing the rollout criterion now that the flag is on: the dropped-event counter described in [Observability](#observability) stays at zero, measured against the `finish_mcp_tool_call` internal events for the same calls, and `ProcessAuditEventsWorker` holds at its post-skip rate once [!270814](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270814) merges. The counter does not exist yet, so the flag is watched through error tracking and the worker's Sidekiq metrics alone.

## Verification

Verified end-to-end against a local GDK with real HTTP MCP calls and real opencode sessions: sessions minted and resumed correctly inside the window, tool calls audited, events reaching `audit_json.log` and the streaming path, and the slug normalising `"OpenCode"` to `"opencode"`.

## Alternative Solutions

| Option | Verdict |
| --- | --- |
| A private, MCP-only session table | Not built. `ai_governance_sessions` is shared across every session source, and a private table alongside it would need its own read path and UI |
| Read a session id off the MCP request | Not possible. Session ids were removed from the MCP specification in the 2026-07-28 revision |
| Trust `clientInfo` from `initialize` for the agent name | Rejected. It cannot be correlated to a later `tools/call` on a stateless protocol, and it is no more verified than the OAuth application name |
| Emit `ai_tool_invoked` before the tool runs | Rejected. The event would need a `pending` outcome that nothing later resolves, and a failure would then need a second event to correct it |
| One event per call, `ai_tool_execution_failed` replacing `ai_tool_invoked` on failure | Rejected in review. Tool usage stats and SIEM queries for invoked tools count only `ai_tool_invoked`, so they would miss exactly the calls a policy stopped |
| Scope sessions by readability | Rejected in review. It would stream non-members' identities and arguments into the owner's audit log for any public project |
| Skip Duo Agent Platform tokens | Rejected in review. The same tokens are given to external agents in CI, and the epic asks for every MCP call to be audited. Tagged instead |
| Close sessions from model callbacks | Rejected. The sweeper finishes a batch in one statement, which skips callbacks. Emitting from the sweeper keeps one owner for the event |
| Provider-prefixed event names, `ai_mcp_*` | Open question. `details` already carries `mcp_server`, `agent_initiated` and `agent_name`, so a SIEM reader can tell an MCP call apart without a new name. Against that, event names are a customer-facing contract that is cheap to change now and expensive later. Raised on #617274 |

## Related work

1. Epic: [MCP Server Audit Event Coverage for Agent Actions](https://gitlab.com/groups/gitlab-org/-/epics/22496)
1. Implementation planning: [gitlab-org/gitlab#604733](https://gitlab.com/gitlab-org/gitlab/-/work_items/604733)
1. Session sweeper: [!260243](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/260243) (merged)
1. Tool call audit events: [!260242](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/260242) (merged)
1. Flag default enabled: [!269526](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269526) (merged), rollout issue [gitlab-org/gitlab#637966](https://gitlab.com/gitlab-org/gitlab/-/work_items/637966)
1. Skipping the enqueue when nothing is stored or streamed: [!270814](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270814) (in review)
1. Gating capture on `ai_governance_enabled`: [!270253](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/270253) (in review), [gitlab-org/gitlab#637670](https://gitlab.com/gitlab-org/gitlab/-/work_items/637670) (confidential)
1. Direct ClickHouse inserts for AI audit events: [!267228](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/267228) (in review)
1. Client Type alignment: [gitlab-org/gitlab#617274](https://gitlab.com/gitlab-org/gitlab/-/work_items/617274) (confidential)
1. Shared-table writers: [gitlab-org/gitlab#607926](https://gitlab.com/gitlab-org/gitlab/-/work_items/607926)
1. Sibling design: Claude Compliance API Ingestion, [handbook!20750](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20750)
1. Complementary design: [GAIG Stage 1 Backend Architecture](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/20111)
1. Tool call status reporting: [!251428](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/251428) (merged)
1. `agent_type` on session artifacts: [!252345](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/252345) (merged)
1. `ai_governance_sessions` table: [!256344](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256344), issue [gitlab-org/gitlab#629762](https://gitlab.com/gitlab-org/gitlab/-/work_items/629762) (merged)
1. Audit event linkage to the new table: [!256738](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256738) (merged)
1. ClickHouse replication of the new table: [!256732](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256732) (merged)
1. `ai_governance_session_id` in ClickHouse: [gitlab-org/gitlab#630663](https://gitlab.com/gitlab-org/gitlab/-/work_items/630663), [!257843](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257843) (merged)
1. Duo sessions written into the new table: [!256733](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/256733) (merged)
1. Session-aware streamed payload: [gitlab-org/gitlab#630097](https://gitlab.com/gitlab-org/gitlab/-/work_items/630097) (closed)
1. Read path over the new table: [gitlab-org/gitlab#630095](https://gitlab.com/gitlab-org/gitlab/-/work_items/630095) (closed), [gitlab-org/gitlab#630657](https://gitlab.com/gitlab-org/gitlab/-/work_items/630657) (closed), [gitlab-org/gitlab#630706](https://gitlab.com/gitlab-org/gitlab/-/work_items/630706) (open)
1. Tool call counts for external agents: [gitlab-org/gitlab#630971](https://gitlab.com/gitlab-org/gitlab/-/work_items/630971) (open)
1. Container lookup cap: [gitlab-org/gitlab#634980](https://gitlab.com/gitlab-org/gitlab/-/work_items/634980)
1. Non-member denials and the audit stream that records them: [gitlab-org/gitlab#637671](https://gitlab.com/gitlab-org/gitlab/-/work_items/637671) (confidential), under follow-up epic [gitlab-org&24279](https://gitlab.com/groups/gitlab-org/-/epics/24279) (confidential)
1. `agentType` in the AI audit event report: [!254887](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/254887) (merged)

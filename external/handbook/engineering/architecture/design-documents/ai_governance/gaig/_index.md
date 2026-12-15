---
title: GAIG Stage 1 Backend Architecture
description: "Backend architecture for Stage 1 of GitLab AI Governance (GAIG): capturing agent identity and session data from locally-running external agents into GitLab."
status: proposed
creation-date: "2026-06-17"
authors: ["@jeanvdw"]
coaches: []
dris: []
owning-stage: "~devops::software_supply_chain_security"
participating-stages: []
toc_hide: true
---

{{< engineering/design-document-header >}}

## Summary

This document describes the backend architecture for Stage 1 of GitLab AI
Governance (GAIG): getting agent identity and session data from
locally-running external agents into GitLab with zero latency impact on the
developer.

Stage 1 covers four agents. Claude Code and OpenCode are captured through
hooks. Codex and Cursor, which glab installs no hooks for, are captured by a
fallback periodic sync job that scans their local transcripts. Stage 1
establishes the data model, API endpoints, service classes, authorization
model, hook delivery strategy, and sync architecture that all subsequent GAIG
stages build on.

### External Connected Agent Identity and External Agents in DAP

This document is about External Connected Agent (ECAs) that run outside GitLab. Do not confuse them
with External Agents in the Duo Agent Platform (DAP), which run inside it:

| | ECA Identity (this document) | External Agents in DAP |
|---|---|---|
| What it is | An external agent, such as Claude Code, running on a developer's own machine | An AI Catalog item of type `third_party_flow` |
| Where it runs | The developer's machine, outside GitLab | GitLab CI/CD, from a Docker image and commands |
| Who starts it | The developer, in their own terminal or editor | GitLab, from a trigger such as an assignment or a mention |
| Identity | An `ai_agent_identities` record: agent type, machine, user, and project | The AI Catalog item and its consumers |
| How GitLab sees it | `glab` uploads the agent's local transcript | GitLab runs it, so its activity is already in GitLab |

A ECA Identity identifies the agent instance, not the agent product:
the same agent type on two machines, or for two projects, is two identities.

The two concepts share one setting. The GAIG endpoints require the
`duo_external_agents_enabled` application setting and the `ai_catalog`
licensed feature (see [Authorization](#authorization)), so turning off
External Agents in DAP also turns off GAIG capture.

## Motivation

Developers are increasingly using external AI coding agents such as Claude
Code, OpenCode, Codex, and Cursor alongside GitLab. These agents read and
write files, run shell commands, create commits, and open merge requests, but
GitLab has no visibility into this activity. There is no record of which agent
acted, when, on which project, or on whose behalf.

Stage 1 solves the visibility problem: every agent session is captured, every
tool call is recorded as an audit event, and the data is available in the
GitLab governance UI for governance, compliance, and attribution purposes.

### Goals

- Record every external agent session against the GitLab project, user, and
  machine it ran on, with the agent type that ran it.
- Record each prompt, tool call, tool result, and model response as an audit
  event that the governance UI can query by namespace, project, and user.
- Add no latency to the developer's agent session. Uploads happen in the
  background and never block a turn.
- Capture sessions as completely as is practical, on a best-effort basis.
  Failed uploads are retried, and the fallback periodic sync picks up
  sessions whose hooks were missed, but capture still depends on the
  developer's machine running `glab` (see
  [Fallback Periodic Sync](#fallback-periodic-sync)).
- Cover Claude Code, OpenCode, Codex, and Cursor, including agents that offer
  no hooks.
- Work for individual developers with a single `glab govern setup`, and for
  Claude Code Enterprise through managed settings, without other
  infrastructure.
- Upload only what governance needs. `glab govern setup` names what will be
  uploaded and asks for confirmation before installing anything.
- Establish the data model, API, and authorization model that later GAIG
  stages build on.

### Non-Goals

- Enforcing policy or blocking agent actions. Stage 1 records what agents do,
  and leaves enforcement to later stages.
- Uploading tool output or the text of model responses.
- Capturing sessions that run outside a Git repository with a GitLab remote.
- Supporting Windows. The hooks use POSIX shell syntax, and the fallback
  sync uses launchd and systemd.
- Writing Duo sessions. They share the `ai_governance_sessions` table but are
  written by the existing Duo Workflows pipeline.
- Designing the governance UI. This document covers the backend and the CLI.

## Proposal

Stage 1 adds three pieces:

1. **Capture on the developer's machine, by `glab`.** `glab govern setup`
   installs Claude Code `Stop` and `SessionEnd` hooks and a scheduled
   fallback job. After every agent turn, the hook runs
   `glab govern audit sync` in the background. It reads the new part of the
   agent's local transcript, converts it to audit events, and uploads them to
   the project of the Git repository the agent runs in. Every 30 minutes,
   the fallback job retries anything the hooks missed, completes idle
   sessions, and finds Codex and Cursor sessions by scanning their
   transcripts, because those agents offer no hooks.
1. **A project-scoped REST API.** Four endpoints register an agent identity,
   create and complete a session, and write audit events in bulk. Each
   endpoint is idempotent, so a retry never duplicates a session or an event.
1. **A unified data model.** A new `ai_governance_sessions` table holds both
   Duo and external agent sessions, sharded by namespace for the governance
   UI. `ai_agent_identities` records which agent ran on which machine, and
   `ai_audit_events` holds the events.

```mermaid
flowchart LR
    Agent[Agent session] -->|transcript on disk| Hook[Stop and SessionEnd hooks]
    Agent -->|transcript on disk| Job[Fallback periodic sync]
    Hook --> glab[glab govern audit sync]
    Job --> glab
    glab -->|identities, sessions, audit events| API[GitLab REST API]
    API --> DB[(ai_governance_sessions\nai_agent_identities\nai_audit_events)]
    DB --> UI[Governance UI]
```

Pros:

- No change to the agents themselves, and no latency added to them.
- Reading the transcript, rather than intercepting the agent, captures local
  tool calls that never pass through GitLab.
- Developers authenticate with the `glab` credentials they already have, and
  sessions are attributed to the project of the repository they ran in.
- Idempotent endpoints and a local cursor make every upload safe to retry.

Cons:

- Capture depends on `glab` being installed and set up on each machine,
  except for Claude Code Enterprise.
- Each agent's transcript format must be parsed and kept up to date, and
  some agents record less than others (see
  [Audit Event Types](#audit-event-types)).
- Agents without hooks are synced up to 30 minutes late.
- A developer who installed the hooks with `glab govern setup` can remove
  them, which pauses Claude Code capture. `glab govern doctor` reports
  missing hooks on that machine, but Stage 1 cannot prevent their removal.

The rest of this document describes the design in detail.

## Core Data Model

### Database Tables

| Table | Purpose |
|---|---|
| `ai_agent_identities` | Runtime identity records: one per user, project, machine, and agent type combination |
| `ai_governance_sessions` | Unified session records covering both Duo sessions and external agent sessions |
| `ai_audit_events` | Audit events for agent sessions, stored in Postgres and ClickHouse |

### ai_governance_sessions

`ai_governance_sessions` is the primary session table for GAIG. It supersedes
`duo_workflow_session_artifacts`, which required a `duo_workflows_workflows` row
and could not represent external agent sessions without creating dummy workflow
records.

The table is sharded on `namespace_id`, aligning with the namespace-scoped
governance UI.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | `bigint` | NO | PK |
| `namespace_id` | `bigint` | NO | FK to `namespaces`, sharding key |
| `project_id` | `bigint` | YES | FK to `projects`, optional |
| `user_id` | `bigint` | NO | FK to `users` |
| `workflow_id` | `bigint` | YES | FK to `duo_workflows_workflows`, set for Duo sessions only |
| `created_at` | `timestamp` | NO | |
| `updated_at` | `timestamp` | NO | |
| `session_started_at` | `timestamp` | NO | when the agent session began |
| `session_finished_at` | `timestamp` | YES | when the session ended, null while running |
| `credits_used` | `float` | NO | default 0.0 |
| `source` | `smallint` | NO | enum: `duo(0)`, `external(1)` |
| `status` | `smallint` | NO | enum: `created(0)`, `running(1)`, `finished(2)`, `failed(3)` |
| `external_xid` | `text` | YES | external session ID (e.g. `CLAUDE_CODE_SESSION_ID`), max 255 chars |
| `agent_type` | `text` | YES | allowlisted: `claude-code`, `opencode`, `codex`, `cursor`, max 50 chars |
| `model_used` | `text` | NO | default `''`, max 255 chars |
| `flow_type` | `text` | YES | workflow/flow identifier, max 255 chars |

**Check constraint:** `num_nonnulls(workflow_id, external_xid) = 1` -- exactly
one of `workflow_id` (Duo session) or `external_xid` (external agent session)
must be set. This enforces the session source at the database level.

### Indexes

| Index | Columns | Notes |
|---|---|---|
| `i_ai_governance_sessions_on_namespace_source_external_xid` | `(namespace_id, source, external_xid)` | Unique where `external_xid IS NOT NULL`. Deduplication for external sessions. |
| `i_ai_governance_sessions_on_namespace_started_at_id` | `(namespace_id, session_started_at, id)` | Keyset pagination for the governance UI. |
| `i_ai_governance_sessions_on_namespace_workflow` | `(namespace_id, workflow_id)` | Unique where `workflow_id IS NOT NULL`. One row per Duo workflow. |
| (plain) | `project_id` | Project-scoped queries. |
| (plain) | `user_id` | User-scoped queries. |

### Session Source

The `source` column distinguishes session origins:

| source | Value | Set when |
|---|---|---|
| `duo` | 0 | `workflow_id` is set -- a GitLab Duo Chat or agent session |
| `external` | 1 | `external_xid` is set -- a Claude Code, OpenCode, Codex, Cursor, or other external agent session |

GAIG Stage 1 writes only `external` sessions. `duo` sessions are written by
the existing Duo Workflows pipeline.

### Session States

```mermaid
stateDiagram-v2
    [*] --> created : POST /ai_agent/sessions
    created --> running : first sync with events
    running --> finished : PATCH status=completed (SessionEnd hook, or idle 24h)
    running --> failed : PATCH status=failed
    finished --> [*]
    failed --> [*]
```

### Entity Relationship Diagram

```mermaid
erDiagram
    namespaces ||--o{ ai_governance_sessions : "has many"
    projects ||--o{ ai_governance_sessions : "has many"
    users ||--o{ ai_governance_sessions : "has many"
    duo_workflows_workflows ||--o| ai_governance_sessions : "has one (Duo sessions only)"
    ai_agent_identities ||--o{ ai_governance_sessions : "has many"
    ai_governance_sessions ||--o{ ai_audit_events : "has many"

    ai_agent_identities {
        bigint id PK
        bigint user_id FK
        bigint project_id FK
        text agent_type
        text machine_fingerprint
        timestamp revoked_at
        timestamp created_at
        timestamp updated_at
    }

    ai_governance_sessions {
        bigint id PK
        bigint namespace_id FK
        bigint project_id FK
        bigint user_id FK
        bigint workflow_id FK
        smallint source
        smallint status
        text external_xid
        text agent_type
        text flow_type
        text model_used
        float credits_used
        timestamp session_started_at
        timestamp session_finished_at
        timestamp created_at
        timestamp updated_at
    }

    ai_audit_events {
        bigint id PK
        bigint session_id FK
        bigint project_id FK
        bigint author_id FK
        text event_name
        text cloud_event_id
        jsonb details
        timestamp created_at
    }
```

### Audit Event Types

`glab` sends five event types. Every event's `details` includes `agent_name`
(the session's `agent_type`).

| event_name | Used for | details fields |
|---|---|---|
| `ai_user_input_received` | A prompt the user typed | `input`, `input_truncated` |
| `ai_tool_invoked` | A tool call | `tool_name`, `tool_call_id`, `arguments`, `agent_initiated`, `outcome: pending` |
| `ai_tool_response_received` | A tool call that succeeded | `tool_call_id`, `tool_name`, `outcome`, `duration_s`, `agent_initiated` |
| `ai_tool_execution_failed` | A tool call that failed | `tool_call_id`, `tool_name`, `outcome: error`, `error_message` (max 255 chars), `duration_s`, `agent_initiated` |
| `ai_llm_response_received` | A model response | `model`, `input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens` |

Tool output and the text of model responses are never sent.

Not every agent records everything:

| Agent | What is missing |
|---|---|
| OpenCode | Prompts and responses are not sent. A tool call's outcome is sent only if the call had finished when it was first synced. |
| Codex | Every tool call's outcome is `completed`, because Codex does not record whether it succeeded. |
| Cursor | Only prompts and tool calls are sent, timed by the transcript's last modification, because Cursor records no results, token usage, or timestamps. |

### Size and Age Limits

The server rejects a whole batch if any one event is invalid, so `glab`
enforces the server limits on each event before posting:

- A single value (such as a prompt or a tool argument) over 8 KB is replaced
  with a marker.
- If an event's encoded `details` still exceeds the 10 KB limit, `arguments`
  is replaced with `{"omitted": "arguments exceeded size limit"}` and `input`
  is emptied with `input_truncated: true`.
- Events older than 89 days are dropped, inside the 90-day server limit. A
  session that has never synced and has had no activity in 89 days is not
  uploaded.
- `started_at` is sent only when it is within the 30-day server limit.

### Audit Event Deduplication

`cloud_event_id` is a deterministic UUID derived from the event's source in
the transcript: `uuid.NewSHA1(NameSpaceDNS, "gaig.gitlab.com/" + key)`, where
`key` is the tool call ID for `ai_tool_invoked`, `<tool call ID>:result` for
tool results, `prompt:<ID>` for prompts, and `response:<ID>` for model
responses. The `(cloud_event_id)` unique constraint on `ai_audit_events`
prevents duplicates when a batch is retried.

---

## Agent Identity and Registration

### ai_agent_identities table

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | `bigint` | NO | PK |
| `user_id` | `bigint` | NO | FK to `users` |
| `project_id` | `bigint` | NO | FK to `projects` |
| `agent_type` | `text` | NO | allowlisted: `claude-code`, `opencode`, `codex`, `cursor` |
| `machine_fingerprint` | `text` | NO | SHA-256 hash of machine ID, max 64 chars |
| `revoked_at` | `timestamp` | YES | set when revoked by an admin |
| `created_at` | `timestamp` | NO | |
| `updated_at` | `timestamp` | NO | |

Unique index: `(user_id, project_id, agent_type, machine_fingerprint)`

### Machine fingerprint

`glab` hashes the platform machine ID with an application-specific key using
SHA-256. The raw machine ID is never transmitted. On platforms where machine
ID is unavailable (e.g. CI containers without `/etc/machine-id`), hostname is
used as a fallback.

The identity is cached locally at
`~/.config/glab-cli/gaig/identities/<project_id>_<agent_type>.json`
with a 24-hour TTL.

### Registration

`POST /api/v4/projects/:id/ai_agent/identities` with `agent_type` and
`machine_fingerprint`. Server does `find_or_create`. Returns HTTP 403 if
the identity has been revoked.

---

## Rails Model and Service Layer

### Namespace

All Stage 1 classes live under `Ai::ExternalAgents::` and `Ai::Governance::`.

The model class for sessions is `Ai::Governance::Session`.

### Service Classes

| Class | Responsibility |
|---|---|
| `Ai::ExternalAgents::Identities::RegisterService` | Finds or creates an `ai_agent_identities` record. Rejects revoked identities. |
| `Ai::ExternalAgents::Sessions::CreateService` | Creates a new `ai_governance_sessions` row with `source: :external` and `external_xid` set to the client session ID. Enforces deduplication via `(namespace_id, source, external_xid)` unique index. |
| `Ai::ExternalAgents::Sessions::CompleteService` | Transitions session to `finished` or `failed`. Enforces `session.user_id == current_user.id`. Sets `session_finished_at`. |
| `Ai::ExternalAgents::AuditEvents::RecordService` | Writes audit events. Validates `occurred_at` bounds (90 days past, 1 hour future). Enforces 10KB `details` limit per event. |

---

## API

### Endpoints

**POST /api/v4/projects/:id/ai_agent/identities**

Registers an agent identity.

| Field | Required | Notes |
|---|---|---|
| `agent_type` | YES | allowlisted: `claude-code`, `opencode`, `codex`, `cursor` |
| `machine_fingerprint` | YES | SHA-256 hash, max 64 chars |

**POST /api/v4/projects/:id/ai_agent/sessions**

Creates a session. Returns existing record if `external_xid` already exists
for this namespace and source.

| Field | Required | Notes |
|---|---|---|
| `agent_type` | YES | allowlisted: `claude-code`, `opencode`, `codex`, `cursor` |
| `agent_identity_id` | YES | ID from identity registration |
| `sync_type` | YES | `hook`, `fallback`, or `manual` |
| `goal` | NO | max 16,384 characters |
| `started_at` | NO | ISO 8601, max 30 days in the past |
| `idempotency_key` | NO | maps to `external_xid`, max 255 chars |
| `workflow_definition` | NO | maps to `flow_type` |

**PATCH /api/v4/projects/:id/ai_agent/sessions/:session_id**

Completes or fails a session.

| Field | Required | Notes |
|---|---|---|
| `status` | YES | `completed` or `failed` |
| `jsonl_sha256` | NO | SHA-256 of transcript, idempotency guard |

**POST /api/v4/projects/:id/ai_agent/audit_events**

Writes audit events in bulk. Up to 500 events per request, 5000 total elements,
5MB max body.

| Field | Required | Notes |
|---|---|---|
| `session_id` | YES | must belong to this project and user |
| `events` | YES | array of event objects |
| `events[].event_name` | YES | one of the defined types |
| `events[].occurred_at` | NO | ISO 8601, max 90 days past, max 1 hour future |
| `events[].details` | NO | max 10KB per event |
| `events[].cloud_event_id` | NO | UUID for deduplication |

### Authorization

All endpoints require:

1. Developer role on the project
1. `licensed_feature_available?(:ai_catalog)` and `duo_external_agents_enabled` application setting
1. `api` PAT scope

Feature flag: `ai_agent_session_tracking` gates all endpoints.

When governance is not enabled for a project, the endpoints return 404. The
fallback periodic sync treats this as expected rather than as an error, and
`glab govern doctor` lists those projects separately.

A GitLab instance from before an agent type was added to the allowlist
returns 400 with an `agent_type` message. `glab` then stops uploading that
agent's sessions to that host, and `glab govern doctor` reports it. Sessions
that start after the instance is upgraded are uploaded.

### Database shard

`ai_governance_sessions` lives in the `gitlab_main_org` shard.

---

## Hook Configuration and Delivery

### How data moves from Claude Code to GitLab

```mermaid
sequenceDiagram
    participant CC as Claude Code
    participant Stop as Stop hook (per turn)
    participant End as SessionEnd hook
    participant glab as glab govern audit sync
    participant JSONL as transcript.jsonl
    participant API as GitLab API

    CC->>Stop: turn completes
    Stop->>glab: invoke --silent &
    glab->>glab: record session metadata (project, host, transcript)
    glab->>JSONL: read new entries since cursor
    glab->>API: POST /ai_agent/sessions (first turn only)
    glab->>API: POST /ai_agent/audit_events (new events, 500 per request)
    glab->>glab: update cursor (only on success)

    CC->>End: session terminates
    End->>glab: invoke --silent --complete &
    glab->>API: PATCH /ai_agent/sessions (status=completed)
```

The cursor at `~/.config/glab-cli/gaig/cursors/<session_id>` tracks the
last synced byte offset. It only advances on confirmed successful post,
preventing permanent data loss if an upload fails.

Before resolving the project, the hook writes
`~/.config/glab-cli/gaig/cursors/<session_id>.meta` with the agent type,
project path, host, and transcript locator. This lets the fallback periodic
sync retry the session later without the agent's environment or working
directory, even if the project lookup in the hook failed.

### Hook Configuration

The hooks installed by `glab govern setup`:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "glab govern audit sync --silent >/dev/null 2>&1 &"
          }
        ]
      }
    ],
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "glab govern audit sync --silent --complete >/dev/null 2>&1 &"
          }
        ]
      }
    ]
  }
}
```

Settings are written atomically via temp file and rename. All existing settings
keys are preserved via `map[string]json.RawMessage` round-trip. Within the
`hooks` key, fields glab does not model, such as a group's `matcher` or an
entry's `if` and `statusMessage`, are preserved too, because dropping them
would widen a hook's scope. Hook commands are written without HTML escaping,
so `>` and `&` stay readable in the file.

`glab govern setup --uninstall` removes the two governance hooks, the fallback
periodic sync job, and Codex and Cursor discovery, while preserving all other
settings and user hooks. If `settings.json` cannot be read, it warns before
confirming, removes the rest, and exits with an error asking the user to fix
the file and run it again.

### Known SessionEnd reliability gaps

`SessionEnd` does not fire on `/exit`, `/clear`, or SIGKILL. The fallback
periodic sync marks a session completed once it has been idle for 24 hours.

### Delivery Paths

| User group | Hook delivery | Developer action |
|---|---|---|
| Claude Code Enterprise | Managed settings file deployed via MDM | None after admin setup |
| Claude Code non-Enterprise | `~/.claude/settings.json` | One-time `glab govern setup` |
| OpenCode | Plugin installed in `.opencode/plugins/` | Install plugin and `glab` |
| Codex, Cursor | No hooks. The fallback periodic sync scans their transcripts. | One-time `glab govern setup --agents codex,cursor` |

### Windows

Hook installation is not supported on Windows. `glab govern setup` returns a
clear error on Windows. The hooks use POSIX shell syntax that is not valid
under `cmd.exe` or PowerShell. The fallback periodic sync uses launchd and
systemd, so it is not available on Windows either.

---

## Sync Architecture

### Sync paths

```mermaid
flowchart LR
    CC[Claude Code turn completes] -->|Stop hook fires| Stop[glab govern audit sync --silent\nincremental\nsync_type: hook]
    CC -->|session terminates\nSessionEnd fires| End[glab govern audit sync --silent --complete\ncompletion only\nsync_type: hook]
    Timer[launchd / systemd\nevery 30 minutes] -->|scheduled run| All[glab govern audit sync --all --silent\nrecorded and discovered sessions\nsync_type: fallback]
    Scan[Codex and Cursor transcripts] -->|discovery| All
    Dev[Developer runs manually] -->|explicit invocation| Manual[glab govern audit sync\nsync_type: manual]
    Stop --> API[GitLab API]
    End --> API
    All --> API
    Manual --> API
```

Each path sends its own `sync_type` when it creates a session. The hooks are
the only callers that pass `--silent` without `--all`. GitLab keeps the value
from the request that created the session. For agents with hooks, such as
Claude Code, the share of sessions created with `fallback` shows how many
sessions the hooks missed. Codex and Cursor sessions, which only discovery
finds, are always created with `fallback`.

### Fallback Periodic Sync

`glab govern setup` installs a scheduled job that runs
`glab govern audit sync --all --silent`:

| Platform | Job | Schedule |
|---|---|---|
| macOS | launchd agent `~/Library/LaunchAgents/com.gitlab.glab-govern-audit-sync.plist` | Every 30 minutes |
| Linux | systemd user timer `~/.config/systemd/user/glab-govern-audit-sync.timer` and `.service` | Every 30 minutes, and 5 minutes after boot |

The job runs with the user's stored glab credentials. launchd and systemd
start jobs without the user's shell environment, so setup writes the glab
configuration directory in use into the job as `GLAB_CONFIG_DIR`. The job runs
the `glab` on `PATH` if it is the same build as the one running setup,
otherwise the running binary. Symlinks are not resolved, so package-manager
shims survive upgrades. Pass `--no-fallback-sync` to install only the hooks.

The fallback periodic sync gives best-effort completeness, not guaranteed
delivery. It runs on the developer's machine, so it does not run while the
machine is off or asleep, and the developer can remove it. When it misses
runs, it catches up on the next one: the cursor is a byte offset into a
transcript already on disk, so nothing queues up locally while GitLab is
unreachable. Catch-up is bounded by the 89-day event age limit (see
[Size and Age Limits](#size-and-age-limits)). Older activity is dropped,
and the events are uploaded in batches of 500.

Each `--all` run:

1. Syncs every session with a `.meta` file to the project and host it was
   recorded with. Each project and identity is looked up once per run.
1. Discovers sessions of the agents enabled with `--agents` by scanning their
   transcripts (see [Session Discovery](#session-discovery)).
1. Marks sessions completed once they have been idle for 24 hours, on behalf
   of a `SessionEnd` hook that never ran.
1. Skips Claude Code sessions while the glab Stop hook is missing from
   `~/.claude/settings.json`, so removing the hooks pauses them.
1. Forgets local state for sessions the agent can no longer resume, and for
   sessions it cannot find after 30 days.
1. Writes the outcome to `~/.config/glab-cli/gaig/fallback-sync-status.json`:
   sessions synced and completed, events posted, paused agents, projects
   without governance enabled, agent types a host does not accept, skipped
   sessions, and up to 20 errors.

`glab govern doctor` checks that the job is installed and loaded, that the
`glab` binary it runs still exists and is the same build as the `glab` running
`doctor`, and shows the result of its last run. The job runs the binary setup
chose, so upgrading `glab` updates it only when that binary is the package
manager's stable path. Running `glab govern setup` again updates the job.

### Session Discovery

Codex and Cursor have no hook glab can install. When enabled with
`glab govern setup --agents codex,cursor`, the fallback periodic sync finds
their sessions by scanning their transcripts:

| Agent | Transcripts |
|---|---|
| Codex | `~/.codex/sessions`, or `$CODEX_HOME/sessions` if the scheduled job's environment sets `CODEX_HOME` |
| Cursor | `~/.cursor/projects/<workspace>/agent-transcripts/<id>/<id>.jsonl` |

Discovery includes sessions from before the agent was enabled, subject to the
89-day age limit. The project is resolved from the Git remote of the
directory the session ran in, and a session is uploaded only if that remote
is on a GitLab host the user is logged in to with glab.

A Cursor transcript names its workspace but not its full path. A Cursor
session is skipped, rather than uploaded to a possibly wrong project, if the
files its tool calls read or write are outside the workspace glab finds, or if
several directories match the workspace name and those files do not show
which.

The enabled agents are stored in `~/.config/glab-cli/gaig/discovered-agents.json`.
Running setup again with a different `--agents` list replaces it, `--agents ""`
turns discovery off, and `--uninstall` resets it. Every setup prompt names the
agents that will be synced.

### Local State

| File | Location | Purpose |
|---|---|---|
| Cursor | `~/.config/glab-cli/gaig/cursors/<session_id>` | Byte offset of last synced transcript position |
| Session metadata | `~/.config/glab-cli/gaig/cursors/<session_id>.meta` | Agent type, project path, host, transcript locator, and completion time, for `--all` |
| Identity cache | `~/.config/glab-cli/gaig/identities/<project_id>_<agent_type>.json` | Cached identity ID, 24h TTL |
| Fallback sync status | `~/.config/glab-cli/gaig/fallback-sync-status.json` | Outcome of the last `--all` run, shown by `glab govern doctor` |
| Discovered agents | `~/.config/glab-cli/gaig/discovered-agents.json` | Agents enabled with `glab govern setup --agents` |

All paths respect `GLAB_CONFIG_DIR` and `XDG_CONFIG_HOME`.

### Deduplication

| Layer | Mechanism | Guards against |
|---|---|---|
| Session creation | `(namespace_id, source, external_xid)` unique index | Duplicate session on retry |
| Session completion | `jsonl_sha256` match check on PATCH | Re-upload of unchanged transcript |
| Audit events | `(cloud_event_id)` unique index | Duplicate events on retry |

---

## glab CLI

### Command Surface

```shell
glab govern setup                         install Stop and SessionEnd hooks and the fallback periodic sync
glab govern setup --no-fallback-sync      install only the hooks
glab govern setup --agents codex,cursor   also discover and sync Codex and Cursor sessions
glab govern setup --uninstall             remove the hooks, the fallback periodic sync, and discovery
glab govern doctor                        diagnose auth, glab in PATH, hooks, connectivity, and the fallback sync
glab govern audit sync                    sync the current session to GitLab
glab govern audit sync -R group/project   sync against a specific project
glab govern audit sync --silent           sync with no output (for hook use)
glab govern audit sync --complete         mark session as completed (for SessionEnd hook)
glab govern audit sync --all              sync all recorded and discovered sessions (fallback periodic sync)
```

`setup` asks for confirmation, naming what will be uploaded, unless `--yes`
is passed. The project is resolved from the Git remote of the current
directory, or overridden with `-R/--repo`.

### Agent Detection

| Variable | Agent |
|---|---|
| `CLAUDE_CODE_SESSION_ID` | Claude Code -- maps to `external_xid` |
| `OPENCODE_SESSION_ID` | OpenCode -- maps to `external_xid` |

`CLAUDE_PROJECT_DIR` provides the working directory at hook execution time.
Claude Code transcripts are read from `~/.claude/projects/<project hash>/<session_id>.jsonl`.
OpenCode sessions are read with `opencode export`. The path of the `opencode`
binary is recorded in the session metadata, because the scheduled job runs
with a minimal `PATH`.

Codex and Cursor set no environment variable for a hook to detect. Their
sessions are found only by [Session Discovery](#session-discovery), and the
session ID from the transcript maps to `external_xid`.

### Zero Latency Requirement

`glab govern audit sync --silent` produces no stdout or stderr output. Both
hooks use `>/dev/null 2>&1 &` to detach from Claude Code's process group.

---

## Identified Inconsistencies and Known Limitations

### 1. Best-effort completeness

A turn that fails to upload, for example at a power loss or a network
failure, is still in the transcript on disk, and the next hook or fallback
run uploads it. Activity can still be missed, for example when the transcript
is deleted before it syncs, when it is older than 89 days when `glab` next
runs, on Windows, which has no fallback periodic sync, or on a machine where
`glab` is not set up. The fallback periodic sync also skips or forgets some
sessions on purpose (see [Fallback Periodic Sync](#fallback-periodic-sync)
and [Session Discovery](#session-discovery)), and projects without governance
enabled or hosts that do not accept an agent type receive nothing (see
[Authorization](#authorization)). Nothing alerts the developer or an admin
when a machine stops syncing: `glab govern doctor` reports it only when the
developer runs it.

### 2. Sessions are project-scoped but Claude Code is not

A developer running Claude Code across multiple repositories in one session
will only produce a GAIG record if `glab` can resolve a GitLab project from
the working directory's git remote. Sessions outside a git repository with no
GitLab remote produce no audit record. Known Stage 1 limitation.

### 3. SessionEnd reliability gaps

`SessionEnd` does not fire on `/exit`, `/clear`, or SIGKILL. The fallback
periodic sync marks these sessions completed after 24 hours of inactivity, so
`session_finished_at` can be up to a day late. On Windows, which has no
fallback periodic sync, these sessions stay `running`.

### 4. Identity cache TTL

A revoked identity may remain usable locally for up to 24 hours. Proactive
invalidation on 401/403 API responses is a planned improvement.

### 5. namespace_id resolution

`ai_governance_sessions` is sharded on `namespace_id`. The CLI resolves
`project_id` from the git remote but must also resolve `namespace_id` for
session creation. This is handled server-side: the `CreateService` derives
`namespace_id` from `project_id` via `project.project_namespace_id`.

### 6. Discovered sessions have less detail

Codex and Cursor sessions are found by scanning transcripts, not by hooks, so
they reach GitLab up to 30 minutes late. Cursor records no results, token
usage, or timestamps, and Codex does not record whether a tool call
succeeded (see [Audit Event Types](#audit-event-types)). Cursor sessions whose
repository cannot be identified with certainty are skipped.

## Alternative Solutions

### Do nothing

Pros: no new tables, endpoints, or client software.

Cons: GitLab keeps having no record of what external agents do in its
projects, so customers cannot meet governance and compliance requirements for
agent activity.

### Extend `duo_workflow_session_artifacts`

Pros: reuses an existing table and the Duo Workflows pipeline.

Cons: every row requires a `duo_workflows_workflows` record, so external
sessions would need dummy workflows. A new `ai_governance_sessions` table
holds both kinds of session with a check constraint on their source instead.

### Upload synchronously in the hook

Pros: simpler, with no background process or local cursor.

Cons: the agent waits for the upload after every turn, so network latency or
an unavailable GitLab instance slows the developer down. This breaks the
zero-latency goal.

### Upload whole transcripts and parse them on the server

Pros: one upload per sync, and the server can be changed without a client
release.

Cons: transcripts contain tool output and response text, which Stage 1 does
not collect. They can be large, and the server would have to parse every
agent's format. Converting to events on the client keeps uploads small and
limited to what governance needs.

### Use the agents' own telemetry exports

Some agents can export events through OpenTelemetry.

Pros: maintained by the agent vendor, with no transcript parsing.

Cons: not every agent offers it, and the formats differ. Each developer would
need to configure an endpoint and credentials per agent, and the export does
not identify the GitLab project the session ran in.

### Rely on hooks alone, without a fallback sync

Pros: no scheduled job to install and diagnose.

Cons: `SessionEnd` does not fire on `/exit`, `/clear`, or SIGKILL, so
sessions would stay `running`. Uploads that fail in a hook would wait for the
next turn, which may never come, and Codex and Cursor sessions would not be
captured at all.

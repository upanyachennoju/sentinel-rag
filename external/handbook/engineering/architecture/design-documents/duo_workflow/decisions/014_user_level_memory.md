---
title: "Duo Agent Platform ADR 014: User-Level Memory"
status: proposed
creation-date: "2026-11-02"
authors: [ "@junminghuang" ]
coach: [ ]
approvers: [ ]
owning-stage: "~devops::agent foundations"
participating-stages: []
toc_hide: true
description: "Architecture decision record for user-level memory in Duo Agent Platform — persistent, user-scoped preferences that personalize all DAP flows."
---

{{< engineering/design-document-header >}}

## Summary

DAP flows personalize through project-scoped `AGENTS.md` and workspace agents. There is no mechanism for **user-scoped** preferences that persist across projects, sessions, and flows — for example, preferred review style, team labels, coding conventions, or language preferences.

User-level memory fills this gap: a short free-form text block the user owns, automatically injected into every DAP session alongside `AGENTS.md`.

## Data Model

Two tables, one for each deployment model, following the established pattern used by `NamespaceFoundationalAgentStatus` / `OrganizationFoundationalAgentStatus`:

### `namespace_ai_user_memories` — GitLab.com

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | bigint FK NOT NULL | |
| `namespace_id` | bigint FK NOT NULL | Root namespace (top-level group) — sharding key and lookup key |
| `content` | text NOT NULL | Max 4,000 characters. Row is deleted when memory is cleared, so a missing row is the only representation of "no memory". |
| `created_at` / `updated_at` | timestamps | |

**Indexes:** `(namespace_id, user_id)` unique, `(user_id)`. Leading with `namespace_id` serves both uniqueness and efficient FK cascade lookups on group deletion. Separate `(user_id)` index serves user deletion lookups through `Users::DestroyService`. Follows the `namespace_bans` index pattern.

**Model:** `Ai::NamespaceUserMemory` in `ee/app/models/ai/namespace_user_memory.rb`.

`gitlab_schema: gitlab_main_org`. Sharding key: `namespace_id`. Estimated table size: small — bounded by users × top-level groups, at most one row per pair, content capped at 4,000 characters.

### `organization_ai_user_memories` — Self-managed, Dedicated, and future GitLab.com

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | bigint FK NOT NULL | |
| `organization_id` | bigint FK NOT NULL | Sharding key and lookup key |
| `content` | text NOT NULL | Max 4,000 characters. Row is deleted when memory is cleared. |
| `created_at` / `updated_at` | timestamps | |

**Indexes:** `(organization_id, user_id)` unique, `(user_id)`. Same pattern as the namespace table — leading with the sharding key for FK cascade efficiency.

**Model:** `Ai::OrganizationUserMemory` in `ee/app/models/ai/organization_user_memory.rb`.

`gitlab_schema: gitlab_main_org`. Sharding key: `organization_id`. Estimated table size: small — bounded by users × organizations, at most one row per pair, content capped at 4,000 characters.

### Why two tables?

- **Governing namespace is a GitLab.com concept.** Self-managed and Dedicated instances do not use governing namespace for billing or governance — they operate at the organization level (typically the default organization). A single table with `namespace_id` as the lookup key would not work on self-managed.
- **Clean sharding keys.** Each table has exactly one non-nullable sharding key appropriate for its deployment model. No nullable columns, no conditional logic in unique constraints, no `COALESCE` in queries.
- **Established pattern.** `NamespaceFoundationalAgentStatus` and `OrganizationFoundationalAgentStatus` use the same two-table approach for the same reason — namespace-scoped settings on GitLab.com, organization-scoped on self-managed. The routing is a simple `Gitlab::Saas.feature_available?(:gitlab_com_subscriptions)` check.
- **Migration path is a data move, not a schema change.** When GitLab.com fully migrates to organizations, data moves from `namespace_ai_user_memories` to `organization_ai_user_memories` — the same table self-managed already uses. No new schema needed on the target.

### Shared interface

Both models include a shared concern (`Ai::UserMemoryable` or similar) that provides the same interface for reading and writing memory content. The routing logic lives in a single method:

```ruby
def user_memory_container(scope = nil)
  unless ::Gitlab::Saas.feature_available?(:gitlab_com_subscriptions)
    return scope&.organization || Current.organization ||
           Organizations::Organization.default_organization
  end

  root = scope&.root_ancestor
  return nil if root.nil? || root.user_namespace?
  return nil unless authorized_root_namespace?(root)

  root
end
```

This intentionally diverges from `duo_foundational_agents_container` and `governing_namespace`, which fall back to `default_duo_namespace` when no group scope is available. Memory is context-sensitive data, not a billing anchor — loading Group A's business-specific preferences (team labels, conventions, manager references) into an unrelated personal project would provide wrong context to the agent and risk overwriting Group A's memory with unrelated preferences. On self-managed, the organization is inferred from the scope or request context, falling back to `default_organization` only as a last resort, to future-proof for multi-org self-managed.

## Scope & Visibility

### GitLab.com — namespace-scoped

User memory is scoped per-user, per-root-namespace (top-level group). Memory set while working under top-level group A is invisible when working under top-level group B. Inside a top-level group, memory loads in all DAP flows regardless of which sub-group or project triggered the flow.

This matches how every other Duo tenant boundary works on GitLab.com — billing, `duo_features_enabled`, `duo_availability`, governance, and tool access policies all resolve through `governing_namespace` / `root_ancestor`.

**Why namespace on GitLab.com?** Organizations are not yet the data boundary on GitLab.com. Today virtually all top-level groups sit in the single default organization. Scoping by `organization_id` alone would mean a user contributing to both Company A's top-level group and Company B's top-level group gets one shared memory — leaking context across tenant boundaries.

### Self-managed / Dedicated — organization-scoped

User memory is scoped per-user, per-organization. On most self-managed instances this means one memory per user (single default organization), which is the correct and simple behavior.

### Migration path to organization-level scoping on GitLab.com

When organizations are fully rolled out on GitLab.com and become the real data boundary, the `namespace_ai_user_memories` table can be retired and GitLab.com can use `organization_ai_user_memories` — the same table self-managed already uses. The two-table design positions us for this without any v1 schema debt.

The migration details are deferred until organizations are the real boundary. Open questions to resolve at that time:

- **Gradual rollover:** Groups leave the default organization gradually, so both tables must coexist during the transition. The routing logic (`user_memory_container`) can switch per-namespace as each top-level group transfers, rather than requiring an instance-wide cutover.
- **Consolidation:** A user with memories across multiple top-level groups within the same organization needs a single merged row in the organization table. A batched background migration cannot block on user confirmation, so a deterministic strategy is needed (for example, keep the most recently updated memory, or concatenate with truncation to the 4,000 character limit).
- **Conflict resolution:** Merged content may exceed the 4,000 character limit. The migration must define a truncation or selection policy.

| Scenario | v1 Behavior | Future (post org-migration) |
|---|---|---|
| **GitLab.com (current)** | Per-top-level-group memory. Company A and Company B are isolated. | Per-organization memory. Top-level groups in the same organization share memory. |
| **Self-managed / Dedicated** | Per-organization memory. One memory per user on single-org instances. | Same — already organization-scoped. |
| **Multi-org .com (future)** | Already isolated by top-level group. | Relax to organization-level when ready. |

### Namespace resolution (GitLab.com)

The root namespace is resolved directly from the session's scope (`scope.root_ancestor`), not through the `governing_namespace` fallback chain. This means memory only loads when the session has an explicit group context.

**When memory loads:**

- Working in a group project → `scope.root_ancestor` resolves to the top-level group → memory loads
- Duo Chat or Duo CLI with a group/project scope → memory loads
- Slack Duo integration → session runs in the workspace's Duo group or the user's default Duo namespace workspace project → scope is explicit → memory loads

**When memory does not load:**

- Personal-namespace projects → `root_ancestor` is a user namespace → no memory loads
- No scope at all (for example, Duo Chat from global nav without project context) → no memory loads

In both cases the session proceeds without user memory. This is a deliberate product decision: personal projects have no group affiliation, so loading a group's memory would apply wrong context (group-specific team labels, conventions, people) and risk overwriting group memory with unrelated preferences.

## Memory Operations Through GitLab MCP Server

Memory read/write is exposed as **MCP tools on the existing GitLab MCP server** (`POST /api/v4/mcp`), registered in `EE_GRAPHQL_TOOLS` through `Mcp::Tools::Manager`. This makes memory accessible to DAP agentic chat, Duo CLI, **and** any third-party agent (Cursor, Claude Code, etc.) that connects to the GitLab MCP server — single implementation, multiple consumers.

| MCP Tool | Action | Pre-approved? | Notes |
|---|---|---|---|
| `get_user_memory` | Read current memory for the session's scope | Yes | Read-only, no side effect |
| `save_user_memory` | Full overwrite of memory content | No | Triggers human-in-the-loop approval through DWS's existing mechanism |

The MCP tools use the `user_memory_container` routing method internally, so the caller does not need to know which table is in use.

### Why the GitLab MCP server, not a new one?

Rails has 3 MCP servers: GitLab (`/api/v4/mcp`, ~40+ platform tools), Orbit (`/api/v4/orbit/mcp`, Knowledge Graph queries), and AI Catalog servers (external, config-driven). Memory tools are GitLab platform operations — read/write user data in the Rails DB. That's what the GitLab MCP server does. Orbit is separate because it proxies to an entirely different backend (Knowledge Graph gRPC). A new server would mean a new endpoint, new auth scope, new `McpConfigService` entry — all unnecessary for two tools.

By registering in the manager, memory tools inherit: tool listing & versioning, MCP governance (`McpGovernance` deny/ask/allow), internal event tracking (`start_mcp_tool_call` / `finish_mcp_tool_call`), and the `X-Gitlab-Enabled-Mcp-Server-Tools` header gating.

**Pre-approval config** in `McpConfigService`: `get_user_memory` is added to `PreApprovedTools` (read-only). `save_user_memory` stays out — DWS's `HumanApprovalCheckExecutor` prompts for approval on non-pre-approved MCP tool calls. Users with auto-approval configured get auto-approved writes.

## Editing

Two paths, both resulting in a **full content overwrite** in v1:

**1. Settings UI** — text area under user Duo settings with a group selector listing the user's authorized root namespaces. The `AiUserMemoryUpdate` GraphQL mutation takes a required `namespaceId` argument, validated with `authorized_root_namespace?`. On GitLab.com, `namespaceId` maps directly to the namespace table. On self-managed, the routing layer resolves `namespace.organization` and maps to the organization table. Post org-migration on GitLab.com, the same `namespaceId` input resolves to the organization table — the API surface stays identical across deployments and migration states. Standard GraphQL rate limiting applies.

**2. Conversational (Duo Chat / Duo CLI / third-party agents)** — natural language (`"remember my team label is ~backend"`) or deterministic `/remember` command. The flow:

1. Current memory is already in context (loaded at session start as an additional context envelope through `BuildAdditionalContextService`).
1. LLM proposes an updated full-text version incorporating the user's request.
1. Calls `save_user_memory` MCP tool → human-in-the-loop approval applies (non-pre-approved tool call).

**Why full overwrite?** Simpler first iteration; avoids unbounded growth and deduplication. Append-only + background consolidation is a natural follow-up. Note that append-only changes growth from per-user to per-write; see [Alternatives Considered](#alternatives-considered) for size and storage considerations.

**Concurrent writes:** Last-writer-wins is intentional for v1. Two concurrent writers (for example, a session's `save_user_memory` MCP tool and the Settings UI) can overwrite each other. At 4,000 characters with low expected write frequency, conflicts are rare and low-impact. Optimistic locking (`lock_version`) is a follow-up if usage patterns show contention.

## Retrieval

User memory is loaded **at session start** and injected as an additional context envelope through `BuildAdditionalContextService`, the same pipeline that delivers `AGENTS.md`, standard context, and resource context to DWS.

**Rails side:** New context builder (peer of `StandardContextBuilder`, `FoundationalFlowContextBuilder`) that resolves the memory container through `user_memory_container`, reads the user's memory from the appropriate table, and wraps it in an `Envelope` with category `"user_memory"` and a version string.

The `"user_memory"` category should be added to `DWS_RESERVED_CATEGORIES`. This array controls which additional context categories are **owned by Rails** — `caller_context` strips any caller-supplied envelope whose category appears in this list, so the Rails-built version always wins. Without this, a crafted client request could inject or overwrite `user_memory` content, bypassing what the user actually saved.

**AI Gateway / DWS side:** A dedicated extractor function (like `process_agents_dot_md`) that pulls the `user_memory` envelope from `additional_context` by category name and surfaces it as a template variable. This is cleaner than the `_CONTEXT_REGISTRY` matching in `agent_user_environment.py`, which is designed for structured typed contexts — memory is just a text blob.

**Mid-session updates:** When memory is updated through the `save_user_memory` MCP tool during a conversation, the updated content appears in conversation history as the tool-call response. The LLM sees the new content for the remainder of the session. No reload needed.

## Governance

The admin toggle follows the deployment model, matching data scoping:

| Control | Actor | Mechanism |
|---|---|---|
| Instance/org-level toggle | Instance or organization admin | Boolean in `Ai::Setting` `feature_settings` JSONB (for example, `user_memory_enabled`), following the `duo_cli_enabled` pattern. Instance-wide kill switch on both GitLab.com and self-managed. |
| Namespace-level toggle (GitLab.com) | Top-level group owner | Plain boolean on `Ai::NamespaceSetting` (for example, `user_memory_enabled`). Since user memory only applies to top-level groups (not sub-groups), the `duo_features_enabled` cascading pattern with `lock_*` columns is unnecessary. A simple boolean is sufficient. Only effective when the instance-level toggle is on. |

On current GitLab.com, all top-level groups share the default organization, so an organization-level-only toggle would be an instance-wide switch with no per-customer control. The namespace-level toggle gives top-level group owners self-service governance that matches the namespace-scoped data boundary. On self-managed, the organization-level toggle is sufficient since the organization is the data boundary.

When admin disables: existing records are retained but not loaded into sessions. Edit paths return a clear "disabled by your administrator" error.

## Human-in-the-Loop

Memory writes in conversational flows go through the `save_user_memory` MCP tool, which is **not pre-approved**. DWS's existing `HumanApprovalCheckExecutor` → `interrupt` → user approve/reject flow applies unchanged. Users with auto-approval configured get auto-approved memory writes — consistent with every other non-pre-approved MCP tool.

**Auto-approval risk note:** Unlike other `save_*` tools whose output is treated as data, memory is injected at session start as agent context through `BuildAdditionalContextService` and influences every subsequent session in the scope. Users who enable auto-approval should be aware that a prompt injection (for example, malicious text in an issue or file) could write persistent instructions to their memory without an explicit approval step. Mitigations: audit events log every write (metadata only), and the Settings UI lets users review and clear memory at any time.

The UI settings path is a direct intentional save — no separate approval needed.

## Audit & Compliance

Memory writes should emit audit events following the `Ai::Governance::Session` patterns. The mutation and tool call paths should log **metadata only, not the memory content itself** — otherwise the content would outlive the deletions under Data Lifecycle. Fields to log:

- Who updated memory
- When
- Scoping context: governing namespace on GitLab.com (the actual tenant boundary — logging only organization would not distinguish which top-level group's memory changed when multiple top-level groups share the default organization), organization on self-managed

## Data Lifecycle

**Data retention:** `retained_data` — user-created content kept until explicit deletion by the user, or removal of the owning user/namespace/organization. Not `transient_data`, because memory has no natural expiry.

**User leaves a group:** When a user loses access to a root namespace (for example, removed from the top-level group), their memory row for that namespace is retained — neither user deletion nor namespace deletion is triggered. The row becomes unreachable (sessions in that group won't load it, and the Settings UI won't show it), but it is harmless: bounded at one small row per user per namespace, and cleaned up if the user or the namespace is later deleted. Active cleanup on membership change is a follow-up if storage patterns warrant it.

User memory is user-generated content:

- **User deletion:** Include in user data export (GDPR). `Users::DestroyService` deletes rows from both tables and declares `handles_removal_of` for each, per [dependent removal guidelines](https://docs.gitlab.com/development/database/foreign_keys/#dependent-removals). Cascading FK on `user_id` is a backstop only, not the primary removal mechanism.
- **Namespace deletion (GitLab.com):** Cascading FK on `namespace_id` (the sharding key) handles cleanup automatically when a top-level group is deleted.
- **Namespace restructuring (GitLab.com):** If a top-level group moves under a different root ancestor, the existing memory row keyed to the old `namespace_id` becomes unreachable — the retrieval query (`scope.root_ancestor`) resolves to the new root, not the old group. For v1, orphaned rows are deleted asynchronously through the `namespace_id` index during the group transfer path. No merge-with-confirmation attempt.
- **Organization transfer:** On the `organization_ai_user_memories` table, `organization_id` is the sharding key, so memory moves with the organization data during cell migration — no special handling needed. On the `namespace_ai_user_memories` table, when a top-level group transfers to another organization the namespace-scoped rows remain valid (the namespace still exists); organization-level concerns do not apply to this table.

## Alternatives Considered

| Alternative | Why not |
|---|---|
| Single table with nullable `namespace_id` | Nullable sharding key complicates unique constraints (partial indexes), queries need conditional logic, and the schema ambiguously expresses an "it depends" relationship. Two tables make the intent explicit. |
| Store in `user_preferences` | Not namespace-scoped; single row per user. |
| Store in `ai_settings` | Per-org (one row), not per-user. |
| Scope by `organization_id` only on a single table | On current GitLab.com, all top-level groups share the default organization — would leak memory across tenant boundaries. |
| Gate on non-default org only | Clean org scoping but feature unavailable to most GitLab.com users until they transfer top-level groups to their own organizations. |
| DWS-native tool or system instruction + command tool | Only works inside DWS flows. Third-party agents (Cursor, Claude Code, etc.) can't use it. MCP tool on the GitLab server gives single implementation for all consumers. |
| Separate MCP server for memory | Unnecessary overhead — new endpoint, auth scope, config entry for two tools. Memory is a GitLab platform operation; belongs on the existing GitLab MCP server alongside other data tools. |
| Append-only from day one | Complexity before signal. Full overwrite is correct for manual editing. Note: append-only changes growth from per-user-per-scope (bounded) to per-write (unbounded). If pursued, consider object storage for history rather than growing these tables. |
| Per-project memory | Different scope; `AGENTS.md` already covers project-level. |

## Consequences

- Users get persistent personalization across all DAP flows within their scoping boundary (top-level group on GitLab.com, organization on self-managed).
- Admins retain control through instance/org-level kill switch and namespace-level per-customer toggle (GitLab.com). No user-level toggle — when admins enable the feature, it is available to all users in scope.
- Minimal new infrastructure — reuses GitLab MCP server, additional context pipeline, tool-call approval, and governance patterns.
- MCP-based memory tools work for DAP agentic chat, Duo CLI, and third-party agents (Cursor, Claude Code, etc.) with one implementation.
- Two-table design follows established patterns (`NamespaceFoundationalAgentStatus` / `OrganizationFoundationalAgentStatus`) and positions each deployment model with clean sharding keys.
- Namespace scoping on GitLab.com respects current tenant boundaries. No cross-tenant data leak.
- Clear migration path: when GitLab.com moves to organizations, data migrates from the namespace table to the organization table — the same table self-managed already uses.

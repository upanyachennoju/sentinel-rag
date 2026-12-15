---
title: "Search Siphon framework"
description: "Use Siphon, GitLab's database change stream, as the change trigger for Advanced Search"
status: proposed
creation-date: "2026-11-25"
authors: [ "@sdungarwal" ]
coaches: [ "@ahegyi" ]
dris: [ "@sdungarwal" ]
owning-stage: "~devops::analytics"
participating-stages: [ "~devops::monitor", "~devops::security risk management" ]
toc_hide: true
---

{{< engineering/design-document-header >}}

## Summary

Advanced Search finds out about changes through Rails callbacks. Anything that skips callbacks, like bulk updates, data migrations and deletes that happen in SQL, never reaches search, so results keep showing old names, paths, labels and states until something else happens to reindex the record.

We want to use [Siphon](../siphon/), GitLab's stream of database changes, to tell search what changed. A small consumer in Siphon writes down which rows changed and nothing more. Rails reads that list, works out which documents those rows feed, and rebuilds them with the indexing code it already has. Siphon doesn't need to know anything about GitLab's models, and Rails keeps owning documents, mappings, permissions and queries.

We start with groups and move other scopes over one at a time. Callbacks stay, and they're still the only path on instances that don't run Siphon. Work is tracked in [gitlab-org&24994](https://gitlab.com/groups/gitlab-org/-/work_items/24994).

A proof of concept caught every callback-skipping write we tried, except some link-table deletes (see [Deletes](#deletes)).

## Motivation

### What search gets wrong today

Renaming a parent group is a good example. Callbacks reindex the parent, but the subgroups and projects below it have their paths rewritten in bulk, without callbacks, and their documents go stale. On a development instance Siphon saw all of those route changes.

It isn't a one-off. Deletes by loose foreign keys and foreign key cascades never reach search ([#558780](https://gitlab.com/gitlab-org/gitlab/-/issues/558780)), so deleting a label leaves the old label on work items in search. A push marks every open merge request on the branch as unchecked with one `update_all`, and the indexed `merge_status` goes stale. One or two batched background migrations a milestone rewrite an indexed table. Vulnerability ingestion reports its bulk changes to search by hand.

That last pattern is the real cost: every bulk write needs its own call to tell search, and when one is missing a user usually finds out first. When we went through the indexed fields, about a dozen were already stale.

### Why now

We looked at Siphon in 2025 and passed, because it wasn't in production yet ([#542430](https://gitlab.com/gitlab-org/gitlab/-/issues/542430)). We went with database triggers ([gitlab-org&18520](https://gitlab.com/groups/gitlab-org/-/epics/18520)) instead, and that work has been stalled since September 2025.

Siphon now runs on GitLab.com for the `main`, `ci` and `sec` databases. Over the week to 2026-11-25, half of the changes to `namespaces` and `routes` reached Siphon's consumers within 3 to 4 seconds, 99% within about 11 seconds, and the slowest took 5.3 minutes. That's fast enough for search. Both tables are small: a few hundred changes a minute, with peaks of a few thousand.

### Goals

- Notice every committed change to the tables search documents are built from, whatever code made it.
- Keep GitLab's application code out of Siphon. Siphon reports rows; GitLab decides what they mean.
- Keep one document builder, in Rails.
- Run alongside callbacks and roll out one scope at a time.
- Change nothing on instances without Siphon.

### Non-goals

- Code search. Blobs, commits and wikis come from repositories, not database rows.
- Moving queries, permission checks or document building out of Rails.
- Replacing the bookkeeping queue or the bulk indexer.

## Proposal

```mermaid
flowchart LR
  PG[(PostgreSQL main/ci/sec)] -- logical replication --> P[Siphon producer]
  P -- "one subject per table" --> N[(NATS JetStream)]
  N --> T[Siphon change_trigger consumer, Go]
  T -- "changed rows:\ntable + key columns" --> R[(Sink: NATS stream)]
  R --> D[Rails drain worker]
  D -- "table rules" --> Q[(Bookkeeping queue)]
  CB[Rails callbacks] --> Q
  Q --> B[Bulk indexer: builds documents from PostgreSQL]
  B --> ES[(Search indices)]
```

Siphon already publishes every committed change to NATS, one subject per table. A new `change_trigger` consumer reads the tables search cares about and, for each changed row, writes the table name and a few key columns to a NATS stream. A Rails worker drains the stream, uses a table rule to map each row to the records whose documents it feeds, and adds those records to the bookkeeping queue. From there the bulk indexer rebuilds them from PostgreSQL, exactly as it does for callbacks.

Because Rails always rebuilds from current state, the order in which rows arrive doesn't matter, and neither does a row arriving twice.

The split between teams follows the consumer. Analytics owns Siphon: reading changes out of PostgreSQL and the runtime consumers run in. Global search owns the change trigger consumer and everything after it: the Rails code that reads the sink, which tables and columns to watch, the table rules, document building, mappings, queries and permissions. The contract between the two is the format of a changed row and the list of watched tables and columns.

A few terms used below. A **package** is one Siphon message, a batch of changes from one table; a consumer handles it as a whole and Siphon retries it on error. The **bookkeeping queue** is today's Advanced Search queue in Redis, which callbacks fill with `Elastic::ProcessBookkeepingService.track!` and a cron drains every minute. A **table rule** says how a changed row finds its documents, for example `label_links.target_id` points at a work item. The **replica identity** is what PostgreSQL writes to the WAL about a deleted row; by default that's only the primary key.

## Design details

### The change trigger consumer

The consumer is a new consumer type in the Siphon repository. Its config lists tables and columns, and it knows nothing else about GitLab. Each changed row becomes one small message:

```json
{"stream":"routes","row":{"id":5,"source_id":24,"source_type":"Namespace"}}
```

Messages deliberately have no ID derived from the row alone. The payload is just the row's key columns, so a hash of it names the row, not the change, and JetStream's deduplication would drop a later change to a row whose earlier message had already been drained. Siphon does stamp each message with its LSN (`X-Siphon-LSN`), and a retried message keeps it, so an ID hashed from the LSN and the payload would only drop real retries. That needs the consumer to keep each row's LSN through its batching, and we'll add it if retries turn out to matter. Repeats are cheap anyway: the drain collapses them within each batch, and a retried package just costs an extra rebuild. The drain only acknowledges a batch after it has queued it, so nothing is lost if it fails halfway. The consumer skips Siphon's initial snapshots, since Rails already has its own backfill.

GitLab declares what to watch in `db/siphon/tables/*.yml`, the same place ClickHouse targets are declared, with a CI check for missing columns. For each table it lists the key columns to forward (the primary key and any foreign keys a rule follows, like `label_links.target_id`) and the columns that actually feed documents. An update that touches none of the watched columns can be dropped in Siphon; see [Updates that don't change a document](#updates-that-dont-change-a-document).

### From rows to documents

Most tables find their documents directly. `namespaces`, `issues` and tables keyed by them, like `namespace_settings`, use the primary key. Tables that point at a document, like `routes` or `label_links`, use the forwarded foreign key. A value copied into many documents, like a label's title, uses the index itself as the reverse lookup: a query on `label_ids`. Values that depend on ancestors are the awkward case, covered below.

The rules run in the Rails drain worker and replace what callbacks and `elastic_index_dependant_association` encode today. For groups that's `namespaces`, `namespace_details`, `namespace_settings`, `group_deletion_schedules` and `routes`. Group documents whose namespace no longer exists get deleted by ID.

### Deletes

A deleted row normally carries only its primary key. That's fine for a document's own table, but not for link tables: deleting a `label_links` row tells us its `id` and nothing about which work item lost the label.

You might expect the parent row to cover it, since removing a label in the UI touches the issue. It does once. `Issue` and `MergeRequest` throttle `touch` to once a minute, though, so a second removal inside that minute leaves the document stale, and raw SQL deletes don't touch the parent at all. `issue_assignees` happens to be fine, because its primary key includes `issue_id`.

The fix is a replica identity that includes the target columns, decided table by table when each scope moves over. Until then the delete callbacks keep covering deletes made through Rails, so none of this blocks groups.

| Table | Feeds | Deletes a second on GitLab.com | Plan |
|---|---|---|---|
| `label_links` | work item and merge request labels | 6.6 | Make both target columns `NOT NULL`, then turn the existing (`target_id`, `target_type`) index into a unique one on (`target_id`, `target_type`, `id`) |
| `merge_request_assignees` | merge request assignees | 0.5 | New unique index on (`merge_request_id`, `id`) |
| `members` | users | 1.45 | Keep the callback: `user_id` is null for invitations, so it can't be part of the replica identity |
| `sbom_occurrences_vulnerabilities` | vulnerabilities | 43 | Turn the existing `vulnerability_id` index into a unique one on (`vulnerability_id`, `id`) |
| `vulnerability_merge_request_links` | vulnerabilities | about 0 | New unique index on (`vulnerability_id`, `id`) |
| `fork_network_members`, `catalog_resources` | projects | about 0 | Their existing unique `project_id` index. Neither is replicated to ClickHouse today, so nothing needs `id` in their deletes |

We prefer `REPLICA IDENTITY USING INDEX` over `REPLICA IDENTITY FULL` because it only writes the index columns, not the whole old row. For the tables Siphon already replicates to ClickHouse, the index has to include `id`, because ClickHouse deduplicates them by `id`, so an existing unique index without it won't do. Where an index already leads with the target columns, adding `id` to the end makes it unique without adding an index, which matters because the database team caps tables at 15 indexes. Index columns have to be `NOT NULL`, which rules out foreign keys that are set to NULL on delete. `REPLICA IDENTITY FULL` stays as the fallback where an index is too expensive. Either change needs coordination with and approval from the database team. Siphon needs no change for either; it already sends whatever PostgreSQL gives it. Org Mover may need the sharding key in these replica identities anyway, and if it gets there first we add the target columns to its change.

<details><summary>What it costs on <code>label_links</code></summary>

`label_links` has 315M rows (24.4 GB), about 7 inserts and 7 deletes a second on average and up to 690 deletes a second at peak. `main` writes about 91 MB of WAL a second. We measured the extra WAL on a copy of the table.

| Option | Extra WAL | Other cost |
|---|---|---|
| `REPLICA IDENTITY FULL` | 51 bytes per delete: about 340 bytes a second on average, 35 KB a second at peak | One `ALTER TABLE`, but the database team found it [not feasible at our scale](https://gitlab.com/gitlab-org/gitlab/-/work_items/523306) when it was proposed for every table |
| Unique (`target_id`, `target_type`, `id`) replacing the existing index | About 19 bytes per delete | A 13 GB index built concurrently before the old one is dropped, and `NOT NULL` validated on both target columns |

The other tables have similarly narrow rows. The busiest, `sbom_occurrences_vulnerabilities`, would add roughly 3 KB a second to the `sec` database's 56 MB a second.

</details>

Deleting a document also needs its routing, which a deleted row doesn't have. For groups the drain deletes by ID across all shards with `delete_by_query`, batched per index, the same fallback project deletion uses today. Deleting a whole group or project still goes through the existing workers.

That won't do for scopes with child records. Deleting a big project cascades into one Siphon delete per note, issue and merge request under it, millions for a large project, and the deletion workers already remove those documents. A `delete_by_query` across every shard for each batch would repeat their work at the highest cost, and could fill the sink while other changes wait behind it. So before such a scope moves over, the drain will look each deleted ID up in the index first. That one `ids` query returns the document's routing and its project or group. If the project or group is gone or being deleted, the drain skips the row and leaves it to the deletion workers. Otherwise it sends ordinary bulk deletes with the routing, which touch one shard each. We'll estimate each scope's delete volume before it moves.

### Values that depend on ancestors

Moves and renames turn out to be easy. Moving a group rewrites `traversal_ids` on every namespace below it, and a rename rewrites every descendant's `routes` row, so Siphon sees one change per descendant and each document gets rebuilt on its own.

Archiving is harder. Only the group's own `namespace_settings` or `group_deletion_schedules` row changes, but `active` changes for the whole subtree. Siphon doesn't send old values, so the drain compares the `active` value Rails would build with the one in the index, and when they differ it runs today's active-state reindex for the subtree. There's a small hole while callbacks still run: a callback can reindex the group a few seconds before the drain looks, and then the drain sees nothing to do for the descendants. It needs a callback-skipping write and a normal save on the same group within seconds. The consistency check won't see it, even with more columns configured, because it compares each row's own columns and a subgroup inherits `active` from its ancestors. To close it, the drain will also compare the group's direct subgroups in the index: a callback that reindexed only the group leaves them stale, and that difference triggers the subtree reindex. Until Siphon publishes those two tables, archiving reaches search through callbacks only.

Projects work the same way when their scope moves over. Issues and merge requests don't change when their project moves, so the drain compares the project's indexed namespace with the database and runs today's transfer reindex when they differ. Visibility changes reaching work items and notes use the same comparison and the existing association indexer.

Longer term, the [state propagation design](../group_and_project_operations_and_state_management/decisions/003_state_propagation_model/) writes the effective state onto every descendant row, and once that's in place this fan-out goes away.

### Updates that don't change a document

Indexed source tables see about 2,600 row changes a second on GitLab.com, mostly updates:

| Table | Updates a second | Inserts and deletes a second |
|---|---|---|
| `vulnerability_reads`, `vulnerabilities`, `vulnerability_occurrences` | about 1,600 together | about 50 |
| `notes` | 368 | 103 |
| `merge_requests` | 241 | 9 |
| `sbom_occurrences` | 47 | 88 |
| `projects` | 47 | 1 |
| `users` | 20 | under 1 |
| `issues` | 16 | 2 |
| `label_links`, `namespaces`, `routes`, `labels`, `members` | under 3 each | under 15 each |

For most of these, the trigger isn't new load. Issues, merge requests, notes, projects, groups, milestones and snippets already reindex on every committed update through callbacks, so once a scope's callbacks stop queueing, the trigger only adds the writes that skipped them. Users and vulnerability reads are different: they reindex only when an indexed attribute changes, and without a filter every sign-in would reindex a user. Bulk writes and background migrations also tend to touch columns search ignores, like `head_pipeline_id` or cached HTML.

So the consumer can filter. It keeps an in-memory map of row to a hash of its watched columns and drops updates where the hash didn't change. A miss forwards the row, so the filter can only save work, never hide a change. That depends on three details. A row's new hash is stored only after the sink accepts the write, so a package that fails and is retried isn't dropped as unchanged. A DELETE evicts the row. And one instance owns each table: Siphon runs one active consumer per pipeline, holding a lock, and handles a table's packages in order. The filter forgets everything whenever an instance takes the lock, because another instance may have forwarded changes in the meantime, and a row that changed back to a remembered value would otherwise look unchanged. It costs around 300 MB per million remembered rows. Elasticsearch's `detect_noop` doesn't help here, because by the time it runs Rails has already built the document, and building documents is what's expensive.

We're not sure the filter is worth it. Siphon's maintainers pointed out that consumers restart often and most rows change rarely, so the cache may seldom hold the row an update is for. A `count_only` mode forwards everything and reports what it would have dropped, so we'll measure the hit rate on GitLab.com first. If it's low, we drop the filter and deal with the noisy tables per scope.

Capacity is what makes this matter. The bulk indexer's incremental queue, the one `track!` fills, handles about 950 records a second on average and up to about 1,600 in a busy five minutes. A full job of 1,000 records takes about 11 seconds at the median, almost all of it building documents in Ruby rather than in Elasticsearch or PostgreSQL. With 16 shards that's roughly 1,400 records a second. It's a soft ceiling, since it comes from the median job time, and busy minutes with faster jobs already go past it. The initial queue, used for backfills, has its own 16 shards and isn't counted here. Groups and labels barely register, but moving every table without care could push past that ceiling, which is why the vulnerability tables and `users` go last and why the indexer's concurrency may need to grow.

### Order, retries and replica lag

Order doesn't matter, because every rebuild reads current state. A late or repeated change can't write old data.

Replica lag is already handled. With replica reads on, the bulk indexer enqueues each batch on the primary, so Sidekiq records the primary's WAL position and only reads from a replica that has caught up to it. A row only reaches the queue after Siphon saw its commit, so that position always covers it. The bulk indexer doesn't need Siphon's LSN for this. The drain worker itself reads from the primary, since it makes a few decisions (was this row deleted, did `active` change) that a lagging replica could get wrong. For groups those reads are negligible. Nobody has estimated them yet for the busy scopes, so we'll measure before the first one moves. If they're too much for the primary, the consumer can copy each package's `X-Siphon-LSN` onto the messages it publishes, and the drain can read from a replica that has replayed that far, the way Sidekiq does. It runs every minute for up to about 45 seconds; a failed batch just waits for the next run.

### Bulk writes and floods

Big migrations and cascading deletes turn into big bursts of rows. The filter drops most migration updates, and a migration that does change an indexed column needs that table reindexed anyway. Cascading deletes arrive one row at a time and get batched by the drain, and the existing project and group deletion workers still run.

The sink has a size limit, and that limit is the backpressure. The changes go to our own JetStream stream, `search_siphon_changes`, with subjects like `search.siphon.changes.<cell>.<stream>`. Rails creates it, the way audit event streaming creates its stream, so the limits are ours even on a cluster another team runs. It uses work-queue retention, so a message is deleted once the drain acknowledges it and the limits only count what hasn't been drained yet. With `discard: new`, a full stream refuses new messages instead of dropping old ones. The audit event stream uses limits retention, where acknowledged messages stay until they age out, so we can't copy its configuration: with `discard: new` that stream would fill with drained changes and refuse publishes while the drain is caught up. When the stream is full the consumer returns an error and writes nothing, Siphon's own stream holds the backlog, and search falls behind rather than losing changes. That error restarts the whole consumer session every 3 seconds for as long as the stream stays full: it drops the lock, reconnects to NATS and rebuilds every stream consumer. A long drain outage would keep that going, so backing off on just the full stream ([siphon#390](https://gitlab.com/gitlab-org/analytics-section/siphon/-/work_items/390)) has to land before groups are enabled on GitLab.com.

Siphon keeps 10 days of changes on GitLab.com. After an outage longer than that, the simplest repair is the consistency check: it finds missing and changed rows range by range, and its corrections re-publish those ranges. The consumer forwards corrections like any other change ([siphon!721](https://gitlab.com/gitlab-org/analytics-section/siphon/-/merge_requests/721)). A correction lists only rows that still exist, so it can't remove the documents of rows deleted during the outage, and the check won't see a change that left `updated_at` alone. Reindexing the scope covers both. Our own stream has no `max_age`, only the size limit, so a change waits for the drain however long it's down instead of expiring unread. A new consumer starts from the beginning of Siphon's stream and replays up to 10 days, which is fine since the drain collapses repeats.

If the consumer runs while every scope's flag is off, nothing drains the sink, it fills up, and the backlog sits in Siphon's stream. Turning a flag on replays it. That's harmless but slow, so we'll deploy the consumer close to enabling the first scope, or purge the sink first. Once any scope is on, purging is off the table, because scopes share tables.

### Permissions

Nothing moves. Search still checks visibility, confidentiality and feature access in the Elasticsearch query, and Rails still checks every result afterwards. Documents come from the same Rails code, so there's no new permission logic. If anything, permission fields get fresher, since visibility and membership changes that skip callbacks now reach search too.

### Running alongside callbacks

Siphon is an optional component for self-managed and Dedicated through the Orbit integration, so plenty of instances won't run it. Callbacks stay in the code for a long time, and the trigger is turned on per scope where Siphon runs.

Running both paths has a catch: every normal save gets indexed twice. The callback queues the record, the cron indexes it within a minute, and then the trigger queues the same row a few seconds to a minute later, after the first entry is already gone. The filter doesn't help, because a normal save changes `updated_at`. For notes, merge requests and issues, around 600 updates a second, that would push the bulk indexer from about 950 records a second to about 1,600, over its ceiling.

For groups we accept it. The volume is tiny and keeping callbacks makes the first rollout safer. For every later scope, callbacks stop calling `track!` once the trigger is the only path, and two switches decide where that is. An instance setting lists the scopes Siphon delivers changes for on this instance. It's a list because each instance's Siphon publishes its own set of tables, and so that one scope can be rolled back without touching the others. It has to be a setting rather than a feature flag: flags get rolled out and deleted, and then instances without Siphon would quietly stop indexing that scope. An administrator adds a scope only where Siphon delivers its tables, like GitLab.com and the Dedicated tenants that run it. The scope's feature flag, with the root namespace as its actor, says where the drain covers the scope. A callback skips `track!` only when its scope is in the setting and the flag is on for its root namespace. So a gradual rollout turns callbacks off for exactly the namespaces the drain covers, nothing is indexed twice along the way, and the setting does nothing while the flag is off.

If the trigger looks stalled, callbacks take over again. Every save makes that check, so it reads a cached value. We'll pick the health signal with the first scope that turns callbacks off; the drain's last successful run and a heartbeat from the consumer are the candidates. Monitoring on consumer lag and drain backlog has to be in place before then, because from that point a stalled trigger means stale search. Global Search owns those alerts, since it owns the consumer and the drain. Who gets paged, and on which alert, is still to be agreed with Analytics and SRE, and has to be settled before any scope turns callbacks off.

The drain applies a scope's rules only where that scope's flag is on for the record's root namespace. Tables are shared (`namespaces` and `routes` feed groups and projects, `label_links` feeds work items and merge requests), so the drain keeps reading everything for the scopes that are on and simply skips the ones that aren't.

Turning the flag on for more namespaces switches both sides at once, and each process caches flags for up to a minute. If a callback saw the change before the drain did, the callback would skip `track!`, the drain would skip the row and acknowledge it, and nothing would index the write. So the drain fetches each batch first and only then reads the flag, from the shared Redis cache, which is written whenever the flag changes, instead of from the per-process cache. Every row in the batch was saved before the drain fetched it, so the drain's view is never older than the callback's. The side that can lag is the callback, and a lagging callback still calls `track!`, which only indexes the record twice. Turning the flag off would lose changes the same way in reverse, which is why rollback goes through the setting first.

Rolling back a scope that has turned its callbacks off takes some care, because for that scope the stream is the only record of recent writes. We take the scope out of the setting first, so its callbacks pick up new saves in every namespace. Until the flag is off, saves in the namespaces the drain covers are indexed twice, which costs load but loses nothing. Then we wait until everything written before that moment has made it through Siphon and been drained, and only then turn the flag off. Two things make "before that moment" fuzzy: settings are cached in each process for up to a minute, and Siphon can lag by minutes. So the runbook first waits for the setting to reach every Rails and Sidekiq process (the cache lifetime, `application_settings_cache_seconds`) and notes the database's WAL position only then. After that it waits until Siphon's replication slot has confirmed that position and the `change_trigger` consumer has nothing pending on Siphon's streams for the scope's tables, so every earlier write is in `search_siphon_changes`. It then notes that stream's last sequence and waits for the drain's acknowledgment floor (the stream sequence below which everything is acknowledged) to pass it. Reindexing the scope is always a safe fallback. We never purge the stream for one scope; that's only for rolling back the trigger entirely. For groups none of this applies, since their callbacks never stop.

Callbacks for a table can be deleted once every instance running Advanced Search also runs Siphon.

### Testing

Siphon gets unit tests for the consumer and tests against an embedded NATS server. Rails gets specs for each table rule, the fan-out and deletes.

The interesting cases are the writes that skip callbacks. In the proof of concept we compared the index with the database before and after one drain. Archiving a group with `update_all`, scheduling or canceling deletion with `insert_all` and `delete_all`, and moving a subgroup all left groups stale with callbacks alone and fresh with the trigger. For work item labels, attaching labels directly and deleting a label (where the foreign key cascade removes its links) were both caught. Removing a label through the UI was caught through the touched issue, but a second removal within a minute wasn't, and neither was a raw `LabelLink.delete_all`. Those last two are exactly the link-table deletes that need the replica identity change; with `REPLICA IDENTITY FULL` on `label_links` they came out fresh.

We also want an ongoing consistency check per scope. Siphon has a [consistency check framework](https://gitlab.com/gitlab-org/analytics-section/siphon/-/blob/main/docs/consistency_check_and_correction.md) that walks primary key ranges and compares row counts and digests with the other side. A [feasibility study](https://gitlab.com/gitlab-org/gitlab/-/work_items/642615#note_4376844661) says it works for Elasticsearch with three additions to Siphon: an Elasticsearch target, millisecond timestamp comparison and a row filter on the source.

### Running it on GitLab.com

Siphon runs in `orbit-prd`. Rails, Sidekiq and the bookkeeping queue's Redis run in `gprd`, and there's no network path between them yet. The options:

| Transport | Path needed |
|---|---|
| Consumer publishes to a NATS cluster the monolith can reach, Rails pulls from it | `orbit-prd` to that NATS. GitLab already has a JetStream client with mutual TLS and durable consumers. Siphon's maintainers suggested this. |
| Consumer writes to GitLab's Redis | `orbit-prd` to `gprd` Redis |
| Rails reads from Siphon's NATS | `gprd` to `orbit-prd` NATS |
| Rails polls Siphon's ClickHouse tables | Nothing new, but it ties search to ClickHouse's lag and the filter couldn't run. Not evaluated. |

NATS is the one we want. The audit event streaming NATS already reaches the monolith, but another team runs it, and which cluster monolith workloads should use is being decided for everyone in [analytics-section#30](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/30). We'll go with that decision. Neither the consumer nor the Rails reader cares which cluster it is, so building them doesn't wait on it. Turning anything on for GitLab.com does: it needs the cluster picked and a network path to it from `orbit-prd`. NATS is also the consumer's only sink: every Siphon deployment already runs NATS, so an earlier Redis sink was dropped.

### Performance

While a scope's callbacks run, its normal saves are as fast as today: a callback queues the record at commit and the bookkeeping cron indexes it within a minute. Writes that skipped callbacks take longer, up to about two minutes: Siphon's delay (about 11 seconds at p99), then the drain and the bookkeeping cron, each up to a minute. Once a scope's callbacks are off, every save takes that slower path, and for notes, issues and merge requests "I just created it and search can't find it" is what users notice. So before that, the drain will run continuously instead of once a minute and start the bulk indexer for the shards it just filled. That brings a change to Siphon's delay plus a few seconds.

The numbers in this document come from a proof of concept, a production clone and GitLab.com metrics. They're estimates. The only real test is production traffic, so each scope rolls out gradually on GitLab.com while we watch Siphon's lag, the drain's backlog and the bulk indexer's load.

### Cells

Nothing crosses cells. Siphon expects a NATS cluster per cell, and the consumer, Redis and Elasticsearch are per cell too. Subjects still include the cell, because group IDs aren't unique across cells.

## Rollout

Groups go first: the consumer, the drain worker and the group rules behind a feature flag, with monitoring and a consistency check. Group callbacks keep running. This needs the NATS path to be settled, the consumer backing off a full sink per stream ([siphon#390](https://gitlab.com/gitlab-org/analytics-section/siphon/-/work_items/390)), and Siphon publishing the group tables: `namespaces`, `routes` and `namespace_details`, which it replicates today, plus `namespace_settings` and `group_deletion_schedules`, which it doesn't yet ([gitlab!277550](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/277550)). Until those two are published, archiving and deletion scheduling reach search through callbacks only.

Then the other scopes, one at a time and gradually on GitLab.com, each with its table rules, its entry in the instance setting so its callbacks can stop, and the replica identity for its link tables.

Last, removing the old indexing code for tables the trigger covers on every instance that runs Advanced Search. That depends on Siphon being everywhere, so it's a long way off.

## Alternative solutions

| Alternative | Why not |
|---|---|
| A consumer in Rails (the first version of this design) | Siphon's maintainers want consumers in Siphon, in Go, next to the replication they read. |
| Siphon builds the documents (the previous version of this design) | Its proof of concept reached parity with Rails for groups, but every computed field, join and permission field has to be rewritten in Go and kept identical to Rails. It needs a lookup index, versioned writes and an AppSec review, and Rails still keeps a full document builder for instances without Siphon. |
| Raw tables in Elasticsearch, plus an enricher | Rewrites all document logic outside Rails, stores busy tables twice, and the enricher races with itself because searches only see writes after a refresh. |
| Database triggers writing to log tables ([gitlab-org&18520](https://gitlab.com/groups/gitlab-org/-/epics/18520)) | Works everywhere, but adds a write per tracked row on the primary and needs a trigger and log table per scope. Stalled since September 2025. |
| More `track!` calls | What we do today. Every new bulk write needs one, and users find the missing ones. |
| Polling `updated_at` | Rejected in [#520326](https://gitlab.com/gitlab-org/gitlab/-/issues/520326): slower updates, extra indexes, primary reads, and it misses deletes. |
| Elasticsearch enrich pipelines | Enrich data is a snapshot that has to be rebuilt by hand, and it doesn't update documents already indexed. |

## Risks and open questions

| Risk or question | Where we are |
|---|---|
| The bulk indexer can't keep up | Most busy tables already reindex on every save, so the real risk is double indexing and noisy tables. Callbacks turn off per scope, noisy tables go last, and we measure on production as we go. |
| Whether the watched-column filter pays for itself | Unknown until a `count_only` run on GitLab.com. |
| Link-table deletes | Delete callbacks stay until each scope moves; then a replica identity per table, reusing existing indexes where we can. |
| Which NATS cluster | Decided in [analytics-section#30](https://gitlab.com/groups/gitlab-org/analytics-section/-/work_items/30). Building the consumer and the Rails reader doesn't wait on it. Enabling anything on GitLab.com waits for the cluster and a network path from `orbit-prd`. |
| A stalled trigger once callbacks are off | Callbacks resume when the trigger looks stalled; the health signal is still to be chosen. |
| Who gets paged when the trigger stalls | Global Search owns the alerts. Paging is to be agreed with Analytics and SRE before any scope turns callbacks off. |
| `members` deletes made with raw SQL, such as cascades | The table keeps its callback, which misses them, because `user_id` is null for invitations and can't be part of a replica identity. Still open. |
| Cascading deletes for scopes with child records | The drain skips rows whose project or group is being deleted and uses routed bulk deletes for the rest. Volume to be estimated per scope. |
| An outage longer than Siphon's 10 days | Run the consistency check for the affected scopes; the consumer forwards its corrections. Reindex for rows deleted meanwhile, or if in doubt. |

---
title: "AI Context Layer"
description: "What the GitLab AI Context Layer is, how it works, and how teams use and contribute to it"
---

## Purpose

The AI Context Layer lets team members ask business questions in plain language, from AI tools such as Claude and OpenCode, and get answers built on governed GitLab data.

A general purpose model does not know GitLab's fiscal calendar, which table holds the governed definition of a metric, or which filters a query must apply. Without that context it guesses, and a confident wrong answer is worse than no answer. The AI Context Layer gives models governed, GitLab specific context so they find the right data and query it the right way.

The Context Layer follows the principle in [AI Vision and Strategy](/handbook/enterprise-data/ai/ai-vision-and-strategy/): AI is an enabler, and data quality and the data foundation come first. Every domain is built on certified data, documented in dbt, and tested before release.

## How it works

### Components

The Context Layer has two components that load together with the agent.

1. **The `snowflake-query-guidance` skill.** A set of Markdown files that explain what GitLab data means and where it lives. The skill gives the model the what and the why.
   1. `SKILL.md` is loaded every time the skill runs. It holds the routing table, the rules that bind every query, and GitLab wide conventions such as the fiscal calendar.
   1. `references/domains/<domain>.md` holds one business area. The model loads only the domain the question needs. See [Available domains](#available-domains).
   1. `references/relationships.md` holds canonical keys and join paths. The model loads it only for cross table questions.
   1. `references/CONTRIBUTING.md` is the authoring contract for contributors. The model does not use it at query time.
1. **The Snowflake connection and the agent context.** Claude uses the Claude Snowflake connector; OpenCode uses the Snowflake CLI. Both run queries as you, with your own Snowflake role. Each domain lists its verified queries: the governed tables the agent should query. Each table's context documents its grain, must apply filters and worked example queries. Domain owners write it in dbt as a `meta.context` block on the table's `schema.yml` entry, and dbt publishes it to the `PROD.AGENTS` views every time the table builds. The context gives the model tested examples of how to get the right answer.

> **Note:** The Context Layer is moving from `vq_*` views to agent-ready tables. Some domains still use `vq_*` views. See [Transition from `vq_*` views](#transition-from-vq_-views).

The skill source of truth is the [analytics repository](https://gitlab.com/gitlab-data/analytics/-/tree/master/marketplace-sync/snowflake-query-guidance). It syncs automatically to the [`gitlab-com/marketplace`](https://gitlab.com/gitlab-com/marketplace) repository, so make every change in the analytics repository and never edit the marketplace copy.

```mermaid
flowchart LR
    U["Claude Desktop or OpenCode"] --> S["snowflake-query-guidance skill<br/>SKILL.md, domain files, relationships.md"]
    S --> M["Claude Snowflake connector<br/>or Snowflake CLI"]
    M -->|"1. read the context"| A["PROD.AGENTS views<br/>table_catalog, table_detail, column_detail"]
    M -->|"2. query the data"| T["Agent-ready tables<br/>in their own schemas"]
    D["meta.context in the table's<br/>dbt schema.yml"] -->|"post-hook publishes it on every build"| A
```

### Runtime flow

1. A team member asks a question.
1. The agent loads the skill and applies the GitLab wide conventions.
1. The agent routes the question to exactly one domain using the routing table and the domain's `**Scope:**` line. If no domain fits, the agent stops, says the question is outside the documented domains, and names the domains that are covered. It does not browse the warehouse.
1. The agent reads the one line summary of every verified query the domain lists, from `PROD.AGENTS.TABLE_CATALOG`.
1. The agent reads the full context of the one table it picks, from `PROD.AGENTS.TABLE_DETAIL`. If a listed table has no context, the agent says so rather than guessing from column names or sample rows.
1. The agent writes SQL on that table, usually by adapting one of its example queries, and runs it through the Snowflake connection.
1. The agent returns the answer and states the period each figure covers.

The skill forbids writing SQL against a table whose full context the agent has not read in the current session. The context carries the must apply filters, so skipping it is how wrong answers happen. The reads in `SKILL.md` look like this:

```sql
SELECT table_fqn, summary FROM PROD.AGENTS.TABLE_CATALOG
WHERE table_fqn IN ('PROD.SCHEMA_A.TABLE_A', 'PROD.SCHEMA_B.TABLE_B');

SELECT physical_fqn, body_md FROM PROD.AGENTS.TABLE_DETAIL
WHERE table_fqn = 'PROD.SCHEMA_A.TABLE_A';
```

Every read filters on the names the domain file lists. The skill never reads `PROD.AGENTS` without that filter, because browsing the catalog is the warehouse discovery the Context Layer replaces.

```mermaid
flowchart TD
    A["Ask a question"] --> B["Load the snowflake-query-guidance skill"]
    B --> C{"Does one domain cover it?"}
    C -->|"No"| X["Stop and name the covered domains"]
    C -->|"Yes"| D["Read the summaries of the domain's tables<br/>from TABLE_CATALOG"]
    D --> E["Read the full context of the chosen table<br/>from TABLE_DETAIL"]
    E --> F["Write SQL on the table, or adapt an example query"]
    F --> G["Run it through the Snowflake connection"]
    G --> H["Return the answer and its period"]
```

### Why context lives in dbt

Table and column detail lives in each table's context, written in dbt next to the model, not in the skill files.

1. **Progressive disclosure.** The model reads a one line summary for every candidate, then the full context of only the one it needs. Loading every table's documentation up front would fill the context window, raise token cost, and lower accuracy, because model performance drops as context grows.
1. **Version control next to the transformation layer.** The context is written in the table's `schema.yml` and published when the table builds. A change is reviewed, tested in an MR, and released with the model it describes.
1. **One place to maintain.** Domain files stay short and describe how the business area works at GitLab. Table facts that change with the data model are maintained once, on that table. There is no wrapper view to keep in step.
1. **Technical context is treated as data.** Just as a physical product is not complete without its instructions, the information needed to query the data correctly and interpret the result is part of the transformation itself.

### Access and security

1. **Snowflake access is required.** Request it through [Lumos](/handbook/security/corporate/systems/lumos/ar/) and choose the **Analyst** role, or **Analyst Safe** if you need [SAFE](/handbook/enterprise-data/platform/safe-data/) data. Analyst Safe makes you a [designated insider](/handbook/legal/publiccompanyresources/#designated-insiders).
1. **Your Snowflake role controls access to the data, not the skill.** A table keeps the grants of its own schema, so a table in a `RESTRICTED_SAFE_*` schema is readable only by roles that already have that access. The permissions that govern Snowflake also govern the Context Layer.
1. **The context itself is visible to every Snowflake user.** `PROD.AGENTS` lists every agent-ready table, restricted ones included. Context holds definitions and SQL patterns only, never data values or sensitive text.
1. **Row level security lives in the data.** Where a domain needs row level security, it is built into the table the domain lists. The skill itself does not filter rows or scope results to your accounts.
1. **Missing access is reported, not worked around.** If your role lacks access to a table, the agent tells you and points you to Lumos. It does not retry with another object.

## Transition from `vq_*` views

> This section covers the move from `vq_*` views to agent-ready tables. Remove it once every `vq_*` view is converted.

Domains used to put a thin `vq_*` view over each source table in `PROD.SEMANTIC` or `PROD.RESTRICTED_SAFE_SEMANTIC`, and document it in a `semantic.md` doc block that dbt saved as the view's Snowflake comment. The agent read that comment from `INFORMATION_SCHEMA`. The wrapper view was pure overhead: a second object and a second copy of the documentation for every table. The design for agent-ready tables is in [analytics#29096](https://gitlab.com/gitlab-data/analytics/-/work_items/29096).

| | Before: `vq_*` view | Now: agent-ready table |
|---|---|---|
| What you write | A `vq_*` view, plus a `{% docs %}` block in `semantic.md` | A `meta.context` block on the table's `schema.yml` entry |
| Where the agent reads it | The view comment, from `INFORMATION_SCHEMA` | `PROD.AGENTS.TABLE_CATALOG` and `TABLE_DETAIL` |
| Name in the domain file | `PROD.SEMANTIC.VQ_<NAME>` | `PROD.<SCHEMA>.<TABLE>` |

While the move is in progress:

1. **Both shapes work.** For each listed table, the skill checks `TABLE_CATALOG` first and falls back to the view comment for a domain that has not moved yet. The eval harness grades both, and test cases may still name a view as `vq_<name>`.
1. **Do not create new `vq_*` views.** New domains and new tables use `meta.context`. See the [Add a Domain Guide](/handbook/enterprise-data/ai/context-layer/add-a-domain/).
1. **Do not convert a `vq_*` view by hand.** [analytics!15073](https://gitlab.com/gitlab-data/analytics/-/merge_requests/15073) converts the consumption and web analytics domains, and [analytics!15078](https://gitlab.com/gitlab-data/analytics/-/merge_requests/15078) converts more. Once they merge, ask the `contextlayer-setup-assistance` skill to convert a remaining view, for example `/contextlayer-setup-assistance convert vq_<name> to an agent-ready table`.
1. **Old views are dropped separately.** dbt does not drop a deleted view from Snowflake, so each conversion MR opens a Data Engineering issue to drop it.

To list the `vq_*` views that are left:

```sql
SELECT table_schema, table_name, TRIM(SPLIT_PART(comment, '---', 1)) AS summary
FROM PROD.INFORMATION_SCHEMA.TABLES
WHERE table_schema IN ('SEMANTIC', 'RESTRICTED_SAFE_SEMANTIC')
  AND STARTSWITH(table_name, 'VQ_')
ORDER BY table_schema, table_name;
```

## Benefits

1. **Accurate, governed answers.** Answers come from certified data and documented definitions, not from a model's guess about GitLab's schema.
1. **One place to maintain metadata.** Business meaning lives in a short domain file; table detail lives in dbt next to the model.
1. **Tested before release.** Every domain ships with test cases that the [Eval Harness](/handbook/enterprise-data/ai/context-layer/add-a-domain/eval-harness/) runs before a change merges.
1. **Regressions are caught in MRs.** A change to one domain is tested against its neighbors, so it does not quietly break answers elsewhere.
1. **Any team can contribute.** Teams add domains for their own business areas while the Analytics Engineering team maintains the shared skill through the analytics repository.

## Available domains

Domains are added and changed through MRs to the analytics repository, so this page does not list them. Check these sources instead.

1. **Domain files.** Each file in [`marketplace-sync/snowflake-query-guidance/references/domains/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/marketplace-sync/snowflake-query-guidance/references/domains) is one domain. Its `**Scope:**` line lists the subjects it covers.
1. **Routing table.** A domain is live only when it has a row in the routing table in [`SKILL.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/marketplace-sync/snowflake-query-guidance/SKILL.md). A domain file with no routing row is not used.
1. **Test cases.** Each file in [`agents/evals/snowflake_query_guidance/test_cases/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/agents/evals/snowflake_query_guidance/test_cases) holds a domain's test cases. They are also good examples of the questions that domain answers.
1. **Agent-ready tables.** This query lists every table that carries agent context, with its summary and keywords:

   ```sql
   SELECT schema_name, table_name, summary, keywords
   FROM PROD.AGENTS.TABLE_CATALOG
   ORDER BY schema_name, table_name;
   ```

   The summary says what the table holds and which questions route to it. To read a table's full context, select `body_md` from `PROD.AGENTS.TABLE_DETAIL` for that one table. If a table's context was published but did not parse, it shows in `PROD.AGENTS.AGENT_CONTEXT_DIAGNOSTICS`.

This query is for people browsing what exists. The agent never runs it, because it takes names only from the domain file.

You can also ask the agent which domains it covers.

## Ownership and contribution model

1. **The Analytics Engineering team maintains the skill.** The team owns the skill through the analytics repository, including the shared routing surface (`SKILL.md` and `relationships.md`), and reviews every change. Approval comes from a Semantic Layer code owner listed in the analytics repository [`CODEOWNERS`](https://gitlab.com/gitlab-data/analytics/-/blob/master/CODEOWNERS) file.
1. **Anyone can contribute.** Follow the [Add a Domain Guide](/handbook/enterprise-data/ai/context-layer/add-a-domain/) and open the MR with the [`semantic_layer_changes`](https://gitlab.com/gitlab-data/analytics/-/blob/master/.gitlab/merge_request_templates/semantic_layer_changes.md) template.
1. **Shared domains stay shared.** Several teams can contribute to one domain. No domain file belongs to a single team.
1. **Overlap is caught in review.** GitLab Duo reviews every Context Layer MR against the authoring contract and flags a definition that already lives in another domain or view. The routing check in the eval harness shows when a new domain pulls questions away from an existing one.
1. **Definitions have a home.** Business definitions live in the domain file; technical definitions live in the verified query's context. The Context Layer is the place to find the governed definition of a metric. When a business team changes a definition, the domain file must be updated through an MR, the same way the handbook is.

## Glossary

| Term | Meaning |
|---|---|
| Agent context | The contract of a verified query: a one line `summary`, `keywords`, and a body with use cases, must apply filters, keys, scope rules and example queries. Written as `config.meta.context` on a dbt model, and optionally on its columns |
| Agent-ready table | A dbt model that carries agent context, so the agent can query it directly with no wrapper view. The default shape for a verified query |
| Context layer | The `snowflake-query-guidance` skill together with the agent context published in Snowflake. Contributors extend it by adding domain files and making tables agent-ready |
| Domain | One business area the Context Layer can answer questions about. See [Available domains](#available-domains) |
| Domain file (domain guide) | `references/domains/<domain>.md`. Holds the domain's scope, its list of verified queries, vocabulary, exclusions, disambiguation questions and cross table rules |
| Eval harness | The automated test framework in `agents/evals/snowflake_query_guidance/` that runs test cases against the skill and grades the answers |
| Execution accuracy | Whether the agent's SQL returned the same result set as the case's reference query. The headline metric of a full sweep |
| Full sweep | An eval run that grades routing, execution accuracy and judge checks, with three runs per case by default |
| Golden query | A worked, verified SQL query the agent can run or adapt. These live in each verified query's `## Example Queries` section |
| Judge checks | Written, checkable assertions that an LLM judge scores the answer against. They catch what execution accuracy cannot, such as a refusal or a missing period |
| `PROD.AGENTS` | The Snowflake views the agent reads context from: `TABLE_CATALOG` (summaries and keywords), `TABLE_DETAIL` (the full body and `physical_fqn`), `COLUMN_DETAIL` (column context) and `AGENT_CONTEXT_DIAGNOSTICS` (context that did not parse) |
| Reference query | The known correct SQL for a test case. The harness runs it live and compares its result set with the agent's |
| `relationships.md` | The skill file that defines canonical keys, join chains and cardinality facts that cannot be derived from grain |
| Routing | How the agent picks which domain file and which verified query to read for a question |
| Routing check | A fast eval run that grades only whether the agent opened the right documentation. It runs no answer query |
| `schema.yml` | The dbt file that registers a model and describes its columns. For an agent-ready table it also holds the model's and columns' `config.meta.context` |
| Skill | A packaged set of instructions an agent loads when a task matches it. The Context Layer's skill is `snowflake-query-guidance` |
| `SKILL.md` | The skill's entry file. Holds the routing table, the global rules and the GitLab wide conventions |
| Test case | One question in `test_cases/<domain>.yaml`, with the documentation it should route to, a reference query, judge checks, or both |
| Verified query (VQ) | A table a domain file lists under `## Verified queries`, by its `PROD.SCHEMA.TABLE` name, that gives the agent a governed, tested path to data |

## Next steps

1. To start asking questions, follow [Context Layer Setup](setup.md).
1. To add a business area, follow the [Add a Domain Guide](/handbook/enterprise-data/ai/context-layer/add-a-domain/).
1. To test a change, see the [Eval Harness](/handbook/enterprise-data/ai/context-layer/add-a-domain/eval-harness/).

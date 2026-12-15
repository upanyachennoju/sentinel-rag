---
title: "Add a Domain Guide"
description: "How to add a new business area to the GitLab AI Context Layer, from agent-ready tables to a tested, merged domain"
---

## Who this is for

This guide is for analysts, analytics engineers and data scientists who want the [AI Context Layer](/handbook/enterprise-data/ai/context-layer/) to answer questions about their business area. A domain is one business area, made of two parts: agent-ready tables, which carry their own agent context in dbt, and a short domain file in the `snowflake-query-guidance` skill that routes questions to those tables. The Analytics Engineering team maintains the skill through the analytics repository and works with you in review to make sure a new domain does not overlap an existing one.

If your domain still uses `vq_*` views, see [Transition from `vq_*` views](/handbook/enterprise-data/ai/context-layer/#transition-from-vq_-views).

## Before you start

### Prerequisites

1. A way to commit changes to the [analytics repository](https://gitlab.com/gitlab-data/analytics) and open an MR. A local clone on an up to date `master` is easiest.
1. Snowflake access with the role your domain's data requires (see [Context Layer Setup](/handbook/enterprise-data/ai/context-layer/setup/#prerequisites)).
1. Familiarity with dbt models and `schema.yml` files in the analytics repository. See the [dbt guide](/handbook/enterprise-data/platform/dbt-guide/).

Recommended: Claude Code or OpenCode set up as described in [Agent Setup](/handbook/enterprise-data/ai/agent-setup/), so you can use the [`contextlayer-setup-assistance`](#using-the-contextlayer-setup-assistance-skill) skill. The skill makes each step faster, but it is optional. Every file format and rule is documented in [`CONTRIBUTING.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/marketplace-sync/snowflake-query-guidance/references/CONTRIBUTING.md) and [`TESTING.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/snowflake_query_guidance/TESTING.md), so you can follow them by hand.

### Where to find ideas

A good candidate domain usually has:

1. **Repeated questions.** Team members ask the same questions about the area in Slack, in issues or of the data team.
1. **Heavily used reporting.** Tableau dashboards in the area are used often, which shows demand and gives you questions and expected answers to test against.
1. **A governed source.** The data already lives in one trusted table, or can be consolidated into one.
1. **Owners who can review.** A domain owner or power user can help write test cases and confirm the answers.

The [data sources list](/handbook/enterprise-data/platform/#data-sources) shows what is already in the warehouse.

## How the skill's knowledge is organized

Each file owns one kind of fact. Keeping each fact in its one home is what keeps the skill accurate and cheap to run. This table follows [`CONTRIBUTING.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/marketplace-sync/snowflake-query-guidance/references/CONTRIBUTING.md), which is the authoring contract every MR is reviewed against.

| File | Location | Holds | Never holds |
|---|---|---|---|
| `SKILL.md` | `marketplace-sync/snowflake-query-guidance/` | The routing table, global rules, the step 4 context read order from `PROD.AGENTS`, and warehouse wide conventions such as the fiscal calendar and month grain dates | Any single table or single domain fact |
| `domains/<domain>.md` | `marketplace-sync/snowflake-query-guidance/references/domains/` | Owners, scope, the list of verified queries (agent-ready tables), vocabulary, exclusions, disambiguation questions, cross table rules and join shapes, coverage gaps, dashboards | Column facts, filters, example queries, cardinality, copied context text, pointers to other domain files |
| Model `meta.context` frontmatter | The model's entry in the `schema.yml` beside its `.sql` | `summary`: one line on the grain, what routes here and what routes away. `keywords`: the business terms and synonyms a question would use | Filters, rules, anything the body already says |
| Model `meta.context` body | Same entry, after the frontmatter | Use cases, must apply and user query filters, keys and joins, breakdown and scope rules, example queries. Published to `PROD.AGENTS.TABLE_DETAIL` | Owners, choices between tables, facts about a sibling table |
| Column `meta.context` | The column's entry in the same `schema.yml` | How to filter, aggregate or join on the column: additivity, casing, value lists, nullability. Published to `PROD.AGENTS.COLUMN_DETAIL` | Must apply filters, cross table join rules |
| Column `description` | The column's entry in the same `schema.yml` | What the column is, for people and catalogs | Query guidance. It is not the contract |
| `relationships.md` | `marketplace-sync/snowflake-query-guidance/references/` | Canonical key identity and disambiguation, key chains, cardinality that cannot be derived from two grains | Term definitions, grain restatements, derivable cardinality |

The agent reads a table's context body in full before writing SQL, but reads column context only when a join or a column needs it. Put must apply filters in the body. A filter in a column context or the domain file may never be read.

## The workflow

Make the tables agent-ready first. A domain file written before its tables have context ends up owning facts that belong on the tables.

```mermaid
flowchart TD
    A["Step 1: Pick or build the tables"] --> B["Step 2: Add meta.context to each table and the columns that need it"]
    B --> B2["Build the model so the context is published to PROD.AGENTS"]
    B2 --> C["Step 3: Write the domain file"]
    C --> D["Step 4: Add the routing row to SKILL.md"]
    D --> E["Step 5: Write test cases and run the eval"]
    E --> F{"Step 6: Does the domain meet the pass bar?"}
    F -->|"Yes"| H["Step 7: Open the MR, review, merge and roll out"]
    F -.->|"No: fix the context, the routing or the cases"| E
```

### Step 1: Pick or build the tables

1. Pick the existing marts or reports that hold the domain's data at the right grain. Any dbt model can be agent-ready, whatever its schema, so no wrapper view is needed.
1. If the table does not exist yet, build it as a normal dbt model first.
1. If the domain has duplicate sources for the same data, consolidate them first. One unified source is more accurate and more efficient than several overlapping tables.
1. Never list a `dq_*` view, a view in a workspace schema, or a new `vq_*` passthrough as a verified query. The rule covers views only. A dbt-built table in a workspace schema can be listed, like the Google Analytics tables in step 2.

When you build a domain, this query lists the tables that are already agent-ready:

```sql
SELECT schema_name, table_name, summary, keywords
FROM PROD.AGENTS.TABLE_CATALOG
ORDER BY schema_name, table_name;
```

### Step 2: Add agent context to each table

Add `config.meta.context` to the model's entry in the `schema.yml` beside its `.sql`, directly under `description:`. Write it as a YAML block scalar (`|`). The context ships with the model in one dbt MR.

The context follows this template from `CONTRIBUTING.md`:

```yaml
  - name: <model>
    description: <human description>
    config:
      meta:
        context: |
          ---
          summary: <grain, what routes here, what routes away. Nothing else.>
          keywords: [<term>, <synonym>, <abbreviation>, ...]
          ---
          ## Agent Use Cases              task → filters/columns → valid aggregation. A table when there are many.
          ## Must-apply filters           always applied, or the answer is wrong.
          ## User-query specific filters  what a given breakdown needs. Prefer a named flag over date logic.
          ## Keys and join conditions     key columns, what they identify, nullability, joins to dimensions.
          ## Breakdown & Scope Rules      double-counting traps; ALL/NULL buckets; casing; measures not covered;
                                          data-quality defects with their date window. `###` sub-sections for
                                          large value lists or dated defects.
          ## Example Queries              numbered and runnable: primary use case, secondary, non-obvious comparisons.
```

Add column context only where the description alone would let an agent go wrong:

```yaml
      - name: <column>
        description: <what the column is>
        config:
          meta:
            context: |
              <How to filter, aggregate or join on it. Additive or not. Values and casing.>
```

1. **The summary routes both ways.** It says what routes to the table and what routes away from it, in one line. The agent picks a table from summaries alone.
1. **`keywords` is an inline list.** The parser reads only `summary` and `keywords` from the frontmatter.
1. **Never use `doc()` inside `meta`.** It fails on the v1 dbt parser. Write the context inline.
1. **Leave `description` as the human definition.** Query guidance goes in the context, not the description.
1. **The context is visible to every Snowflake user,** even for a table in a restricted schema. Write definitions and SQL patterns only, never data values or sensitive text.
1. **Verify before you write.** Check every table, column, grain claim and filter against the live warehouse. Run every example query as written. Mark anything you cannot verify as **NEEDS DATA-TEAM INPUT** rather than stating it as fact.
1. **Write the fact, not the evidence.** Leave out row counts, percentages, "verified:" notes and source citations. Definitional numbers, such as fiscal boundaries and thresholds, stay.

Then build the model and check that the context was published:

1. **Build it.** The `publish_agent_context` post-hook writes the context when the model builds. A dev build publishes to your `<USER>_PROD.AGENTS` views, and the eval CI job publishes to the MR clone. A `schema.yml` change to `config.meta.context` is picked up by `🏗️🏭build_changes` and the eval job even though no `.sql` changed. Any other YAML only change, such as a description, needs the model built by name. In CI, `🔬sqg-eval-auto` builds the model, publishes the context to the MR clone's `<BRANCH>_PROD.AGENTS` and runs the eval in one job.
1. **Verify it.** The table shows in `TABLE_CATALOG` with a summary and a keyword list, `AGENT_CONTEXT_DIAGNOSTICS` has no row for it, and `COLUMN_DETAIL` lists every documented column.
1. **Production follows the merge.** Production rows appear on the first scheduled build after the MR merges. Until then the skill finds no context for the table in `PROD` and stops at step 4.

For working examples, read the `google_analytics_sessions` and `google_analytics_events` entries in [`workspace_marketing/google_analytics_4/schema.yml`](https://gitlab.com/gitlab-data/analytics/-/blob/master/transform/snowflake-dbt/models/workspaces/workspace_marketing/google_analytics_4/schema.yml), and the `web_analytics` domain file.

### Step 3: Write the domain file

Create `marketplace-sync/snowflake-query-guidance/references/domains/<domain>.md` from this template in `CONTRIBUTING.md`. Follow the section names and order, and omit sections that do not apply.

```text
---
owners:                         required.
  team: <team name>
  dris:
    - { name: <full name>, gitlab: "@<handle>" }
  slack: "#<channel>"
---
**Scope:** <keyword list the routing row matches>
# <Domain title>                what the domain tracks and answers; one line on its boundary.
## Verified queries             bare list of PROD.SCHEMA.TABLE names (the catalog key).
## Definitions                  | term | means | not to be confused with |
## Not in this domain           subjects people ask here that it can't answer. No destinations.
## Ask before answering         numbered; one per fork the views can't resolve. Bold question, then options.
## Rules this domain forces     what holds between views: join shapes, comparison shape, period anchoring.
## Needs data-team input — do not answer without confirmation
                                optional: coverage gaps; claims no single view can make.
## Dashboards                   optional: | dashboard | description | link |. A fallback, never the answer.
```

1. **`owners:` front matter is required:** the owning team, one or more DRIs and a Slack channel. The agent names them when it hits a dead end.
1. **`**Scope:**` is a keyword list,** not a sentence, and carries positive keywords only. An exclusion in the scope line makes the router match the subject it excludes.
1. **`## Verified queries` is a bare list of `PROD.SCHEMA.TABLE` names,** upper case, no backticks, for example `PROD.WORKSPACE_MARKETING.GOOGLE_ANALYTICS_SESSIONS`. This is the table's `table_fqn` in `PROD.AGENTS.TABLE_CATALOG`. Always use the production form, whatever database you test against. The table's context is the source of truth for everything else about it.
1. **Every user facing term gets a `## Definitions` row** that maps it to the documented name. A term that exists only in a table's context looks out of scope to the agent.
1. **A domain file never names another domain file.** `SKILL.md` does the routing.
1. **Queries that join two tables live in the domain file as templates,** with each table's filters left as placeholders.

For working examples, read the existing files in [`references/domains/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/marketplace-sync/snowflake-query-guidance/references/domains). Model yours on a file that follows the template above.

### Step 4: Register the routing row

A domain file is invisible to the agent until `SKILL.md` routes to it. Add one row to the routing table in [`SKILL.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/marketplace-sync/snowflake-query-guidance/SKILL.md).

1. **The row's keywords agree with the domain's `**Scope:**` line.**
1. **Search for collisions first.** Search your keywords against the existing rows. A keyword on two rows makes routing non deterministic, and neither owner's test cases will show it.
1. **Prefer specific terms to category words.** Category words steal questions from more specific domains.
1. **Add a row rather than edit one.** Editing or narrowing an existing row is what breaks other domains. If you must change an existing row, do it in a separate MR and run the whole suite (see [Changes to `SKILL.md` or `relationships.md`](eval-harness.md#changes-to-skillmd-or-relationshipsmd)).

### Step 5: Write test cases and run the eval

Every domain ships with test cases that the [Eval Harness](eval-harness.md) runs before the change merges. Writing good cases is the step that most affects quality, so read [Writing test cases](eval-harness.md#writing-test-cases) before you start.

1. Gather realistic questions with domain owners and power users. When several owners collaborate, a Google Sheet based on the [test case template](eval-harness.md#convert-the-google-sheet-to-yaml) works well. Otherwise, write the YAML directly.
1. Prompt the `contextlayer-setup-assistance` skill to convert the sheet (provide the link) to YAML. It places the file at `agents/evals/snowflake_query_guidance/test_cases/<domain>.yaml`.
1. Prompt the skill to run the test cases for your domain. Run the routing check first, then the full sweep.
1. Test your domain in full, plus the two nearest domains by scope overlap. Name those two domains, and why, in the MR description.

Without the skill, write the YAML by hand from the [case YAML schema](eval-harness.md#case-yaml-schema) and run the eval as described in [Running in CI](eval-harness.md#running-in-ci) or [Running locally](eval-harness.md#running-locally). The [Eval Harness](eval-harness.md) page covers the case format and how to read the report.

### Step 6: Iterate to the pass bar

Use the report to find the gaps: a missing rule, an ambiguous definition, or routing that lands on the wrong file. Update the table context, the domain file or the cases, rerun, and repeat. A domain is ready when it meets the [pass bar](eval-harness.md#pass-bar):

1. At least 80% execution accuracy, judged per domain.
1. At least five cases, including one expected refusal. There is no upper limit; write as many as the domain's complexity needs.
1. Gate runs use three runs per case.
1. Every failing case is reviewed and understood, even when the overall score is above 80%.

### Step 7: Open the MR and roll out

1. Open the MR in the analytics repository with the [`semantic_layer_changes`](https://gitlab.com/gitlab-data/analytics/-/blob/master/.gitlab/merge_request_templates/semantic_layer_changes.md) template and complete its author checklist.
1. Keep a routing change to an existing row out of an MR that adds new domain content, so a drop in accuracy can be traced to one or the other.
1. Resolve or answer every GitLab Duo review thread. Duo checks the MR against the authoring contract and the testing scope, and flags a definition that already lives in another domain or table.
1. Get approval from a Semantic Layer code owner listed in [`CODEOWNERS`](https://gitlab.com/gitlab-data/analytics/-/blob/master/CODEOWNERS).
1. Merge. The skill syncs to the marketplace automatically, so there is no second MR.
1. Roll the domain out with a plan that fits it:
   1. Walkthrough sessions that share the domain's accuracy rates.
   1. Tests by power users, using the test cases and their own questions.
   1. Sign off from the Data DRI and the Business DRI.
   1. A user acceptance testing checklist.

## Using the `contextlayer-setup-assistance` skill

The [`contextlayer-setup-assistance`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/contextlayer-setup-assistance/SKILL.md) skill walks you through each step from Claude Code or OpenCode. Start your agent from the analytics repository and type `/contextlayer-setup-assistance` followed by what you want, or describe the task in plain language.

| Task | Example prompts | What it does |
|---|---|---|
| Scaffold a new domain | `/contextlayer-setup-assistance get started <domain>`, or "Help me get started with a new domain guide" | Creates the domain file with every template section and a short comment under each, and drops a marker in the `SKILL.md` routing table. Then asks for your tables as `PROD.SCHEMA.TABLE` and scaffolds `config.meta.context` on each model's `schema.yml` entry, plus column context for the columns you name |
| Review fact placement | `/contextlayer-setup-assistance review my docs for <domain>`, or "Is everything in the right file for my domain?" | Runs one check at a time: files and location, structure, content placement, cases, and run results. Returns a numbered table of passes, failures and warnings |
| Review writing style | `/contextlayer-setup-assistance review writing style for <domain>`, or `/contextlayer-setup-assistance review writing style for semantic for <SCHEMA.TABLE>` | Reports only what breaks the writing rules, grouped by rule and tagged P0 (critical) to P3 (cosmetic), with a link to each line and paste ready shorter rewrites |
| Ask where a fact belongs | `/contextlayer-setup-assistance where should I document <fact>?`, or "Does a must-apply filter go in the domain file or the table context?" | Names the file and section the fact belongs in, and what must not be written anywhere else |
| Convert an SME Google Sheet to test cases | `/contextlayer-setup-assistance <Google Sheet URL> <domain>`, or "Create test cases from this sheet for my domain" | Reads the sheet and writes and validates `test_cases/<domain>.yaml` for that domain only |
| Run the eval | `/contextlayer-setup-assistance run <domain>`, or "Smoke test my domain" | Checks your environment, runs the routing check and a smoke case, states the cost, then runs the sweep and reads the results back |

What the skill will not do:

1. It does not write facts. It scaffolds placeholders, and you replace every placeholder before the MR merges.
1. It does not run dbt without asking. Ask Claude to build the models, or run `dbt build --select <model>` in your dev database yourself. That build, followed by a `TABLE_CATALOG` check, is your test.
1. It does not apply review findings on its own. It edits only after you say which findings to apply.
1. It never edits the eval harness, its `config.yaml`, its `pyproject.toml`, or any other domain's test cases. If a run needs a configuration change, it tells you what to change.

## Writing guidance and lessons learned

1. **Keep the domain file as small as possible.** Scrutinize every line and ask whether removing it changes the result. If the SQL and the answer stay the same, delete the line. Domain pass rates have improved when their context was reduced.
1. **Push table detail into the table's context.** Grain, filters, column behavior and example queries belong in `meta.context` on the model, where they stay current with it.
1. **Prefer unified data sources.** One table per subject is more accurate and more efficient than several overlapping tables.
1. **Put each definition in its right home.** Business definitions go in the domain file. Technical definitions go in the table's context.
1. **Do not teach the model what it already knows.** It already understands general concepts such as Google Analytics data. Document what is unusual about GitLab's data and how GitLab measures it.
1. **Respect the token budget.** A table's context body is read in full for every question it answers, so every line costs tokens on every query. Flag a context body over about 1,500 words or a domain file over about 1,000 words, and give a reason in the MR if you go over.
1. **Read what the agents write for you.** If you use AI to draft the domain file, read every line yourself and edit it for brevity before you open the MR.
1. **One fact, one home.** Search the domain files and the `meta.context` blocks for your term before you add it. Two domains defining the same term differently is the problem nothing else catches.

## Example MRs

| MR | Shows |
|---|---|
| [analytics!15073](https://gitlab.com/gitlab-data/analytics/-/merge_requests/15073) | Adding `meta.context` to the consumption and web analytics tables |
| [analytics!14284](https://gitlab.com/gitlab-data/analytics/-/merge_requests/14284) | Adding a new domain, before agent-ready tables. Its domain file and test cases are still good examples; build tables with Step 2, not `vq_*` views |
| [analytics!14392](https://gitlab.com/gitlab-data/analytics/-/merge_requests/14392) | A skill markdown only change: a new section in two domain files and a new rule in `SKILL.md` |
| [analytics!14589](https://gitlab.com/gitlab-data/analytics/-/merge_requests/14589) | A demonstration of testing a change to a view's documentation (closed without merging) |

## Training recording

The training session [Adding New Domains to GitLab's Context Layer](https://youtu.be/vhtuoUGoq2c), recorded in October 2026, walks through the Context Layer, adding a domain with the `contextlayer-setup-assistance` skill, and the eval harness. Commands and paths in the recording may have changed since it was made; where they differ, follow this guide and the analytics repository.

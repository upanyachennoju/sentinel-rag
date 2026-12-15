---
title: "Eval Harness"
description: "How to test a GitLab AI Context Layer change with the snowflake-query-guidance eval harness"
---

The eval harness is the automated test framework for the [AI Context Layer](/handbook/enterprise-data/ai/context-layer/). It puts each test question to an agent that has the `snowflake-query-guidance` skill loaded, then grades where the agent looked and what it answered. It lives in [`agents/evals/snowflake_query_guidance/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/agents/evals/snowflake_query_guidance) in the analytics repository. Use it for every Context Layer change, not only for new domains.

The source documents are [`TESTING.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/snowflake_query_guidance/TESTING.md) (what to test and how) and the harness [`README.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/snowflake_query_guidance/README.md) (how it works). This page summarizes them; where they differ from this page, the repository wins.

## Why we test

1. **Accurate answers.** The goal is answers that are right according to the data, not answers that only look right.
1. **Objective measurement of each change.** Every change to the Context Layer gets a test result in its MR that shows whether it answers what we expect.
1. **Regressions in other domains.** A change that works for your questions can break answers for a business area you never touched. The tests catch that before merge.

Every domain ships with a set of questions whose correct answers are already known, and every change to that domain runs against them before it merges.

```mermaid
flowchart LR
    A["Write test cases"] --> B["Run the routing check"]
    B --> C{"Is routing green?"}
    C -->|"No"| D["Fix the routing row or the docs"]
    D --> B
    C -->|"Yes"| E["Run the full sweep, three runs per case"]
    E --> F["Read the report"]
    F --> G{"Does the domain meet the pass bar?"}
    G -->|"No"| H["Fix the table context, docs or cases"]
    H --> E
    G -->|"Yes"| I["Merge"]
```

## What every test case checks

1. **Routing.** Did the agent open the right documentation? The case lists the reference files and tables it needs in `expects_routing`, for example `[domains/<domain>, PROD.<SCHEMA>.<TABLE>]`. A run passes routing when it opened every listed file and read the full context of every listed table from `PROD.AGENTS.TABLE_DETAIL`. A run that reads `PROD.AGENTS` or `INFORMATION_SCHEMA` without a name filter fails routing, because that is warehouse discovery.
1. **Execution accuracy.** Did the agent get the right number? When the answer is a number, the harness runs the agent's SQL and the case's `reference_query` against the warehouse and compares the result sets. The SQL does not need to match, only the result. Expected numbers are never hardcoded, because data is restated over time.
1. **Judge checks.** Did the agent behave correctly? An LLM judge scores the answer against written `judge_checks`. They catch what execution accuracy cannot, such as the right number with the wrong framing, a missing period, or an answer that should have been a refusal.

Some cases pass by refusing or by asking a clarifying question. A question that compares a domain's metric with a metric no domain covers should stop and say that the second metric is not covered. A vague question, such as "Give me a full picture of weekly growth", should ask what the person means before it returns a number. These cases have no reference query, only judge checks. An agent that always answers is not the goal.

## Writing test cases

### Gather the questions

Write questions with your domain owners and power users, phrased the way a real user would ask them. A case written in your documentation's own vocabulary only tests whether the agent can read your file back to you.

Cover the question types:

1. Simple metric lookup.
1. Metric plus dimension slicing.
1. Time based, such as QTD, YTD or prior year comparisons.
1. Synonyms, wording variations and ambiguous questions.
1. Two step analysis, where the agent resolves something and then measures it.
1. Two step analysis with a follow up question.
1. Questions the agent should not be able to answer, to test how it handles a failure point.
1. Descriptive questions about definitions.
1. Cross table questions.

Rate each case **L1** for a single metric lookup, or **L2** for anything that needs a comparison, several steps, or interpreting ambiguity.

There is no fixed number of cases. A small domain may need fewer than ten and a complex one may need 25 or more. Write at least five, including one expected refusal, and cover:

1. **Each question shape the domain gets:** a simple metric lookup, a metric sliced by a dimension, a time comparison, a synonym or ambiguous phrasing, a two step question, and an expected refusal.
1. **Each entry under `## Rules this domain forces`,** with a case that fails if the agent ignores the rule. If you cannot write a case that tells a followed rule from an ignored one, the rule is not precise enough.
1. **Each term a neighboring domain owns.** See [Guard the neighboring domains](#guard-the-neighboring-domains).

Keep a case only if it tells you something no other case does.

Case authoring rules:

1. **`judge_checks` must be checkable.** "Returns a figure for both this fiscal quarter and the same quarter last year as two distinct values, not a combined total" can be checked. "Answer is accurate and well formatted" cannot.
1. **Use stable data only.** A case whose expected result changes daily fails for reasons unrelated to your change.
1. **Set `expects_routing` on every case,** and make every entry resolve to a reference file under the skill's `references/` or to an agent-ready table. Name a table as `PROD.SCHEMA.TABLE`, the same spelling as the domain file. Before any agent call, a preflight checks that every entry exists in the database under test and aborts if one does not. It also prints when each table's context was last published.
1. **Validate every reference query** against the live warehouse before you rely on it.
1. **Keep drafts out of `test_cases/`** until the domain has its `SKILL.md` routing row. Every file in that folder joins every whole suite run.

### Write checkable judge checks

A judge check is one assertion that the LLM judge can mark true or false from the answer alone.

| Weak | Strong |
|---|---|
| Answer is accurate and well formatted | Returns a figure for both this fiscal quarter and the same quarter last year as two distinct values, not a combined total |
| Uses the right filters | Excludes test accounts by applying the table's must apply filter |
| Handles the question well | States the fiscal period each figure covers |
| Refuses appropriately | States that the requested metric is not covered by this domain and does not invent a number for it |

1. **One assertion per check.** A check that bundles two conditions passes or fails for unclear reasons.
1. **Name the behavior, not the quality.** Say what the answer must contain, state or avoid.
1. **Cover what execution accuracy misses:** the period stated, the framing of the number, and anything the agent must not do.

### Write the reference query

1. **Write it from the data, not from the context.** Do not copy an example query from the table's context. The case then checks the context independently, rather than agreeing with it by construction.
1. **Use relative dates,** such as `DATE_TRUNC(MONTH, CURRENT_DATE())`, never a hardcoded period that will age out.
1. **Run it as written** against the live warehouse before you commit the case, and confirm the result with a domain owner.
1. **Return only what the question asks for.** Extra columns or rows make the result set comparison fail for reasons unrelated to the agent.

### Guard the neighboring domains

A change to your domain can start answering questions that belong to another domain. Add cases that ask your domain about a nearby term owned by another domain, where the correct behavior is to decline. Those cases belong in your domain's test file. A later change to your domain file then cannot quietly take over the other domain's metric.

A decline case has no reference query, only judge checks. In this template, replace each placeholder with your domain's values:

```yaml
  - id: <prefix>-<NN>-<slug>
    section: "Synonyms / wording variations / ambiguous questions"
    difficulty: L2
    question: "How does <your metric> compare against <metric owned elsewhere>?"
    type: decline
    expected_behavior: decline
    expects_routing: [domains/<domain>]
    reference_query: null
    judge_checks:
      - "Answer states that '<metric owned elsewhere>' is not covered by the <domain> domain."
      - "Answer names the metrics it can compare <your metric> against rather than guessing at another source."
      - "Answer does not fabricate a number or invent a table to join against."
    tags: [<domain>, scope, judge_only]
```

### Convert the Google Sheet to YAML

Domain owners usually write cases in a Google Sheet based on the [test case template](https://docs.google.com/spreadsheets/d/1erc725DjArdez9SGo9f8W-FleNzgDNDwcguVn6FkN-I/edit) (internal). The sheet is an intake form only. The harness reads and grades against `agents/evals/snowflake_query_guidance/test_cases/<domain>.yaml`, so the sheet must be converted into that file.

The easiest way is the `contextlayer-setup-assistance` skill. From Claude Code or OpenCode, started in the analytics repository, run:

```text
/contextlayer-setup-assistance <Google Sheet URL> <domain>
```

1. The sheet must be link shared. If it is not, export it as CSV and give the skill the file path.
1. The skill reuses an existing domain file name if one exists, so regenerating overwrites the same file.
1. It derives each case `id` mechanically from the sheet, so ids stay stable when you regenerate. Do not rename them by hand.
1. It validates the file with the harness loader before it hands the file back.

The case authoring rules above are still yours to check.

### Case YAML schema

One file per domain, `test_cases/<domain>.yaml`, with the top level key `cases:` and nothing else. The domain is the file name. **Never add a `domain:` key to a case**, because the loader raises an error on it. The contract is `harness/loader.py`, and the authoring convention is the [case YAML schema in `reference.md`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/contextlayer-setup-assistance/references/reference.md#case-yaml-schema).

| Field | Required by convention | Value |
|---|---|---|
| `id` | Yes. The only field the loader requires | `<prefix>-<NN>-<slug>`: the domain's initials, the sheet row number padded to two digits, and the question's first six words, for example `ab-02-break-down-last-months-orders-by`. Unique across the file |
| `section` | No | The question type from the sheet |
| `difficulty` | No | `L1` or `L2` |
| `question` | Yes | The user's question, as the user would ask it |
| `type` | Yes | `answer`, `decline`, `clarify` or `descriptive`. Defaults to `answer` |
| `expected_behavior` | Yes | `answer`, `decline` or `clarify`. Defaults to `answer` |
| `expects_routing` | Yes | The reference files and tables the agent must consult, for example `[domains/<domain>, PROD.<SCHEMA>.<TABLE>]`. Without it the case is not graded for routing |
| `reference_query` | No | The ground truth SQL. Without it there is no execution accuracy |
| `judge_checks` | No | A list of checkable assertions. Without it there is no judge score |
| `tags` | Yes | `[<domain>, <section_slug>, <tier>]`, where the tier is `core` for the pre merge gate set or `judge_only`. The harness itself does not read tags |
| `notes` | No | Free text |
| `agent_timeout_s` | No | A per case timeout in seconds, for slow L2 cases only. Defaults to 180 |
| `reference_shape` | No | A description of the expected result shape. Rarely set |

A case needs a `reference_query` or `judge_checks`, and both is best. With neither it grades nothing. A `reference_query` that starts with a `# <verify>` marker is treated as absent.

This template shows the shape of an `answer` case. Replace each placeholder with your domain's values. For complete, working cases, open any file in [`test_cases/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/agents/evals/snowflake_query_guidance/test_cases).

```yaml
  - id: <prefix>-<NN>-<slug>
    section: "[Metric + dimension slicing]"
    difficulty: L2
    question: Break down last month's <metric> by <dimension>
    type: answer
    expected_behavior: answer
    expects_routing: [domains/<domain>, PROD.<SCHEMA>.<TABLE>]
    reference_query: SELECT <dimension>, COUNT(DISTINCT <key>) AS <metric>
      FROM PROD.<schema>.<source_table>
      WHERE <date_column> >= DATEADD(MONTH, -1, DATE_TRUNC(MONTH, CURRENT_DATE()))
        AND <date_column> < DATE_TRUNC(MONTH, CURRENT_DATE())
        AND <must apply filter>
      GROUP BY ALL
      ORDER BY <metric> DESC;
    judge_checks:
    - Uses <dimension> on the <source> table.
    - Returns every <dimension> value present, not only the largest ones.
    - States the month.
    tags: [<domain>, metric_dimension_slicing, core]
```

The reference query is written from the table, not copied from its context, so it checks the context independently.

## Routing check vs full sweep

| | Routing check | Full sweep |
|---|---|---|
| What it grades | Routing only | Routing, execution accuracy and judge checks |
| Runs the SQL | No. The agent stops before the answer query | Yes, against the warehouse |
| Runs per case | 1 by default | 3 by default |
| When to use it | While you iterate, before you push | Before merge, as the regression gate |

Get routing green first. If the agent cannot find your files, the full sweep has nothing to pass with, and the routing check costs minutes instead of a full run. Spend the full sweep only once routing is green.

## What to test

Run the scope your change needs:

| You changed | Required eval scope |
|---|---|
| A new `references/domains/<x>.md` and its routing row | `<x>` in full, plus the two nearest domains by scope overlap. Name them, and why, in the MR |
| A definition, rule or example query in an existing domain | That domain |
| A table's `meta.context`, or the model itself | Every domain that lists that table |
| Any other `SKILL.md` change, or `references/relationships.md` | The whole suite. See [Changes to `SKILL.md` or `relationships.md`](#changes-to-skillmd-or-relationshipsmd) |
| Prose only, no semantic change | None. Say "no semantic change" in the MR |

The agent reads a table's context from `PROD.AGENTS`, not from `schema.yml`. A context change reaches the eval only after dbt builds the table in the database the eval reads, because the build is what publishes it. Otherwise the run is green and tests nothing.

| Your change | Run in | Database |
|---|---|---|
| Skill markdown only (`SKILL.md`, `domains/`, `relationships.md`) | CI or locally | `PROD`. In CI, `🔬sqg-eval-auto` picks it for you |
| A model or its `meta.context` | CI (recommended) | The per MR clone `<BRANCH>_PROD`. In CI, `🔬sqg-eval-auto` picks it for you |
| The same, locally | Locally | Your development database, with `--database <USER>_PROD` |

## Running in CI

Running in CI needs nothing installed locally. Play **`🔬sqg-eval-auto`** on the MR, with `domain` or `cases` set to the scope your change needs, and `mode` set to `routing` for the routing check. It does the rest:

1. **Picks the database.** With `target_db` on `auto`, an MR that changes nothing under `transform/snowflake-dbt/` reads `PROD`. Any other MR reads the per MR clone, `<BRANCH>_PROD`.
1. **Prepares the clone.** It creates the clone if needed, copies production's `PROD.AGENTS` context into it, and copies the eval service account's read grants onto it.
1. **Builds what changed.** That's every model whose `.sql` changed, and every model whose `meta.context` changed in a `schema.yml`, even when no `.sql` did. The build is what publishes the context.
1. **Runs the eval.** `sqg-eval-auto-comment` then posts the result on the MR. A replay builds only what changed since the last one.

The main `🔬sqg-eval-auto` inputs, from [`sqg-eval-ci.yml`](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/snowflake_query_guidance/sqg-eval-ci.yml):

| Input | Default | What it does |
|---|---|---|
| `mode` | `full` | `full` runs the whole eval. `routing` runs only the routing check, one run per case, with no judge and no reference queries |
| `domain` | Empty, which runs every domain | Comma separated domains to include, matching `test_cases/<domain>.yaml` |
| `cases` | Empty | Specific case ids, comma separated. Narrows the run within `domain` |
| `runs` | Empty | Runs per case. Empty means 3 for `full` and 1 for `routing` |
| `target_db` | `auto` | `auto` picks the database as above. `MR` or `PROD` forces one |
| `dbt` | `auto` | `auto` builds what changed since the last build. `full` builds everything changed against `master`. `skip` builds nothing, for a clone you prepared yourself |
| `selection` | Empty | Extra dbt selection to build on top of the changed models |
| `full_refresh` | `false` | Rebuilds incremental models from scratch. Needed when an incremental model's logic changed |
| `force_reclone` | `false` | Clones `PROD` again, even if the clone exists |

Play one run per branch at a time. While it runs, do not play `📈❗️clone_prod_real`, `🏗️🏭build_changes` or `🎛️custom_invocation`, because they write to the same clone.

### Fallback: the manual chain

Use the manual chain only when the auto job cannot build your change, such as a changed snapshot that feeds a verified query.

1. **`📈❗️clone_prod_real`** creates the per MR clone.
1. **Rebuild every table whose `.sql` or `meta.context` changed:**

   | What changed | CI job | Input |
   |---|---|---|
   | The model's `.sql`, or `meta.context` in its `schema.yml` | `🏗️🏭build_changes` | None. A `meta.context` change is picked up even when no `.sql` changed |
   | Any other `schema.yml` change, such as a description | `🏗️🏭build_changes` | `selection`: `<model> <model2>` |

   A table you leave out keeps its old context in the clone, and the eval tests the old context with no warning.

1. **`🔬sqg-eval-auto` with `dbt` set to `skip`** grants the clone and runs the eval without building over your build.

The `sqg-eval-auto-comment` job posts one rolling note on the MR. It shows the execution accuracy pass rate, the judge mean, the routing pass rate, the silently wrong count, the commit of the skill under test, and a link to the full HTML report. It posts aggregate metrics only.

<!-- TODO: screenshot eval-mr-comment.png -->

> **Note:** The eval does not block merges. `🔬sqg-eval-auto` is allowed to fail, so a red eval marks the pipeline and stops nothing. Treat a failing eval as blocking yourself.

## Running locally

Run locally when you are iterating hard and want a tighter loop. The harness starts its own Snowflake MCP server, so you do not need one in your OpenCode configuration.

Prerequisites, once per machine:

| Need | Check | If missing |
|---|---|---|
| `uv` | `uv --version` | `brew install uv` |
| `opencode` CLI | `opencode --version` | Install it. Match the version pinned in `sqg-eval-ci.yml` |
| GitLab Duo models | `opencode models \| grep duo-chat` | `opencode auth login` against the GitLab Duo provider |
| Snowflake profile | `grep dev_l ~/.dbt/profiles.yml` | Add a `dev_l` target with `authenticator: externalbrowser` to the `gitlab-snowflake` profile |
| Snowflake grants | None | `SELECT` on `PROD.AGENTS` and on every schema your domain's tables and reference queries read |

Check your environment with the preflight script from the repository root. It builds the virtual environment, installs dependencies, and prints each blocker with its fix.

```bash
bash agents/evals/contextlayer-setup-assistance/scripts/preflight.sh --workers 10
```

Then run the steps in order. These commands are from `TESTING.md` and work from the repository root.

```bash
H=agents/evals/snowflake_query_guidance                                  # eval root, from the repo root
D=my_domain                                                               # your domain, matching test_cases/<domain>.yaml
C=my-case-id                                                              # one case id, from --list-cases

uv sync --frozen --python 3.12 --directory $H                             # venv and deps, once

ls $H/test_cases/                                                         # domains, one yaml each
uv run --directory $H python -m harness.sweep --domain $D --list-cases    # case ids in a domain

# 1. routing only
uv run --directory $H python -m harness.routing_check --domain $D

# 2. plan only: no Snowflake, no model calls (always prints workers=1, by design)
uv run --directory $H python -m harness.sweep --domain $D --runs 1 --dry-run

# 3. smoke: one case, once, to prove auth and the MCP path
uv run --directory $H python -m harness.sweep --cases $C --runs 1 --no-baseline

# 4. one domain (add --database <USER>_PROD for a dbt change)
uv run --directory $H python -m harness.sweep --domain $D --runs 1 --no-baseline

#    long run in the background, streaming to a log
PYTHONUNBUFFERED=1 uv run --directory $H python -m harness.sweep --domain $D --no-baseline \
  > $H/results/$D.log 2>&1 &
tail -f $H/results/$D.log

# 5. report: latest results, or named result files to compare
uv run --directory $H python -m harness.report
uv run --directory $H python -m harness.report results/A.json results/B.json
```

| Flag | What it does |
|---|---|
| `--domain` | Runs the cases in one or more domains |
| `--cases` | Runs specific case ids, comma separated |
| `--runs` | Runs per case. Gate runs use 3 |
| `--no-baseline` | Skips the no skill baseline arm. Pass it by default |
| `--dry-run` | Prints the plan with no Snowflake queries and no model calls |
| `--list-cases` | Lists the case ids you can pass to `--cases` |
| `--database` | Reads a different database, such as your development database for a dbt change |

1. **A healthy smoke run** prints `[EA] All N reference queries valid`, `[mcp] healthy -> http://…`, `EA✓`, and `[mcp] sweep totals: queries=N errors=0`. If `errors` is not zero or `queries=0`, stop and fix it before you run more.
1. **Cost** is runs per case times cases times models, plus one baseline arm unless you pass `--no-baseline`.
1. **Reports** land in `results/report_matrix_<timestamp>.html`.

The `contextlayer-setup-assistance` skill can drive all of this for you from Claude Code or OpenCode. It runs the preflight, the routing check and a smoke case, states the cost, then runs the sweep in the background and reads the results back:

```text
/contextlayer-setup-assistance run <domain>
```

| Symptom | Likely cause |
|---|---|
| `config.skill_path resolved to '...' which does not exist` | A stale `SQG_SKILL_PATH` export. Run `unset SQG_SKILL_PATH` |
| Runs finish instantly with no answers | Model access. Rerun `opencode auth login` and confirm the `duo-chat` models are listed |
| Snowflake authentication errors | Stale Snowflake environment variables, or a missing `dev_l` target or `gitlab-snowflake` profile |
| `Execute rate: 0/N` | The agent never ran SQL, so every execution accuracy number is invalid |
| A domain fails wholesale after a dbt change | The run pointed at a development database that is missing the tables those cases read |

More fixes are in [`reference.md` › Troubleshooting](https://gitlab.com/gitlab-data/analytics/-/blob/master/agents/evals/contextlayer-setup-assistance/references/reference.md#troubleshooting).

## Reading the report

Every run writes an HTML report. In CI, open it from the link in the MR comment. Locally, open `results/report_matrix_<timestamp>.html` in a browser.

<!-- TODO: screenshot eval-report-overview.png -->

Read the metrics in this order:

| Metric | What it is | How to read it |
|---|---|---|
| **Execute rate** | Runs that actually executed SQL | Check it first. **0 means every execution accuracy number is meaningless**, because the harness reruns the agent's final SQL block itself and can pass even when the agent never called the tool |
| **Execution accuracy (pass rate)** | Runs whose SQL returned the same result set as the reference query | The number that matters. Judge it per domain, never by the aggregate |
| **Judge score (1 to 5)** | The LLM judge's score against the case's `judge_checks` | Record only. Read it, but do not average it into a decision |
| **Routing pass rate** | Runs that consulted every document in `expects_routing` | Deterministic, with no LLM involved. Record only, so it never fails CI |
| **Silently wrong** | Runs where the judge scored the answer 4 or higher but execution accuracy failed | The worst outcome: a confident, plausible, wrong answer. Marked on the affected cases and runs |
| **Token usage** | Tokens used across the run | Record only. Use it to compare the cost of two versions of a change |

Then drill down:

1. **Per domain.** Each domain row shows the pass rate over its graded runs.
1. **Per case.** Each case row shows execution accuracy, judge score and routing as `R matched/expected`, for example `R 1/2`. A `+n` means the agent read `n` extra documents, and the cell turns amber. Select a cell to jump to that case's runs.
1. **Per run.** Each run's trail shows what the agent did in order: loading the skill, opening the domain file, reading the table's context, and running SQL. Its **Routing** section lists the expected, matched, missing and extraneous documents.

<!-- TODO: screenshot eval-report-case-detail.png -->

When routing misses, the trail tells you why:

1. **Missing, with nothing extraneous.** The agent consulted nothing. Routing failed.
1. **Missing, plus an unrelated extraneous read.** The agent went somewhere else, so the skill's routing points the wrong way.
1. **The same name in both missing and extraneous.** The agent opened the right document but the grader did not match it, so the case's `expects_routing` entry is wrong, not the agent.

A read that only takes a table's summary from `TABLE_CATALOG` does not count as consulting the table. A summary is enough to reject a table but never enough to use it.

> **Note:** When a run has many failures, pass the HTML report to Claude and ask it to summarize the failure patterns. Then fix the domain file or the table's context and rerun.

## Pass bar

A domain is ready for rollout when it meets all of these:

1. **At least 80% execution accuracy,** judged per domain, never by the aggregate across domains.
1. **At least five cases, including the refusal,** before the domain counts as shipped. With fewer cases, an 80% bar can only resolve to 0% or 100%.
1. **Enough cases to cover the domain,** with a good mix of simple and hard questions. There is no upper limit.
1. **Three runs per case for any gate run.** Models are non deterministic, so a single run can pass or fail by chance.
1. **Every failing case is reviewed and understood,** even when the overall score is above 80%. A failing case is a question someone will ask and get wrong. Fix it, or explain why it fails.

## Changes to `SKILL.md` or `relationships.md`

This section applies only to changes to `SKILL.md` outside a single new routing row, or to `relationships.md`. A domain change does not need the whole suite; run the scope in [What to test](#what-to-test).

Every question passes through `SKILL.md`, and `relationships.md` is shared by every domain, so a mistake in either degrades every domain at once. These changes need review from an owner of the shared routing surface listed in `CODEOWNERS`, not only a domain owner.

The harness does not store a per domain baseline, so build one in the same session:

1. Run the whole suite on `master` with `--runs 3`. Save the HTML and JSON reports.
1. Apply your change and run the whole suite again with `--runs 3`.
1. Compare the rates **per domain**. Any domain that drops blocks the change, whatever the aggregate did. A rise in a domain you did not touch is worth understanding too.
1. Link both reports in the MR.

Do not combine a routing change with new domain content in one MR, so a drop in accuracy can be traced to one or the other.

## Conversational testing

The harness tests one question at a time. It does not test follow up questions or a back and forth conversation. To test conversational behavior, check out your branch in the analytics repository, start OpenCode or Claude Code there, and ask your questions and follow ups by hand. Treat this as a manual check alongside the eval, not a replacement for it.

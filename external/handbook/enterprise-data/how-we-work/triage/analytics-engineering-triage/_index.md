---
title: "Analytics Engineering Triage Guide"
---

## Overview

Analytics Engineers rotate weekly through triage duties. While the rotation is assigned by week, the triager is responsible for **daily monitoring**, **issue processing**, and **communication** throughout their shift. This guide outlines what needs to happen each day, how to handle issues, and what to complete at the end of the rotation.

**Triage is the priority during your rotation.** Focus your time and effort on triage responsibilities. Only when there are no active triage issues should you work on business operations or OKR-related tasks.

## Triage Rotation Schedule

Triage is organized on an annual basis with all Analytics Engineers participating in the rotation. New team members are added to the rotation after one to two quarters on the team, depending on their seniority and team needs.

If you cannot complete triage during your assigned week, you are welcome to coordinate a swap with another team member.

## Daily Responsibilities

### Monitor pipeline health

Check the **#analytics-pipelines** channel each day for:

- Airflow failures  
- Monte Carlo anomalies  

When you encounter a failure:

1. [**Search existing issues**](https://gitlab.com/gitlab-data/analytics/-/issues?sort=created_date&state=opened&label_name%5B%5D=Triage%3A%3AAnalytics&first_page_size=20) to confirm whether the failure is already tracked
2. **Create or update issues**:
   - Group related failures under a single issue when they share a root cause
   - Add context to existing issues rather than duplicating them
   - For new failures, create one issue per distinct root cause using the [AE Triage Errors](https://gitlab.com/gitlab-data/analytics/-/issues/new?issuable_template=Triage:%20Errors%20AE%20) template
3. **Link to the weekly triage issue**:
   - Link all new and existing relevant issues to the current week’s triage issue
   - If an issue spans multiple weeks, link it to each relevant triage issue

#### Failures during the daily dbt run

The daily `dbt-models` task runs from about 08:45 to 14:35 UTC, and the Analytics Engineers only get notified of any failures when it finishes. To act earlier, the [**EARLY MODEL FAILURE NOTIFICATION**](https://getmontecarlo.com/monitors/7e651fe4-919c-48e6-ae42-2c1ff9863aa7/monitor-details) Monte Carlo monitor posts to **#analytics-pipelines** the first time a model fails while the run is still going (weekdays, every 30 minutes, `wk_*` models excluded).

When it fires:

- The triager, or any AE who is online, does a quick evaluation of next steps depending on which model failed: whether it can wait for the end of the run, or whether it's worth acting earlier
- Don't open an issue for the alert itself. The failed model gets its own issue through the usual triage flow once the run finishes
- Data sampling is off in Monte Carlo, so the alert doesn't show the model name. Run [Models that failed so far in today's dbt run](#models-that-failed-so-far-in-todays-dbt-run) to see it

#### Processing Issues from Triage

When an issue is created during triage:

1. **Assign to yourself**: All issues created from detected failures begin assigned to the triager
2. **Complete triage & validation**:
   - Document the problem clearly using logs, error messages, or monitoring alerts
   - Investigate the scope and identify the root cause
   - Paste relevant SQL queries and outputs in the issue to preserve context for future owners
3. **Investigate and attempt resolution**
   - Your primary responsibility as a triager is to determine the possible root cause of the issue
   - Debug, test, and explore potential fixes within your skill set
   - If the fix is expected to be [**less than 3 issue points**](/handbook/enterprise-data/how-we-work/#issue-pointing), you should implement the fix yourself
   - Document your investigation as you go, including attempted approaches, findings, and any SQL queries (with sensitive/MNPI data removed)
4. **Escalate**
   - Reassign the issue if the root cause or required fix is clearly beyond your domain expertise **or** if the work exceeds **3 issue points**
   - If the fix is **3+ issue points**, tag the Analytics Engineering Manager to determine assignment and prioritization
   - When escalating, include a concise summary of what you’ve investigated, what you’ve ruled out, what you believe the root cause may be, and why the issue requires reassignment

#### Communication with stakeholders

When pipeline failures occur, proactive communication with stakeholders is essential. Our goal is to notify stakeholders before they encounter the problem themselves.

Not all failures qualify as incidents. Review the [incident criteria](/handbook/enterprise-data/data-governance/incident-management/) to determine whether the failure requires the formal incident management process. If you're uncertain, err on the side of over-communicating.

### Review new issues created by stakeholders

1. Monitor new issues and requests in the analytics project with the `Team::Analytics Engineering` and the `workflow::1 - triage and validation` labels. You can find do so by filtering the [analytics issues](https://gitlab.com/gitlab-data/analytics/-/issues?sort=created_date&state=opened&label_name%5B%5D=Team%3A%3AAnalytics%20Engineering&label_name%5B%5D=workflow%3A%3A1%20-%20triage%20%26%20validation&first_page_size=100) by label and created date. If you have the necessary context, provide answers or direction. If the request requires a different owner, notify the team manager so they can assign an owner and schedule it for an iteration. Once an issue has been triaged, it can be moved to `workflow::2 - waiting for prioritization`
2. Monitor issues created with the `clean-up::review` label in order to [help our stakeholders route issues to the correct team](/handbook/enterprise-data/how-we-work/triage/#label-enforcement). You can use [this board](https://gitlab.com/gitlab-data/analytics/-/boards/9924098?label_name[]=clean-up%3A%3Areview) to find the issues
3. Review [issues labeled `External Request`](https://gitlab.com/gitlab-data/analytics/-/issues?sort=created_date&state=opened&label_name%5B%5D=External%20Request&first_page_size=100). The triage bot adds this label to issues opened by anyone outside the Data team, so you can find stakeholder requests quickly. Merge requests from outside the Data team get the [`External MR`](https://gitlab.com/gitlab-data/analytics/-/merge_requests?state=opened&label_name%5B%5D=External%20MR) label and a comment pointing the author to our style guides, testing steps and AI agent setup. See [External contributions](/handbook/enterprise-data/how-we-work/triage/#external-contributions) for how this works

### End of day communication

Post a brief end-of-day update in #analytics-pipelines. This ensures that if an incident occurs after your workday ends, other team members have context and can respond appropriately.

## End-of-Week Wrap-Up

At the end of your triage week:

- Close any issues that have been resolved during your rotation
- Provide updates on any issues that remain open, including current status and next steps
- Post an end-of-week handoff message in **#analytics-pipelines** so the next triager knows where to pick up when they start their week

## Useful queries

Queries that come up often during triage and development. Replace the values in the `SET` statements before you run them.

### Models that failed so far in today's dbt run

Lists every model that has failed so far in today's scheduled `dbt-models` run, earliest first. Use it while the run is still going, before results land in `prod.workspace_data.dbt_node_executions`. It reads `snowflake.account_usage.query_history`, which can lag by up to 45 minutes, and only catches failures that come from a failed Snowflake query. Workspace (`wk_*`) models are excluded.

```sql
WITH failed_queries AS (
  SELECT
    REGEXP_SUBSTR(query_text, '"node_name": "([^"]+)"', 1, 1, 'e', 1) AS failed_model,
    CONVERT_TIMEZONE('UTC', end_time)::TIMESTAMP_NTZ                  AS failed_at,
    error_code,
    LEFT(error_message, 500)                                          AS error_message
  FROM snowflake.account_usage.query_history
  WHERE start_time >= DATEADD(hour, 8, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::DATE)
    AND user_name = 'AIRFLOW'
    AND query_tag = 'dbt'
    AND execution_status <> 'SUCCESS'
    AND query_text LIKE '%"runner": "dbt__dbt-models__%__scheduled__%'
    AND query_text LIKE '%"resource_type": "model"%'
    AND query_text NOT LIKE '%"node_name": "wk^_%' ESCAPE '^' -- skip workspace (wk_*) models
)

SELECT
  failed_model,
  MIN(failed_at)                    AS first_failed_at,
  MIN_BY(error_code, failed_at)     AS error_code,
  MIN_BY(error_message, failed_at)  AS error_message,
  COUNT(*)                          AS failed_queries
FROM failed_queries
GROUP BY failed_model
ORDER BY first_failed_at
```

### Query profile

Returns the operator-level statistics behind a query's profile in Snowsight, such as rows produced and time spent per operator. Use it to find the expensive step in a slow model. It works for queries that completed in the last 14 days.

```sql
SELECT *
FROM TABLE(GET_QUERY_OPERATOR_STATS('<query_id>'));
```

### Warehouse load during a time window

Lists the queries that ran on a warehouse cluster during a time window, with how much of the cluster each one used and how long it waited in the queue. Use it to check whether a slow query was competing with other work.

```sql
SET wh_name = 'TRANSFORMING_XL';
SET cluster_number = 1;
SET start_time = '2026-01-01 09:00:00'::TIMESTAMP_LTZ;
SET end_time = '2026-01-01 10:00:00'::TIMESTAMP_LTZ;

SELECT
  start_time,
  end_time,
  query_id,
  cluster_number,
  total_elapsed_time,
  query_load_percent,
  queued_overload_time,
  query_retry_time,
  query_retry_cause
FROM snowflake.account_usage.query_history
WHERE warehouse_name = $wh_name
  AND cluster_number = $cluster_number
  AND execution_time <> 0
  AND start_time <= $end_time -- overlaps the window
  AND end_time >= $start_time
ORDER BY start_time DESC;
```

### Columns that differ between dev and prod

Lists the columns that exist in only one of prod and your `<USER>_PROD` dev database for a table. Use it to check a model change before opening an MR, or to see why a dev build doesn't match prod.

```sql
SET table_schema = 'COMMON';
SET table_name = 'DIM_DATE';
SET dev_columns = (SELECT CURRENT_USER() || '_PROD.INFORMATION_SCHEMA.COLUMNS');

WITH prod_cols AS (

  SELECT column_name
  FROM prod.information_schema.columns
  WHERE table_schema = $table_schema
    AND table_name = $table_name

), dev_cols AS (

  SELECT column_name
  FROM identifier($dev_columns)
  WHERE table_schema = $table_schema
    AND table_name = $table_name

)

SELECT
  COALESCE(prod_cols.column_name, dev_cols.column_name)                  AS column_name,
  IFF(dev_cols.column_name IS NULL, 'missing in dev', 'missing in prod') AS difference
FROM prod_cols
FULL OUTER JOIN dev_cols
  ON prod_cols.column_name = dev_cols.column_name
WHERE prod_cols.column_name IS NULL
  OR dev_cols.column_name IS NULL
ORDER BY difference, column_name;
```

### Clean up your dev databases

Tables you built for one change stay in your dev databases after you move on. When you then work on a related fix, dbt reads any upstream model you don't rebuild from those old tables, so your results can reflect the previous change instead of what's in prod. The query looks right locally, then behaves differently once it's merged. Starting from clean dev databases means every table you query was built (or cloned) for the change you're working on.

This query generates a `DROP SCHEMA` command for every schema in your `<USER>_PREP` and `<USER>_PROD` dev databases, keeping `PUBLIC`, `INFORMATION_SCHEMA` and `<USER>_PREP.TEST`. It only generates the commands: review them, then copy and run the ones you want. Run it at the start or end of a development cycle, as the [dbt guide](/handbook/enterprise-data/platform/dbt-guide/#local-environment) recommends.

```sql
SET username = CURRENT_USER();
SET prep_db = (SELECT $username || '_PREP');
SET prod_db = (SELECT $username || '_PROD');
SET prep_information_schema = (SELECT $username || '_PREP.INFORMATION_SCHEMA.SCHEMATA');
SET prod_information_schema = (SELECT $username || '_PROD.INFORMATION_SCHEMA.SCHEMATA');
USE ROLE identifier($username);
USE WAREHOUSE dev_xs;

SELECT 'DROP SCHEMA ' || $prep_db || '.' || schema_name || ';' AS drop_command
FROM identifier($prep_information_schema)
WHERE schema_name NOT IN ('PUBLIC', 'INFORMATION_SCHEMA', 'TEST')

UNION ALL

SELECT 'DROP SCHEMA ' || $prod_db || '.' || schema_name || ';' AS drop_command
FROM identifier($prod_information_schema)
WHERE schema_name NOT IN ('PUBLIC', 'INFORMATION_SCHEMA');
```

---
title: "dbt Model Deprecation"
description: "How the Data Team removes unused dbt models, and how to recover one if it was removed by mistake"
---

## Summary

The Data Team removes dbt models that nobody reads. Usage is measured in `prod.workspace_data.wk_dbt_model_inventory`, which counts consumer reads over 90, 180 and 365 days, build and test cost, and downstream models.

Looking for a model that has gone missing? Check the list of removed models on [epic gitlab-data&1850](https://gitlab.com/groups/gitlab-data/-/epics/1850). It lists every removed model, the Snowflake relation it built, and the merge request that removed it.

## Tiers

Every model sits in exactly one tier. The tier decides how much notice we give before removal.

| Tier | Rule | Approval |
|---|---|---|
| 1 Delete | No consumer reads in 365 days, no downstream models, running for at least 30 days | Opt-out. The Data Team clears the list, then there is a 1 week objection window. Silence is consent. |
| 2 Dormant | No consumer reads in 90 days but some in 365, no downstream models | Direct message to past readers, who have 2 weeks to reply. Seasonal use is checked with Finance and the business. Removed only after the main readers confirm. |
| 3 Minimal | No downstream models, not in Tier 1 or 2, and either fewer than 5 consumer reads in 90 days or a PROD table with fewer than 2 readers | Direct message to the readers, with one reminder if needed. Removed only after the main readers confirm. |
| 4 Plumbing | No consumer reads in 365 days, feeds other models, and nothing downstream at any depth is read either | Removed with its downstream models. Approved only when all of them are approved. |

Tiers are checked in order, so a model that fits an earlier tier goes there first.

Tier 2 and 3 models are never removed on silence. If the main readers haven't confirmed after the reminder, the model stays active and the owner notes it in the review sheet for the next review. Every reader is tagged in the removal merge request, so everyone who queried the model can see it, but only the main readers need to confirm.

Models outside these tiers are active.

## Removing models

These steps apply to any removal of dbt models, whether it is one of the planned batches (about 30 to 40 models grouped by folder, each with its own issue) or a few models removed on their own. The person removing the models is the owner. The removal issue is the batch issue, or a new issue if there isn't one. A model that is not in a tier, such as one replaced by a new model, skips step 1 and the reader notice. The other steps and rollback still apply. Check its downstream models yourself in `wk_dbt_model_inventory` (`downstream_model_count`) and remove or repoint them first. Record its tier as "None" with the reason, for example the model that replaces it.

1. **Pull the list.** Re-run the tier query and check that each model has cleared its approval rule. For Tier 2 and 3, the decision is recorded in the review sheet linked from the removal issue.
2. **Save the model list.** Run the query below before removing anything. The inventory drops a model once it is removed from dbt.
3. **Remove the code.** For a tiered model, downstream dependencies are already accounted for, because the inventory only lists a model as a candidate when nothing downstream is read. In the analytics repository, delete each model's SQL file and its entries in `schema.yml` and `sources.yml`, then search the project to confirm nothing still references it. CI fails if a reference is left behind. Open one merge request for the models being removed, list every model and its tier in the description, and tag the readers of each Tier 2 and 3 model.
4. **Add the models to the epic list.** Add one entry per model to the list of removed models on [epic gitlab-data&1850](https://gitlab.com/groups/gitlab-data/-/epics/1850), with its Snowflake relation, tier and the removal merge request.
5. **Wait 14 days.** See [Dropping tables in Snowflake](#dropping-tables-in-snowflake).
6. **Drop in Snowflake.** After the earliest drop date, the Data Engineer on triage drops the relations that the owner asked about in the removal issue when the merge request merged.

```sql
select
  model_name,
  lower(full_table_name) as snowflake_relation,
  materialization,
  model_path
from prod.workspace_data.wk_dbt_model_inventory
where model_name in ('<model_1>', '<model_2>')
order by model_name
```

### Notifying Tier 2 and 3 readers

The owner sends the message. Tier 2 goes to the readers listed in `consumer_readers_365d`. Tier 3 goes to the readers of the model. Tier 1 and 4 use an announcement in the #data Slack channel and need no per-person message.

> We are considering removing `<model>` from dbt. Our usage data shows you queried it `<N>` times in the last `<365 or 90>` days, most recently on `<date>`. Please reply here or in the review sheet by `<date>` to tell us whether you still need it. We won't remove it without a reply. If we hear that you don't need it, it will be removed, and it can be restored from git if something turns up later.

If there is no reply by the date, the owner sends one reminder. If there is still no confirmation, the model is not removed.

Record each decision (remove, keep, no reply), who made it and the date in the review sheet. Removal issues link to the sheet rows and don't repeat them.

## Dropping tables in Snowflake

Removing a model from dbt does not remove anything from Snowflake. The view or table stays where it is and stops updating. Dropping it cannot be reverted, so it is a separate step with its own owner.

1. When the removal merge request merges, the owner asks the Data Engineer on triage, in the removal issue, to drop the relations. The request gives the merge date and the earliest drop date (merge date plus 14 days).
2. During the 14 days, the stale relation is the safety net. Anyone still reading it gets old data instead of an error. Check query history on the relations to see whether anything unexpected is reading them.
3. After the earliest drop date, and once the owner confirms there were no unexpected reads, the Data Engineer on triage runs the `DROP`.
4. Some tables are kept for history after their models are removed. If so, note it on the epic list instead of dropping.

An incremental model is rebuilt with a full refresh like any other model. Before dropping one, the owner checks that a full refresh could still reproduce it: full refresh is not disabled for the model, and its raw source still holds the history. If it fails that check, raise it in the removal issue and decide case by case.

## Rolling back

Because the code removal is a git deletion, rollback is reverting the merge request.

- **Before the drop:** revert the merge request. Views and tables rebuild on the next run. An incremental resumes from the existing table, so check for a gap in the data and backfill if there is one.
- **After the drop:** revert the merge request and run a full refresh. Views and tables come back. An incremental comes back if it passed the full refresh check above.

After reverting, update the model's entry on the epic list so it shows the model was restored.

## No separate deprecated tag

Models are not tagged as deprecated before removal. The Tier 1 opt-out window, the Tier 2 notice and the Tier 3 confirmation already give readers warning, and a tag would add a merge request per model.

## Related

- [Dropping dbt Models](/handbook/enterprise-data/platform/dbt-guide/#dropping-dbt-models) in the dbt guide
- Removed models are listed on [epic gitlab-data&1850](https://gitlab.com/groups/gitlab-data/-/epics/1850)
- [Evaluating if a data pipeline can be deprecated](/handbook/enterprise-data/platform/pipelines/when_to_deprecate_pipeline/)
- [Unused models in the quarterly data health audit](/handbook/enterprise-data/data-governance/data-management/)

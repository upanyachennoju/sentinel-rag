---
title: "Deploy"
description: "Practices for shipping a change safely behind a feature flag and seeing how it behaves in production, with AI."
weight: 4
---

<!-- Generated from https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/4_deploy.md (release v1.0.1). Changes made here are overwritten by the next sync. -->

This page doesn't repeat the feature flag docs. The
[development guide](https://docs.gitlab.com/development/feature_flags/) and the
[rollout controls](https://docs.gitlab.com/development/feature_flags/controls/) cover flag
types, specs for both states, rollout steps and logging. The cards say what an agent adds
on top.

Agents change flags only in a local GitLab. On GitLab.com, the agent drafts the ChatOps
command and you run it.

> [!warning]
> **A skill, plugin or hook from someone else runs with your permissions.**
> It can run any command and read your tokens and files. Read it before you install it, pin a
> commit or an exact package version, and prefer the ones in your project's repo or published
> by GitLab. Do not install one only because a playbook links it.

## Contents

1. [I don't want to cause big issues when shipping](#i-dont-want-to-cause-big-issues-when-shipping)
1. [I don't know how my change behaves in production](#i-dont-know-how-my-change-behaves-in-production)
1. [My feature flags pile up after rollout](#my-feature-flags-pile-up-after-rollout)

## I don't want to cause big issues when shipping

**Start here:** before you open your next MR, ask your agent what could go wrong in
production, and how you would undo each change. Put the answer in the MR description.

**Signs**

- A change passed every test and review, and still slowed down production.
- A query is fast on test data and slow on a large namespace.
- During an incident, you design the undo while users wait.

**Try this**

1. **Let the agent map the flag.** It reads the diff and lists the code paths that the
   flag guards, the paths that escape it, and the specs that miss the flag-off state.
   You choose the flag type and the actors.
2. **Ask for the risks before the merge.** The agent has the endpoints in the diff and the
   query plans. Ask what could go wrong in production, and on which traffic. Its answer
   becomes the stop criteria and the rollback.
3. **Make the rollback part of your review.** Add a rollback check to your local review
   instructions, next to the tests and the security. The review agent checks that the MR
   says how to undo every change, and points out data that a revert would leave behind.
4. **Let the agent draft the rollout issue.** Start from the template that
   `bin/feature-flag` gives you. The agent fills in "What could go wrong?", the stop
   criteria, the dashboard links, the rollback steps and one ChatOps command for each
   rollout step. You review the draft, create the issue and run the commands.
5. **Let the agent size the first step.** For a flag on a busy path, the
   [percentage guideline](https://docs.gitlab.com/development/feature_flags/controls/#guideline-for-which-percentages-to-choose-during-the-rollout)
   asks you to estimate how many requests per minute a full rollout affects, and to
   compute a starting percentage. The agent can count the requests to the changed
   endpoints with [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery) and do the
   math in the rollout issue. *Proposed pattern, not tested.*

<details>
<summary>Example prompts</summary>

- Flag map: "List every code path that this diff changes. For each one, say if
  `<flag>` guards it. List the specs that don't cover the flag-off state. Don't write
  specs yet."
- Risks: "From the endpoints in this diff and the query plans in the MR description,
  list what could go wrong in production when `<flag>` is on. For each risk, say which
  traffic it hits and which log field would show it."
- Rollback check: "For each change in this MR, say how it is undone: the flag, a
  revert, or a migration rollback. Point out any data that the new code writes and a
  revert would leave behind."
- Rollout issue: "Fill in this rollout issue template for `<flag>`. Use the risks
  above. Write stop criteria with numbers, the rollback steps, and one ChatOps command
  for each rollout step. Don't run the commands or create the issue."

</details>

**See it done**

- **Map the flag branches in review.** [@eduardobonet](https://gitlab.com/eduardobonet)'s
  [`/db-review`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/db-review)
  maps the flag branches of each changed query, and
  [`/create-mr`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/create-mr)
  writes the command that turns on the flag into the QA steps. *Claude Code.*
- **Block the merge on rollout safety.** In Artifact Central, rollout safety is one of
  the [classes that block a merge](https://gitlab.com/gitlab-org/ops/artifact-registry/-/blob/main/docs/dev/agentic-development.md#what-blocks-a-merge)
  for agent-written MRs.
- **Hold the global step on the numbers.** In the
  [`dw_read_blobs_graphql` rollout](#i-dont-know-how-my-change-behaves-in-production),
  the comparison at the 50% step showed one GraphQL operation twice as slow with the
  flag on. The three fixes reached production before the flag went global. Write that
  check into the rollout issue as a stop criterion, so that the next rollout holds in
  the same way.

**Extensions (tools, skills, hooks, etc.)**

- @eduardobonet's
  [`/db-review`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/db-review):
  maps the flag branches of each changed query (*Claude Code*).
- [`bin/feature-flag`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/bin/feature-flag): creates the flag definition and gives you the rollout issue template.
- [ChatOps](https://docs.gitlab.com/development/feature_flags/controls/): runs each rollout step;
  the agent drafts the commands and you run them (*built in*).
- @eduardobonet's
  [`/create-mr`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/create-mr):
  writes the flag-enable command into the QA steps; it assigns the MR to eduardobonet, so change
  that first (*Claude Code, adapt before use*).
- [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery): counts requests to the changed
  endpoints from the CLI (*proposed pattern, not tested*).

<details>
<summary>Details and links</summary>

- The basics: [types of feature flags](https://docs.gitlab.com/development/feature_flags/#types-of-feature-flags),
  [feature flags in tests](https://docs.gitlab.com/development/feature_flags/#feature-flags-in-tests),
  [rolling out changes](https://docs.gitlab.com/development/feature_flags/controls/#rolling-out-changes),
  and the
  [Feature Flag Roll Out template](https://gitlab.com/gitlab-org/gitlab/-/blob/master/.gitlab/issue_templates/Feature%20Flag%20Roll%20Out.md).
- A revert puts the old code back, and leaves the data as the new code wrote it. Ask the
  review agent about the data path too.

</details>

> [!warning]
> **`/db-review` and esquery touch production data, which is
> [RED data](/handbook/security/policies_and_standards/data-classification-standard/#red).**
> Database Lab clones and production logs hold customer data. Use only
> [approved AI tools](https://internal.gitlab.com/handbook/ai-security-at-gitlab/ai-tool-catalog)
> on them, and put only aggregates in MRs, issues and Slack.

## I don't know how my change behaves in production

**Start here:** ask your agent to compare the requests with your flag on and off in the
production logs, for the endpoints in your MR.

**Signs**

- You turned on the flag, and the service dashboards look fine.
- You can't say if the endpoint that you changed got slower for the users with the flag.
- A query plan looks fine on your GDK, and you don't know how it behaves on GitLab.com
  data.

**Try this**

Agents can use three sources of production data. Each one answers a different question:

| Source | What the agent does with it | Question it answers |
|---|---|---|
| [Kibana](https://log.gprd.gitlab.net) | Designs the dashboard: the filters per flag state, the fields and the split per endpoint | What do I watch during the rollout? |
| [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery) | Searches, counts and aggregates the same logs from the CLI | Did the change behave as expected at this step? |
| [Database Lab](https://docs.gitlab.com/development/database/database_lab/) | Runs query plans on a copy of production data, refreshed about every 4 hours, with the [`postgresai` CLI](https://docs.gitlab.com/development/database/database_lab/#use-the-postgresai-cli) | Is this query fast on real data? |

1. **Let the agent pick what to watch.** Tell it what the change does and what can go
   wrong. It picks the log fields and the endpoints from the diff, and writes the stop
   criteria as rates per flag state. You approve them before the first step.
2. **Let the agent design the dashboard.** It gives you the Kibana filters for each flag
   state, the fields for each panel, and the split per endpoint. Start from the
   [FF Observability](https://log.gprd.gitlab.net/app/visualize#/?s=FF%20Observability)
   visualizations.
3. **Let the agent read the logs between steps.** With [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery), it compares the requests
   with the flag on and off, per endpoint, and checks each stop criterion. Ask for every
   endpoint where the two states differ, not only the ones that you chose. The model is
   good at finding patterns in the logs. When a criterion fires, you turn off the flag
   first and investigate after. The comparison is fair at percentage-of-actors steps,
   where the actors are picked at random. At a step scoped to a group or a user, the
   flag-on requests come from different data and a different mix of endpoints. There,
   ask the agent to compare that group before and after the step instead.
4. **Let the agent test the queries on production data.** The [`postgresai` CLI](https://docs.gitlab.com/development/database/database_lab/#use-the-postgresai-cli) runs
   `explain` on a Database Lab clone from the terminal, and `--json` gives output that the
   agent can read. The agent picks the worst keys, such as the largest namespace, and
   runs the plans for each changed query. It can also try an index on the clone with
   `exec`, before you write the migration.
5. **Get the evidence in the rollout issue.** After each step, the agent drafts a note
   with the numbers, the stop criteria and the next step. You check that the note has
   only aggregates, then you post it.

<details>
<summary>Example prompts</summary>

- What to watch: "This change `<what it does>`. Which production log fields would show
  it going wrong? Pick the fields and the endpoints from the diff, and write stop
  criteria as rates per state of `<flag>`."
- Compare: "With esquery, compare the requests with `<flag>` on and off over the last 24
  hours. For each GraphQL operation, give the request count, p50 duration and p50
  `json.db_duration_s` for each flag state. List every operation where the two differ by
  more than 20%."
- Query plans: "For each query that this diff changes, run `postgresai joe explain`
  with `--json` on `gitlab-production-main`. Use the worst keys you can find. Summarize
  the timing and buffers, and flag any plan that reads more than `<N>` buffers."
- Step note: "Check the stop criteria in `<rollout issue>` against the last 24 hours of
  logs. Draft a note for the issue with aggregates only: no usernames, paths or IDs.
  Don't post it."

</details>

**See it done**

- **Query the logs by flag state.** [@eduardobonet](https://gitlab.com/eduardobonet)
  used [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery) and a Kibana
  dashboard split by flag state on the `dw_read_blobs_graphql` flag, in
  [epic 22628](https://gitlab.com/groups/gitlab-org/-/work_items/22628). With the flag
  on, `getUserWorkflows` had a p50 of 1.35 s, against 0.65 s with the flag off. The
  step-by-step story is under "Details and links".
- **Explore the logs with the agent.** Eduardo's
  [explore process](https://gitlab.com/eduardobonet/simple-agent-orchestration#1-explore)
  has the agent query the logs and look for patterns.
- **Re-run the plans on the worst keys.** Eduardo's
  [`/db-review`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/db-review)
  re-runs the plans from the MR description on Database Lab, on the worst keys.
  *Claude Code.* [@jotolo_gl](https://gitlab.com/jotolo_gl)'s
  [`joe-bot`](https://gitlab.com/jotolo_gl/skills/-/tree/main/skills/joe-bot) gets the
  plans with `postgresai joe`, and writes the "Query plans" section of the MR.
  *OpenCode/Claude Code.*

**Extensions (tools, skills, hooks, etc.)**

- [Kibana](https://log.gprd.gitlab.net): the dashboard of filters per flag state, fields and
  split per endpoint.
- [FF Observability](https://log.gprd.gitlab.net/app/visualize#/?s=FF%20Observability)
  visualizations: the starting point for the flag dashboard.
- [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery): searches, counts and aggregates the
  same logs from the CLI.
- [Database Lab](https://docs.gitlab.com/development/database/database_lab/): a copy of production
  data for query plans, refreshed about every 4 hours.
- The [`postgresai` CLI](https://gitlab.com/postgres-ai/postgresai): runs `explain` and `exec` on a
  Database Lab clone, with `--json` output the agent can read (*external*).
- @eduardobonet's
  [explore process](https://gitlab.com/eduardobonet/simple-agent-orchestration#1-explore): has the
  agent query the logs and look for patterns.
- @eduardobonet's
  [`/db-review`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/db-review):
  re-runs the plans from the MR description on the worst keys (*Claude Code*).
- @jotolo_gl's [`joe-bot`](https://gitlab.com/jotolo_gl/skills/-/tree/main/skills/joe-bot): gets
  the plans with `postgresai joe` and writes the "Query plans" section of the MR
  (*OpenCode/Claude Code*).
- The [`pgai` Ruby gem](https://docs.gitlab.com/development/database/database_lab_pgai/): direct
  `psql` access to Database Lab; needs an access request.
- [Teleport](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/teleport/Connect_to_Database_Console_via_Teleport.md):
  reaches a production replica, or the
  [Rails console](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/teleport/Connect_to_Rails_Console_via_Teleport.md)
  for data newer than the last snapshot.

<details>
<summary>Details and links</summary>

- Logs: [feature flag logging](https://docs.gitlab.com/development/feature_flags/#logging),
  [flag states in Kibana](https://docs.gitlab.com/development/feature_flags/#search-for-feature-flag-states-in-kibana),
  and the
  [metrics to check after you enable a flag](https://docs.gitlab.com/development/feature_flags/controls/#verifying-metrics-after-enabling-feature-flag).
- Give the agent these hints. Use rates, not counts: on GitLab.com, 20% of requests log
  the flag state, exceptions and Sentry events included. A query change needs
  `json.db_duration_s` and `json.db_count`. A repository read needs
  `json.gitaly_duration_s` and `json.gitaly_calls`. Split GraphQL by
  `json.graphql.operation_name.keyword`, and other requests by
  `json.meta.caller_id.keyword`.
- If the flag's milestone has passed, set `log_state_changes: true`, or the logs carry no
  flag state.
- An endpoint with little traffic needs a longer wait for enough samples.
- Database Lab: the [`postgresai` CLI](https://gitlab.com/postgres-ai/postgresai)
  ([how to use it at GitLab](https://docs.gitlab.com/development/database/database_lab/#use-the-postgresai-cli))
  needs no access request. Direct `psql` access, for
  example with the [`pgai` Ruby gem](https://docs.gitlab.com/development/database/database_lab_pgai/),
  needs one. For data newer than the last snapshot, use Teleport to reach a
  [production replica](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/teleport/Connect_to_Database_Console_via_Teleport.md)
  or the
  [Rails console](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/teleport/Connect_to_Rails_Console_via_Teleport.md).

<details>
<summary>The dw_read_blobs_graphql rollout, step by step</summary>

[@eduardobonet](https://gitlab.com/eduardobonet), on
[epic 22628](https://gitlab.com/groups/gitlab-org/-/work_items/22628) (incremental
checkpoints), went through these steps. Each one links to the card that covers it.

| Step | What happened |
|---|---|
| Ship behind a flag ([I don't want to cause big issues when shipping](#i-dont-want-to-cause-big-issues-when-shipping)) | The GraphQL checkpoint fields moved to a new read path behind the `dw_read_blobs_graphql` flag. On GitLab.com, the flag went on for the `gitlab-org` group on 2026-08-26, then for 50% of actors on 2026-08-28 ([rollout issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/606989)). Every `dw_read_blobs_*` flag sets `log_state_changes: true` (decision `IC-D73`), so the logs split the requests by flag state. |
| Compare flag on and off | Eduardo built a Kibana dashboard split by flag state, and used [esquery](https://gitlab.com/gitlab-com/gl-infra/esquery) on the same logs. On Sep 1-2, `getUserWorkflows` had a p50 of 1.35 s with the flag on, against 0.65 s with the flag off. Its p50 `db_duration_s` went from 0.15 s to 0.62 s. One other operation got faster, and the rest stayed about the same. |
| Fix the regression | The session list rebuilt checkpoints row by row. Three backend fixes: batch `latestCheckpoint` and `duoMessages` per page ([#627867](https://gitlab.com/gitlab-org/gitlab/-/work_items/627867)), batch `firstCheckpoint` ([#628051](https://gitlab.com/gitlab-org/gitlab/-/work_items/628051)), and bound the blob fetch ([#627866](https://gitlab.com/gitlab-org/gitlab/-/work_items/627866)). A client issue removes the deprecated field from the IDE query ([gitlab-lsp#3009](https://gitlab.com/gitlab-org/editor-extensions/gitlab-lsp/-/work_items/3009)). |
| Go global | The three fixes reached production on 2026-09-08 and 2026-09-09. The flag went on for everyone on 2026-09-10. |
| Track the flag in flight ([My feature flags pile up after rollout](#my-feature-flags-pile-up-after-rollout), step 4) | [`/epic-status`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/epic-status) tracked the flag and deploy state. |

![Kibana dashboard for one flag. The top row shows the count, the request duration and the database duration over time. The bottom row shows the same metrics for the top five GraphQL operations, with the flag on in blue and off in red.](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/raw/v1.0.1/playbook/img/ff-kibana-dashboard.png)

**What to take from it.** The comparison at the 50% step found the regression, and the
flag went global only after the three fixes were in production. A stop criterion in the
rollout issue makes that hold part of the plan. At 50% of actors, the actors with the
flag on are picked at random, so the comparison is fair. The `gitlab-org` group still
had the flag on from the first step, so ask the agent to check that the result holds
without the requests from `gitlab-org`.

</details>

</details>

> [!warning]
> **Production logs and Database Lab clones are
> [RED data](/handbook/security/policies_and_standards/data-classification-standard/#red).**
> They hold customer data, GitLab's most sensitive class. Use only approved AI tools on
> them. Keep raw rows, usernames, project paths and IDs out of MRs, issues, Slack and
> anything public. Share aggregates: counts, durations and rates.
>
> Open a production console or replica session through Teleport yourself, not through the
> agent, and paste only aggregates into the agent's prompt. Your access tokens are as
> sensitive as the data they open: keep them out of prompts, logs and committed files.

## My feature flags pile up after rollout

**Start here:** when the MR that adds your next flag is ready for review, ask your agent
to open the MR that removes the flag, as a draft on top of it.

**Signs**

- A flag has been at 100% for weeks, and its code is still there.
- The rollout issue stays open after the flag is on everywhere.
- Your flags show up in the monthly report of old flags that goes to engineering managers.

**Try this**

1. **Write the removal right after the flag.** When the MR that adds the flag is ready,
   the agent has the whole change in context. That is the cheapest moment to write the
   removal: every reference, the tests and the YAML definition. Open it as a draft MR on
   top of the first one, with the ~"feature flag" label. Mark it ready when the flag is
   at 100% and stable.
2. **Or leave a patch for the housekeeper.** The agent can write the
   [`.patch` file](https://docs.gitlab.com/development/feature_flags/#optionally-add-a-patch-file-for-automated-removal-of-feature-flags)
   next to the flag YAML, in the same MR that adds the flag.
   [`gitlab-housekeeper`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/gems/gitlab-housekeeper/README.md)
   doesn't remove the flag by itself: it opens a removal MR, and you still review and
   merge it. Without a patch, it asks a model to edit each file that names the flag, one
   file at a time. Its
   [design doc](https://gitlab.com/gitlab-org/gitlab/-/blob/master/keeps/docs/delete_old_feature_flags.md)
   says that this model has no cross-file view, and that dead code stays behind. With a
   patch, it applies the removal that you wrote when you added the flag. The patch
   removes the flag as if it ends fully on, and code added since then isn't in it. If
   the patch no longer applies, the housekeeper opens no MR. It opens the MR only when
   it can read the flag state from the rollout issue, so the YAML needs a
   `rollout_issue_url`. It also waits until the flag is fully on or off, and 4 milestones
   old when enabled, 12 when disabled. Add the `feature flag::ready for removal` label to
   the rollout issue to skip the milestone wait. The flag must still be fully on or off.
3. **Ask if the removal must wait.** When the flag guards a data write, a cache key or a
   state transition, removing it isn't safe across
   [mixed-version nodes](https://docs.gitlab.com/development/feature_flags/controls/#zero-downtime-upgrade-compatibility).
   The removal then waits two milestones. Ask the agent to check, and to write the answer
   in the draft MR description.
4. **Let an agent track the flags in flight.** *Advanced.* GitLab already records the
   state: release tooling adds `workflow::*` labels to each merged MR, and ChatOps adds
   `feature flag state::*` labels to the rollout issue. The agent reads these labels and
   tells you which flags are at 100%, and which removal MRs are ready to mark ready. For
   a dashboard, ask it to write a script that refreshes the data, so no model runs while
   nothing changes.
5. **Close the loop after the merge.** When the removal is deployed everywhere, the agent
   drafts the `/chatops gitlab run feature delete` command, and you run it. It closes the
   rollout issue when you ask.

<details>
<summary>Example prompts</summary>

- Removal MR: "This MR adds `<flag>`. Create a branch on top of it that removes the
  flag as if it were fully enabled: every reference, the tests and the YAML definition.
  Open it as a draft MR with the ~"feature flag" label, and link the rollout issue."
- Housekeeper patch: "Write the `.patch` file for `<flag>`, as the feature flag docs
  describe. Don't change any other file."
- Must it wait: "Does `<flag>` guard a data write, a cache key or a state transition
  that old-version nodes share during a zero-downtime upgrade? If yes, say in which
  milestone the removal is safe."
- In flight: "For each MR that I merged in the last month that adds a feature flag, read
  its `workflow::*` labels and the `feature flag state::*` label of its rollout issue.
  Give a table of flag, environment, state and next step."

</details>

**See it done**

- **The removal is the next MR in the stack.** [@mrincon](https://gitlab.com/mrincon)
  finds that removing a flag is mechanical, repeated work, where AI pays off the most.
  The removal MR sits right after the MR that adds the flag, and the agent keeps the
  stack rebased. Prompts that get you there:
  - "Open a draft MR on top of this one that removes `<flag>` and the code it guards.
    Rebase it when the lower MR or `master` moves."
  - "List the flags that are fully rolled out. Pick one, open one removal MR for it,
    and leave a short 'rollout is done' comment on its rollout issue once the MR merges."
- **One view per epic.** *Advanced.* [@eduardobonet](https://gitlab.com/eduardobonet)'s
  [`/epic-status`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/epic-status)
  reads the deploy labels of each merged MR. For each flag, it reads the YAML on the
  default branch, the rollout issue and the last ChatOps note, and gives the next step.
  It lists the rollout issues that can close, and closes them only when you ask.
  *Claude Code.*
- **Keep "rolled out" apart from "merged".** *OpenCode:*
  [@pedropombeiro](https://gitlab.com/pedropombeiro)'s
  [`issue-state`](https://gitlab.com/pedropombeiro/gitlab-agent-skills/-/blob/e988d1cc5c4f8d5094cb27c4ea57a0291b53b9a8/skills/issue-state/SKILL.md)
  keeps implemented, merged, rolled out and verified live as separate checklist items,
  so an issue doesn't close on merge.

**Extensions (tools, skills, hooks, etc.)**

- [`gitlab-housekeeper`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/gems/gitlab-housekeeper/README.md):
  opens the removal MR for a flag, using the `.patch` file next to the flag YAML when there is one;
  you still review and merge it.
- [`/chatops gitlab run feature delete`](https://docs.gitlab.com/development/feature_flags/controls/#cleanup-chatops):
  deletes the flag after the removal is deployed everywhere; the agent drafts it and you run it
  (*built in*).
- @eduardobonet's
  [`/epic-status`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/epic-status):
  reads the deploy labels of each merged MR, and for each flag the YAML, the rollout issue and the
  last ChatOps note, then gives the next step (*Claude Code*).
- @pedropombeiro's
  [`issue-state`](https://gitlab.com/pedropombeiro/gitlab-agent-skills/-/blob/e988d1cc5c4f8d5094cb27c4ea57a0291b53b9a8/skills/issue-state/SKILL.md):
  keeps merged, rolled out and verified live as separate checklist items (*OpenCode*).

<details>
<summary>Details and links</summary>

- Housekeeper: the
  [gem README](https://gitlab.com/gitlab-org/gitlab/-/blob/master/gems/gitlab-housekeeper/README.md)
  explains what a keep is and where the keeps run. The
  [design doc of the flag removal keep](https://gitlab.com/gitlab-org/gitlab/-/blob/master/keeps/docs/delete_old_feature_flags.md)
  explains how it removes a flag today, one model call per file, and the Duo Agent
  Platform path behind `FF_REMOVAL_USE_DUO=true`, off by default. The rules for opening a
  removal MR are in its source,
  [`keeps/delete_old_feature_flags.rb`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/keeps/delete_old_feature_flags.rb).
- The basics: [cleaning up](https://docs.gitlab.com/development/feature_flags/controls/#cleaning-up)
  and [cleanup ChatOps](https://docs.gitlab.com/development/feature_flags/controls/#cleanup-chatops).
- [Feature flag change logging](https://docs.gitlab.com/development/feature_flags/controls/#feature-flag-change-logging):
  ChatOps adds the state labels only when the flag YAML has a `rollout_issue_url`.
- A draft removal MR goes stale while the flag rolls out. Ask the agent to rebase it, or
  to rebuild it from scratch when the code moved a lot.
- Some projects don't add deploy labels. There, check the deploy another way.
- For control planes across all your MRs, not only flags, see
  [Keep work flowing](/handbook/engineering/workflow/ai-assisted-development/mr-acceleration-with-ai/keep-the-work-going/).

</details>

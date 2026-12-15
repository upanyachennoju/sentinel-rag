---
title: Global Search Group
description: "The Global Search team is focused on bringing world class search functionality to GitLab.com and self-managed instances."
---

## What we do

The Global Search group builds and runs search across GitLab: group and project search over code, issues, merge requests, comments, commits, milestones, projects, users and wikis, and global search where it is enabled. We own the engines behind it, GitLab Zoekt for exact code search (generally available since GitLab 19.5) and Elasticsearch for Advanced Search, plus the PostgreSQL and Gitaly paths basic search uses, and the indexing and administrative tooling those systems need on GitLab.com, Self-Managed and Dedicated. We also own the retrieval API that GitLab's agents call through the MCP search tool, and the measurement of search quality: click-through and first-click position have been recorded per search on GitLab.com since October 2026. The direction for the next generation of code search, ranking and retrieval is in the [Project Telescope design document](/handbook/engineering/architecture/design-documents/telescope/).

This team doesn't own custom searches for specific features, such as the "filter bar" on issues which is part of the Issue Tracking category owned by the [Project Management group](/handbook/product/categories/#project-management-group).

## Team Members

The following team members are permanent members of the Global Search Group. John Mason is the group's acting Engineering Manager.

<!--
This list is maintained by hand. `group-by-slugs` matches each argument exactly against the
`slug` field in team.yml, and a slug that no longer matches is skipped silently -- the page
builds green with that person simply missing. Re-check the slugs whenever membership changes.

Slugs come from the file names under data/team_members/person in
https://gitlab.com/gitlab-com/www-gitlab-com

-->

{{< group-by-slugs john-mason rkumar555 siddharthdungarwal >}}

## What we're working on

<!--
Updated with each weekly recap, by whoever publishes that recap. If a theme below
is no longer in the latest recap, replace it rather than letting it accumulate.

Do not date this summary by hand. The page footer already renders "Last modified
<date>" from git, so a hard-coded week only adds a second freshness claim that
goes stale on its own. Link the recaps and let the footer carry the date.
-->

An executive summary of the team's most recent weekly recap, updated with each recap. The recap itself carries the detail, including the individual merge requests behind each theme.

- **Moving Zoekt index and task management out of the Rails monolith.** Exact code search currently has its indexing decided in Rails and executed in Go. A [sequenced extraction](https://gitlab.com/groups/gitlab-org/-/epics/23570) moves index planning, task scheduling and node selection into the Zoekt service in phases, each switchable per namespace and with Rails keeping a fallback planner permanently, so both sides can run side by side during the migration.
- **Making search measurable.** Most search reporting rested on signals that were wrong rather than missing — a documented latency threshold that disagreed with the emitted one, endpoints scored twice against two different targets, and a semantic search endpoint with no service-level indicator at all. Correcting those is the prerequisite for measuring search quality, which the team [proposes to do next](https://gitlab.com/gitlab-org/search-team/artifacts/-/blob/main/specs/search-relevancy-tracking/SPEC.md).
- **The group overview's subgroups and projects list is moving to Elasticsearch.** This is the group *finder* — the dropdown and autocomplete that resolve group and project names — not group-scoped content search, which Advanced Search has served for a long time. Rolling out progressively on GitLab.com; large groups get a real result count instead of "99+".
- **Broadening and hardening the search API surface.** A results page deep enough to exceed Elasticsearch's 10,000-document result window used to fail with a server error and now returns an empty page, and merge request filters that were already indexed but never queryable are now exposed in the API. Giving code search results the same structure in REST as in GraphQL is still in progress.

Recaps are published weekly.

- Global Search weekly recaps (internal) [gitlab-org/search-team/recaps](https://gitlab.com/gitlab-org/search-team/recaps/-/tree/main/recaps/weekly)

## What we run

Service ownership is declared in the [runbooks service catalog](https://gitlab.com/gitlab-com/runbooks/-/blob/master/services/service-catalog.yml), which is the machine-readable source of truth used to route alerts and error budgets. Alerts for both services page `#g_global_search_alerts`, and weekly error budget reports go to `#g_global_search`. The Global Search Engineering Manager is the DRI for both services the team owns, and delegates day-to-day operational work to the team.

| System | Service catalog entry | SRE guide | Alerts |
| --- | --- | --- | --- |
| Elasticsearch (Advanced Search) | `search`, owner `global_search` | [runbooks.gitlab.com/search](https://runbooks.gitlab.com/search/), [runbooks.gitlab.com/elastic](https://runbooks.gitlab.com/elastic/) | [`Service::Elasticsearch`](https://alerts.gitlab.net/#/alerts?filter=%7Btype%3D%22search%22%2C%20tier%3D%22inf%22%7D) |
| GitLab Zoekt (Exact Code Search) | `zoekt`, owner `global_search` | [runbooks.gitlab.com/zoekt](https://runbooks.gitlab.com/zoekt/) | [`Service::Zoekt`](https://alerts.gitlab.net/#/alerts?filter=%7Btype%3D%22zoekt%22%2C%20tier%3D%22inf%22%7D) |

Advanced Search cluster configuration is managed as code in the [`elastic-cloud`](https://gitlab.com/gitlab-com/gl-infra/observability/elastic-cloud) repository and applied by Atlantis on merge. Changes made through the Kibana UI are reverted by the next Terraform apply.

The **ActiveContext** abstraction layer and the vector stores behind semantic code search are owned by the [Semantic Code Search team in AI Core Infra](/handbook/engineering/ai/ai-platform/ai-core-infra/semantic-code-search/), not by Global Search. Global Search remains the owner of the Elasticsearch cluster that ActiveContext may use as a backing store, so incidents can require both teams.

### Incident escalation

- The Global Search group owns its services, Elasticsearch (Advanced Search), GitLab Zoekt (Exact Code Search) and the Dedicated OpenSearch clusters, from first commit to production, including on-call. The Engineering Manager is the DRI; alerts page `#g_global_search_alerts` and reach the team through the `global-search-team` Slack group. Tier 1 remains with SRE under the [Tier 2 On-Call Program](/handbook/engineering/infrastructure-platforms/incident-management/on-call/tier-2/); Search is the Tier 2 escalation for its own services.
- Current state (December 2026): the team is three engineers in three regions, so the Tier 2 seat is covered by the team during working hours and by borrowed Elasticsearch domain experts outside them. The FY28 plan staffs a team-owned rotation: an SRE joins in Q1 FY28 and the team reaches three people in EMEA, two in India and two in US/Canada by Q3 FY28, at which point borrowed cover ends. Until then the onboard and offboard steps for a domain expert are on [How we work](/handbook/engineering/ai/search/how-we-work/#incident-escalation).
- The [Global Search Incident Management document](https://gitlab.com/gitlab-org/search-team/training-materials/-/tree/main/2021-12-14-production-incident-management) is the reference for catching up on development status during an incident. Error budgets are reviewed weekly in `#g_global_search`; a burned budget stops feature work on that service until it recovers.

## Stable Counterparts

The following members of other functional teams are our stable counterparts:

| **Name**                                                 | **Role** |
| ---------------------------------------------------------| ------------------------------------------------------------------------------- |
| [Ashraf Khamis](/handbook/company/team#ashrafkhamis)     | [Senior Technical Writer](/job-description-library/product/technical-writer/) |
| [Cleveland Bledsoe Jr](/handbook/company/team#cleveland) | [Senior Support Engineer](/job-description-library/engineering/support-engineer/) |
| [Brenda Nyaringita](/handbook/company/team#bnyaringita)  | [Support Engineer(EMEA)](/job-description-library/engineering/support-engineer/) |

## Working with us

To bring something to our attention, open an issue in the relevant project with the `~"group::global search"` label. For an urgent issue, contact the Product Manager or the Engineering Manager named in [Team Members](#team-members) above. We follow the general [Product Development Flow](/handbook/product-development/how-we-work/product-development-flow/) and [Engineering Workflow](/handbook/engineering/workflow/); our own process — work scheduling, reviews, automation, indexer releases and incident escalation — is on [How we work](/handbook/engineering/ai/search/how-we-work/).

- [Global Search Team Milestone Board](https://gitlab.com/groups/gitlab-org/-/boards/1339901?label_name[]=group%3A%3Aglobal%20search)
- [Global Search Team Epics](https://gitlab.com/groups/gitlab-org/-/epics?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=group%3A%3Aglobal%20search)
- [Global Search Roadmap](https://gitlab.com/groups/gitlab-org/-/roadmap?state=all&sort=start_date_asc&layout=MONTHS&timeframe_range_type=CURRENT_YEAR&label_name%5B%5D=group%3A%3Aglobal+search&label_name%5B%5D=Roadmap&progress=COUNT&show_progress=true&show_milestones=false&milestones_type=ALL)
- Global Search team slack channel (internal) [#g_global_search](https://gitlab.slack.com/app_redirect?channel=g_global_search)
- For a production incident, see [Incident escalation](#incident-escalation) above.

### How we build

- **Agents first.** From February 2027 every engineer on the team, including the Engineering Manager, uses agents to write, test and improve code and delegates complete tasks to them; the Zoekt orchestrator and the query gateway were built this way. Throughput, cycle time, reverts and incidents are the team's measures, not individual output.
- **Risk-based review.** Low-risk changes merge once Duo findings are addressed and checks are green; medium-risk changes get one human reviewer, who may be the engineer who steered the agent; high-risk changes (index schema and migrations, authorization, customer data, public API contracts) get a second independent reviewer. Review cycle target is 24 hours. Details, the risk table and how this fits the approval rules of `gitlab-org/gitlab` are on [How we work](/handbook/engineering/ai/search/how-we-work/#mr-reviews).
- **Sync within the team, async across.** The team works within a three-hour time-zone band around its EMEA hub, with a second Engineering Manager in EMEA as the team grows in FY28; collaboration with other teams is asynchronous through issues, MRs and Slack.

## Reference

- Which scopes Advanced Search covers, and where each is available, is documented in [Advanced search: available scopes](https://docs.gitlab.com/user/search/advanced_search/#available-scopes).
- [GitLab Advanced Search Development Guidelines](https://docs.gitlab.com/ee/development/advanced_search.html)
- [Advanced search migration review guidelines](https://docs.gitlab.com/development/search/advanced_search_migration_review/), the checklist for the second reviewer on a migration. The [`advanced-migrations`](https://gitlab.com/groups/gitlab-org/search-team/maintainers/advanced-migrations) and [`advanced-framework`](https://gitlab.com/groups/gitlab-org/search-team/maintainers/advanced-framework) groups list the engineers with that domain knowledge. Their sections in [`.gitlab/CODEOWNERS`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/.gitlab/CODEOWNERS) are being changed from required to optional to match risk-based review; until that change merges they still require an approval from the group.
- [Zoekt Design Document](/handbook/engineering/architecture/design-documents/code_search_with_zoekt/)
- [Semantic Code Search](/handbook/engineering/ai/ai-platform/ai-core-infra/semantic-code-search/) — the ActiveContext framework and RAG for code, owned by AI Core Infra
- Sibling pages: [How we work](/handbook/engineering/ai/search/how-we-work/), [Jobs to be Done](/handbook/engineering/ai/search/jtbd/) and the [Advanced Search rollout timeline](/handbook/engineering/ai/search/es-rollout-timeline/)

### Severity Labels for Search Issues (`~advanced search`, `~global search`)

Kept on this page because the company [issue triage](/handbook/product-development/how-we-work/issue-triage/) page routes Global Search severity decisions to this section.

| Type of Operation | `~severity::1` - Blocker | `~severity::2` - Critical | `~severity::3` - Major  | `~severity::4` - Low |
| ------------------|--------------------------|---------------------------|-------------------------|----------------------|
| Recall Record, Global | Above 10 seconds to timing out | Between 7 and 10 seconds | Between 4 and 7 seconds | Between 2 and 4 seconds |
| Time until inserted record is recallable | Above 15 minutes | Between 15 and 10 minutes | Between 10 and 5 minutes | Between 3 and 5 minutes|

- Recall Record, Global: the time it takes to recall a record using a globally scoped search of GitLab.com. Records could be entities such as projects, users, groups, etc.
- Time until inserted record is recallable: the elapsed time between adding a new record and having that new record be recallable via a search. This process depends on many underlying technologies such as the [Go indexer](https://gitlab.com/gitlab-org/gitlab-elasticsearch-indexer), [Sidekiq queues](https://docs.gitlab.com/ee/development/advanced_search.html#how-does-it-work), and the Elasticsearch database.

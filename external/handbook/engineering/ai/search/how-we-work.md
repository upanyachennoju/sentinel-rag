---
title: Global Search - How we work
description: "Team process for the Global Search group: day-to-day work, reviews, automation, releases and incident escalation."
---

## Scope of this page

This page carries the Global Search group's own process. The [group page](/handbook/engineering/ai/search/) stays short: who the team is, what it builds, what it runs, and what it is working on. Anything the team itself needs to look up — how work is scheduled, who reviews what, which automations exist, how the indexers are released, and how production incidents reach us — lives here.

## Work

We follow the general workflow and principles defined in [Product Development Flow](/handbook/product-development/how-we-work/product-development-flow/) and [Engineering Workflow](/handbook/engineering/workflow/). To bring an issue to our attention, create an issue in the relevant project, add the `~"group::global search"` label and any other suitable labels. For an urgent issue, contact the Product Manager or the Engineering Manager named on the [group page](/handbook/engineering/ai/search/#team-members).

Guidelines the team follows day to day:

- We work synchronously within the team and asynchronously with other teams. The Engineering Manager, engineers and partner PM or designer work within a three-hour time-zone band centred on EMEA; new headcount is placed to keep that band, and a second Engineering Manager in EMEA is part of the FY28 plan. With other GitLab teams we communicate asynchronously through GitLab issues and MRs, Slack and Google Docs, and we keep this page and our specs current so they serve as context for agents as well as people.
- We organize our tasks under epics and issues. The Product Manager and Engineering Manager go through the backlog at the planning phase of each release and put issues into the next one or two milestones. Issues on the [milestone board](https://gitlab.com/groups/gitlab-org/-/boards/1339901?label_name[]=group%3A%3Aglobal%20search) are sorted by priority, highest first.
- We apply the Deliverable label to issues we intend to close in a milestone, before the milestone starts. Issues added during a milestone should not have it. We review these issues in the middle of the milestone, usually the first week of each month, and remove the label from issues that are not likely to make the release.
- We apply the Stretch label to issues we intend to start during a milestone but are not committing to close.
- We work with the UX team on features needing design input by applying a UX workflow label and assigning the UX counterpart. We use `workflow::problem validation` and `workflow::solution validation` for user research and `workflow::design` for UI design and prototyping; `workflow::ready for development` indicates development can start. For minor UX changes we contact our UX counterpart or the Product Design Manager directly.
- We work with the [Developer Experience](/handbook/engineering/infrastructure-platforms/developer-experience/) team on issues needing a testing perspective by creating an [RFH](/handbook/engineering/infrastructure-platforms/developer-experience/#request-for-help-process).
- We work with the Technical Writing team on issues needing documentation change by applying the `documentation` label and assigning our counterpart. The documentation change normally happens together with the code change.
- We work with our stable counterpart in the Security team on issues needing a security perspective, using [team planning issues](https://gitlab.com/gitlab-org/search-team/team-tasks/-/issues/17) for communication.
- We collaborate with the Support Engineering team on issues directly, and invite our counterpart to the team meeting every month.
- When team members are ready for their next task they pick an issue from the milestone board and assign it to themselves, prioritizing Deliverable issues. The issue owner is responsible for the solution, and can break the issue into smaller iterative sub-issues.
- Before going out of office for an extended time, assign items still in review to the Engineering Manager, who reassigns as needed. Whoever reviews work from someone out of office is welcome to complete the requested changes if they are comfortable with the remainder.
- We review and prioritize bugs every week. Severity approximates the Risk Matrix for potential risk and frequency; priority is based on total impact over time. The weekly pass is: review all new bugs for content, priority, severity and milestone; review bugs missing priority or severity; prioritize bugs for the current milestone, targeting 10% of scheduled work; and schedule the rest against capacity, severity, priority and relationship to scheduled work.

## MR reviews

Review is proportional to risk. Every MR needs a green pipeline, clean security scans, coverage of the changed lines and functional tests for new behaviour before it merges; the amount of human review depends on the risk class below. The author classifies the MR in its description and a reviewer may raise the class, never lower it. Our review cycle target is 24 hours.

| Risk class | What it covers | Review required |
| --- | --- | --- |
| Low | Documentation, specs, test-only changes, refactors with no behaviour change, dashboard and alert tuning | None beyond automated checks. Merge once Duo review findings are addressed and checks are green. |
| Medium | New or changed search behaviour behind a feature flag, query builder changes, indexer changes, ranking changes covered by the weekly precision@5 evaluation | One human reviewer, who may be the engineer who steered the agent that wrote the change. |
| High | Advanced Search migrations and index schema changes, Zoekt index format changes, anything touching authorization or permission filtering, customer data handling, public REST or GraphQL contracts, billing or usage events | A second independent reviewer with domain knowledge, in addition to the first. Migrations are high risk because an incorrect one affects availability in the same way a database migration does. |

- Draft status means the MR is not ready to merge, but the author may still ask for a review. Unless the review is urgent, wait for the pipeline to pass first.
- We use [Conventional Comments](https://conventionalcomments.org/) in review comments.
- The author resolves only the threads they have fully addressed; anything else is resolved by the reviewer.
- Any engineer on the team may review a Global Search MR; the reviewer for a high-risk change is drawn from the [`advanced-framework`](https://gitlab.com/groups/gitlab-org/search-team/maintainers/advanced-framework) or [`advanced-migrations`](https://gitlab.com/groups/gitlab-org/search-team/maintainers/advanced-migrations) group as appropriate. Merging in `gitlab-org/gitlab` also follows that project's own approval rules. Its `[Advanced Search Framework]` and `[Advanced Search Migration]` CODEOWNERS sections are being changed from required to optional to match this model; until that change merges, an MR touching those paths still needs an approval from the listed group. The [advanced search migration review guidelines](https://docs.gitlab.com/development/search/advanced_search_migration_review/) remain the checklist for the second reviewer on a migration.

## Automation

Each automation's process is documented in the repository it runs from. The links below are entry points, not a duplicate of the process.

### Marking advanced search migrations obsolete

Migrations older than one milestone before the last required stop are marked obsolete automatically. Two [GitLab Housekeeper](https://gitlab.com/gitlab-org/gitlab/-/blob/master/gems/gitlab-housekeeper/README.md) keeps do the work, both living in `gitlab-org/gitlab`:

1. [`Keeps::MarkOldAdvancedSearchMigrationsAsObsolete`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/keeps/mark_old_advanced_search_migrations_as_obsolete.rb) — prepends `Search::Elastic::MigrationObsolete`, swaps the spec for the deprecated-migration shared example, updates the dictionary file, and assigns a Global Search backend engineer.
1. [`Keeps::DeleteObsoleteAdvancedSearchMigrations`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/keeps/delete_obsolete_advanced_search_migrations.rb) — deletes all but the most recent obsolete migration.

The marking keep runs monthly from the [`engineering-productivity/team` scheduled pipelines](https://gitlab.com/gitlab-org/quality/engineering-productivity/team/-/pipeline_schedules), in the `automatic-mark-search-migrations-obsolete` job defined in that project's [`.gitlab-ci.yml`](https://gitlab.com/gitlab-org/quality/engineering-productivity/team/-/blob/main/.gitlab-ci.yml). The schedule sets `AUTO_MARK_OBSOLETE_SEARCH_MIGRATIONS`, which gates both the job and its failure alert to `#g_global_search_alerts`. The removal keep is run manually.

The MR assignee still has manual steps: checking `marked_obsolete_by_url`, clearing `.rubocop_todo/` references, removing `migration_has_finished?` backwards-compatibility branches, and backing up deleted migrations to the [migration graveyard](https://gitlab.com/gitlab-org/search-team/migration-graveyard). These are listed in the [advanced search migration style guide](https://docs.gitlab.com/development/search/advanced_search_migration_styleguide/#cleaning-up-advanced-search-migrations).

## Indexer releases

Both indexers release themselves weekly from a scheduled pipeline and document the process in-repo:

1. **Elasticsearch indexer**: [`doc/process.md`](https://gitlab.com/gitlab-org/gitlab-elasticsearch-indexer/-/blob/main/doc/process.md) in `gitlab-org/gitlab-elasticsearch-indexer`. A weekly schedule with `SCHEDULE_TYPE=weekly_release` runs `release_create_mr`, which uses `git-cliff` to decide whether conventional commits warrant a bump, opens the release MR, and tags on merge. `renovate-gitlab-bot` then opens the MR bumping `GITLAB_ELASTICSEARCH_INDEXER_VERSION` in `gitlab-org/gitlab`. That document also lists the current maintainers and the trainee maintainer process.
1. **Zoekt indexer**: [`DEPLOYMENT_PROCESS.md`](https://gitlab.com/gitlab-org/gitlab-zoekt-indexer/-/blob/main/DEPLOYMENT_PROCESS.md) in `gitlab-org/gitlab-zoekt-indexer`, covering both the indexer and the Zoekt webserver. Tagging is automated the same way, but propagating a release is a manual chain across the CI image, CNG, the [`gitlab-zoekt` chart](https://gitlab.com/gitlab-org/cloud-native/charts/gitlab-zoekt) and the main GitLab chart. Follow the steps in that file rather than reproducing them here.

## Incident escalation

For a production incident needing Elasticsearch or Zoekt expertise, escalate through the [Tier 2 On-Call Program](/handbook/engineering/infrastructure-platforms/incident-management/on-call/tier-2/). SREs and on-call engineers can reach the team through the `global-search-team` Slack group. The [Global Search Incident Management document](https://gitlab.com/gitlab-org/search-team/training-materials/-/tree/main/2021-12-14-production-incident-management) is the reference for catching up on development status while resolving an incident, and in an emergency we follow the [Incident Management](/handbook/engineering/infrastructure-platforms/incident-management/) handbook.

The team owns on-call for its services. Today, with three engineers across three regions, the Tier 2 seat is covered by the team during working hours and by borrowed Elasticsearch domain experts outside them, especially over holidays; domain experts are identified by `domain_expertise` on their team member profile and are not expected to work outside their normal hours. The FY28 staffing plan ends this arrangement: an SRE joins in Q1 FY28 and the team reaches three engineers in EMEA, two in India and two in US/Canada by Q3 FY28, which is enough for a team-owned rotation with daytime cover in every region. The onboard and offboard steps below apply until then.

### Onboard a domain expert from another group

- Suggest the team member add `elasticsearch` as their `domain_expertise` in their team member profile.
- Add the team member to the `global-search-team` Slack group, which SREs and other on-call engineers use to contact us in an emergency.
- Create the access request granting them access to the Elasticsearch cluster.
- Schedule a [walk-through session](https://youtu.be/dK-G-pLVRfE) covering the current architecture and development status.

### Offboard a domain expert

- Remove the team member from the `global-search-team` Slack group.
- Revoke the team member's Elasticsearch cluster access.

## Breaking changes

Before a major milestone starts we prepare an epic with all the breaking change issues linked. We work to get approvals as usual but keep each MR in draft to prevent it merging before the major milestone. An independent MR can target `master`; otherwise we use a sequence of MRs whose target branches point at each other, so each one retargets `master` as the previous merges.

Every MR created before the breaking change milestone carries a warning in its description stating that it must be kept as a draft and cannot be merged until the milestone date.

## Bugfix backports

We review bugfix merge requests every week, using the scoped labels `backport::required`, `backport::skip` and `backport::complete`.

- `backport::skip` is applied to merge requests that need no backport.
- `backport::required` is applied in the initial review to merge requests that need backporting to a previous release. The DRI follows the [patch release process](/handbook/engineering/releases/patch-releases/#patch-release-process) to backport the fix, then applies `backport::complete`.

## Performance testing

We are exploring [Rally](https://esrally.readthedocs.io/en/stable/) for performance testing the Elasticsearch cluster. Workload data is determined using Kibana and stored in a [Google Sheet](https://docs.google.com/spreadsheets/d/1K_MteuTEX0spu0jOiRt9BqDLZXywUhQ9NUw7PbU8odw/edit?usp=sharing) (internal).

## Boards and links

- [Global Search Team Milestone Board](https://gitlab.com/groups/gitlab-org/-/boards/1339901?label_name[]=group%3A%3Aglobal%20search)
- [Global Search Team Workflow Board](https://gitlab.com/groups/gitlab-org/-/boards/4440461?not[label_name][]=UX%20Paper%20Cuts&label_name[]=group%3A%3Aglobal%20search&milestone_title=Started)
- [Bug Review Board](https://gitlab.com/groups/gitlab-org/-/boards/2118530?label_name[]=type::bug&label_name[]=group%3A%3Aglobal%20search)
- [Global Search Team Epics](https://gitlab.com/groups/gitlab-org/-/epics?scope=all&utf8=%E2%9C%93&state=opened&label_name[]=group%3A%3Aglobal%20search)

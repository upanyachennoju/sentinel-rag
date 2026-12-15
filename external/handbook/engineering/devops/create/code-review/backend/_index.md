---
title: "Create:Code Review BE Team"
description: The Create:Code Review BE team is responsible for all backend aspects of the product categories that fall under the Code Review group of the Create stage.
---

## Common Links

- GitLab Team Handle: [`@code-review-be`](https://gitlab.com/code-review-be)
- Slack Channel: [`#g_create_code-review`](https://gitlab.enterprise.slack.com/archives/C01EMBKS5DW)
- Slack Handle: `@code_review_be`
- Issue Tracker: [`create-stage/code-review-be`](https://gitlab.com/gitlab-com/create-stage/code-review-be)

## Commonly Monitored Issue Lists

- [Planning Issues](https://gitlab.com/gitlab-org/create-stage/-/issues/?sort=due_date&state=opened&label_name%5B%5D=group%3A%3Acode%20review&label_name%5B%5D=Planning%20Issue)
- [OKRs](https://gitlab.com/gitlab-com/gitlab-OKRs/-/issues/?sort=title_asc&state=opened&label_name%5B%5D=devops%3A%3Acreate&label_name%5B%5D=group%3A%3Acode%20review&label_name%5B%5D=backend)
- [Release Board](https://gitlab.com/groups/gitlab-org/-/boards/2159734)
- [Workflow Board](https://gitlab.com/groups/gitlab-org/-/boards/2365724) (be sure to add a `milestone` filter)
- [Reliability](https://gitlab.com/gitlab-org/gitlab/-/boards/4227439?not[label_name][]=type%3A%3Afeature&label_name[]=group%3A%3Acode%20review)
- [Security](https://gitlab.com/gitlab-org/gitlab/-/issues/?sort=due_date&state=opened&label_name%5B%5D=security&label_name%5B%5D=group%3A%3Acode%20review&amp;not%5Blabel_name%5D%5B%5D=type%3A%3Afeature)
- [InfraDev Issues](https://gitlab.com/gitlab-org/gitlab/-/issues/?sort=due_date&state=opened&label_name%5B%5D=infradev&label_name%5B%5D=group%3A%3Acode%20review&amp;not%5Blabel_name%5D%5B%5D=type%3A%3Afeature&amp;not%5Blabel_name%5D%5B%5D=severity%3A%3A4)

## Metrics and KPIs

You can find our dashboards here:

- [Centralized Engineering Metrics](https://10az.online.tableau.com/#/site/gitlab/views/TopEngineeringMetrics_16989570521080/TopEngineeringMetricsDashboard)

## How We Work

### Working with our team

As stewards for some of the more high profile features - Merge Request pages, Approval Rules, etc - we receive a large number of inquires and requests for assistance or information about them, as well as the dependent features that it encompasses. We welcome them, as issues or Slack inquires, and we strive to be responsive to these, in the interest of Collaboration and Results, but we also must balance the value of Efficiency.

Our target is to respond to incoming requests within 2 working days, although we will frequently respond more quickly, depending on team member availability, experience, and workload.

To contact the Code Review BE team in GitLab, you can use the `@code-review-be` handle.

### What to work on

The primary source for things to work on is the [Code Review Release board](https://gitlab.com/groups/gitlab-org/-/boards/2159734?milestone_title=Started)
for the current iteration cycle, which
lists all of the Deliverable and Stretch issues scheduled for this cycle.

The lists are compiled by the Product Manager and Engineering Managers following the
[milestone planning process](/handbook/engineering/ai/ai-coding/code-review/#how-we-work),
with input from the team and other stakeholders.
The iteration cycle start on the Monday before the 3rd Thursday of the month,
and is identified by the GitLab version set to be released.

There is also the [Code Review backend _assignment_ issue board](https://gitlab.com/groups/gitlab-org/-/boards/2142016?milestone_title=Started),
which shows the same Deliverable
and Stretch issues, now grouped by assignee, with the left-most list listing
issues not currently assigned to any backend engineer.

#### What to work on first

Deliverables are considered top priority and are expected to be done by the end
of the iteration cycle on the Friday before the 3rd Thursday of the month,
in time for the [monthly release](/handbook/engineering/releases/).

These top priority issues are assigned to engineers on or ahead of the start of the
milestone, and it is their responsibility
to make a best effort to get them done during that cycle, and to inform their
engineering manager if anything is standing in the way of their success.
You can find the issues assigned to you on the [Code Review backend assignment issue board](https://gitlab.com/groups/gitlab-org/-/boards/2142016?milestone_title=Started).

Many things can happen during a month that can result in a deliverable
not actually being completed by the end of a cycle, and while this usually
indicates that the engineering manager was too optimistic in their estimation
of the issue's weight, or that an engineer's other responsibilities ended up
taking up more time than expected, this should never come as a surprise to the
engineering manager.

The sooner this potential outcome is anticipated and communicated, the more time
there is to see if anything can be done to prevent it, like reducing the scope
of the deliverable, or finding a different engineer who may have more time to
finish a deliverable that hasn't been started yet.
If this outcome cannot be averted and the deliverable ends up missing the
cycle, it will simply be moved to the next cycle to be finished up, and the
engineer and engineering manager will have a chance to
retrospect and learn from what happened.

Generally, your deliverables are expected to take up about 75% of the
time you spend working in a month. The other 25% is set aside for other
responsibilities (code review, community merge request coaching, helping people out in Slack, participating in discussions in issues,
etc), as well as urgent issues that come up during the month and need someone
working on them immediately (regressions, security issues, customer issues, etc).

#### What to work on next

If you have time to spare after finishing your deliverables and other
activities, you can spend the remaining time working on Stretch issues, which
can be found on the same issue boards.

These lower priority issues are _not_ expected to be done by the end of the
iteration cycle, but are to be Deliverables in the _next_ cycle, so any progress
made on them ahead of time is a bonus.

Stretch issues are usually not directly assigned to people, except in cases
where there is clearly a most appropriate person to work on them, like in the
case of technical debt, bugs related to work someone did recently, or issues
someone started on before but hasn't had a chance to finish yet.

If no Stretch issues are assigned to you yet, you can find new ones to pick up
by [filtering the Code Review Release board](https://gitlab.com/groups/gitlab-org/-/boards/2159734?&assignee_id=None&milestone_title=Started)

If anything is blocking you from getting started on an issue immediately,
like unanswered questions or unclear requirements, you can skip it and consider
another issue, as long as you put your findings and questions in the
issue, so that the next engineer who comes around may find it in a better state.

Instead of picking up Stretch issues, you may also choose to spend any
spare time working on anything else that you believe will have a significant
positive impact on the product or the company in general.
As the general guidelines state, "we recognize that inspiration is
perishable, so if you're enthusiastic about something that generates great
results in relatively little time feel free to work on that."

We expect people to be managers of one and prefer responsibility over rigidity,
so there's no need to ask for permission if you
decide to work on something that's not on the issue board, but please keep your
other responsibilities in mind, and make sure that there is an issue, you are
assigned to it, and consider sharing it in [#g_create_code-review](https://gitlab.slack.com/archives/g_create_code-review).

### Monitoring availability and performance

The Create:Code Review BE team is responsible for keeping some API endpoints and
controller actions available (i.e. not emitting errors/500s) and performant (i.e. below our latency targets).

#### Availability dashboards

We use the following dashboards to monitor and identify issues impacting our error budget and users of our features:

- [(Grafana) Code Review: group error budget detail](https://dashboards.gitlab.net/d/stage-groups-detail-code_review) (internal only)
- [(Sentry) Code Review Workflow - Users experiencing errors](https://new-sentry.gitlab.net/organizations/gitlab/dashboard/27/?dataset=events&project=3&statsPeriod=24h) (internal only)
- [(Sentry) MR Homepage - Users experiencing errors](https://new-sentry.gitlab.net/organizations/gitlab/dashboard/33) (internal only)

For root cause analysis, we explore if site-wide / infrastructure instability may be causing issues, by:

- Checking if other stage groups experience the same apdex/error patterns: [stage groups](https://dashboards.gitlab.net/dashboards/f/stage-groups/stage-groups)
- Checking system-specific dashboards for impact:
  - [sidekiq: Overview](https://dashboards.gitlab.net/d/sidekiq-main/sidekiq3a-overview)
  - [sidekiq: Shard detail](https://dashboards.gitlab.net/d/sidekiq-shard-detail/sidekiq3a-shard-detail)
- Searching through recent incidents in [gitlab-com/gl-infra/production/-/issues](https://gitlab.com/gitlab-com/gl-infra/production/-/issues?sort=created_date&state=opened&first_page_size=100)

#### Monitoring automation

Alerts for events impacting our feature category are posted to the [#g_create_code-review_alerts](https://gitlab.enterprise.slack.com/archives/C082E78PJJK) Slack channel:

- Prometheus SLO violation alerts ([configuration](https://gitlab.com/gitlab-com/runbooks/-/blob/aab93b33baa1da414f4d03454f887c78d7222463/services/teams.yml#L253-262))
- Sentry alerts for users experiencing errors:
  - All Code Review Workflow errors ([configuration](https://new-sentry.gitlab.net/organizations/gitlab/alerts/rules/details/9))
  - MR homepage API errors ([configuration](https://new-sentry.gitlab.net/organizations/gitlab/alerts/rules/details/16))

Every Monday, the 7-day error budget for the past week is automatically posted in [#g_create_code-review](https://gitlab.enterprise.slack.com/archives/C01EMBKS5DW).

Issues are created automatically for the following database problems:

- [Table growth anomalies](https://gitlab.com/gitlab-com/gl-infra/capacity-planning-trackers/gitlab-com/-/issues/?state=opened&label_name%5B%5D=anomaly&label_name%5B%5D=group%3A%3Acode_review)
- [Table size approaching or above limits](https://gitlab.com/gitlab-org/gitlab/-/issues/?state=opened&label_name%5B%5D=database%3A%3Atable%20size&label_name%5B%5D=group%3A%3Acode%20review)

#### Performance dashboards

Kibana dashboards grouped by the endpoint/action and sorted by P90 (slowest first):

- [Create::Code Review Controller Actions](https://log.gprd.gitlab.net/app/visualize#/edit/f21d2820-8643-11eb-966b-2361593353f9?_g=(filters%3A!()%2CrefreshInterval%3A(pause%3A!t%2Cvalue%3A0)%2Ctime%3A(from%3Anow-7d%2Cto%3Anow))) (internal only)
- [Create::Code Review: API Endpoints](https://log.gprd.gitlab.net/app/visualize#/edit/89f9a6f0-8644-11eb-a990-d72c312ff8e9?_g=(filters%3A!()%2CrefreshInterval%3A(pause%3A!t%2Cvalue%3A0)%2Ctime%3A(from%3Anow-7d%2Cto%3Anow))) (internal only)
- [Create::Code Review: Sidekiq Workers](https://log.gprd.gitlab.net/goto/b73a4a65e136eeedfa00b404a009e31f) (internal only)

Grafana dashboards:

- [general: Application SLI Violations](https://dashboards.gitlab.net/d/general-application-sli-violations/general3a-application-sli-violations?orgId=1&from=now-1h&to=now&timezone=utc&var-PROMETHEUS_DS=mimir-gitlab-gprd&var-environment=gprd&var-environment-2=gprd&var-stage=main&var-product_stage=$__all&var-stage_group=code_review&var-component=$__all): apdex and error rate per endpoint
- [stage-groups: Code Review: Group dashboard](https://dashboards.gitlab.net/d/stage-groups-code_review/stage-groups-group-dashboard-create-code-review?orgId=1): more specific details about each actions and endpoints

We also have a dashboard specifically for monitoring AI features: [Create: Code Review: AI Features](https://log.gprd.gitlab.net/app/dashboards#/view/f959393c-82c1-4b69-a4d3-2446aab9476c?_g=(refreshInterval%3A(pause%3A!t%2Cvalue%3A60000)%2Ctime%3A(from%3Anow-7d%2Cto%3Anow))) (internal only). This dashboard monitors the performance of code review AI features, specifically tracking P50 (median) duration for both Sidekiq and GraphQL operations.

#### Issue identification process

1. If the 7-day error budget for the past week is red, we create an investigation issue to identify the root cause ([example](https://gitlab.com/gitlab-org/gitlab/-/issues/584137))
2. If we identify an endpoint or worker that contributes significantly to the error budget, we create an issue (if not created already) and label it based on our [severity](/handbook/product-development/how-we-work/issue-triage/#severity) and [priority](/handbook/product-development/how-we-work/issue-triage/#priority) criteria
   - If an issue is already created, check whether the severity/priority needs to be updated
3. Performance issues are surfaced during planning automatically using a dedicated GLQL view, to priorize them accordingly

## Engineering Onboarding

Open an issue using the [Code Review onboarding template for Backend Engineers](https://gitlab.com/gitlab-com/create-stage/code-review-be/-/issues/new?description_template=onboarding) to get started with onboarding.

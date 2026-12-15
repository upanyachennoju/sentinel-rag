---
title: "Co-Create & Community Engineering Team"
description: "Co-Create & Community Engineering Team"
---

## Common Links

|  | |
|-----|-----|
| **GitLab Team Handle** | [`@gitlab-org/developer-relations/contributor-success`](https://gitlab.com/gitlab-org/developer-relations/contributor-success) |
| **Slack Channel** | [`#co-create-and-community-engineering`](https://gitlab.slack.com/archives/C02R0NE6P6C) |
| **Team Boards** | [Contributor flywheel board](https://flywheel-97bd65.gitlab.io/) |
| **Issue Tracker** | [`gitlab-org/developer-relations/contributor-success/team-task`](https://gitlab.com/gitlab-org/developer-relations/contributor-success/team-task/-/issues) |

---

## Sub-pages

|  | |
|-----|-----|
| **Workflows** | [Contributor workflows](/handbook/marketing/developer-relations/engineering/community-contributors-workflows) |
| **Reporting** | [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/) |
| **A Contributor's User Journey** | [User Journey](/handbook/marketing/developer-relations/engineering/user-journey) |
| **Community pairing sessions** | [Community pairing sessions](/handbook/marketing/developer-relations/engineering/community-pairing-sessions) |
| **Innovation Pitch Competition** | [Innovation Pitch Competition](/handbook/marketing/developer-relations/engineering/innovation-pitch-competition) |
| **Showcase Your Contributions** | [Showcase Your Contributions](/handbook/marketing/developer-relations/engineering/showcase-your-contributions) |
| **Observability alert triage** | [How to investigate and close a contributor platform alert](/handbook/marketing/developer-relations/engineering/observability-alert-triage) |
| **How we work** | [Structure, prioritise, and deliver work](/handbook/marketing/developer-relations/engineering/how-we-work/) |

---

## Strategy

The contributor flywheel connects our work across the contributor funnel to customer and product growth.

### Contributor flywheel

```mermaid
block-beta
    columns 4
    space awareness(["Awareness"]):2 space
    space:4
    advocacy(["Advocacy"]) onboardingEnablement(["Onboarding & Enablement"]):2 space
    space:4
    space contributing(["Contributing"]):2 space
    space:4
    customer(["Customer Growth"]):2 product(["Product Growth"]):2

    awareness --> onboardingEnablement
    onboardingEnablement --> contributing
    contributing -.-> advocacy
    advocacy --> awareness
    contributing --> customer
    contributing --> product

    style advocacy color:#ffffff,fill:#9B51E0,stroke:#9B51E0
    style customer fill:transparent,stroke:#9B51E0,stroke-width:2px
    style product fill:transparent,stroke:#9B51E0,stroke-width:2px
```

The funnel describes three main areas of support:

1. [Awareness](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/54): help people discover contribution opportunities.
1. [Onboarding & Enablement](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/56): help people get started, remove friction, and support them through their first contribution.
1. [Contributing](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/57): support ongoing valuable contributions and collaboration.

[Advocacy](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/58) accelerates the flywheel: contributors' events, content, and social posts build awareness.
It can arise throughout the contributor journey.
It is not a required fourth stage.

See [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/#measuring-the-flywheel) for how we distinguish growth outcomes from supporting signals and activity across the flywheel.

## Mission

Co-Create at the speed of imagination.
We lead contributor engagement, support and attract customers who co-create GitLab with us, and improve the contributor experience through technical and process improvements.
This is aligned with GitLab's mission to [**unlock every team to ship trusted software at the speed of imagination**](/handbook/company/mission/) and with the [3-year internal company strategy](https://internal.gitlab.com/handbook/company/three-year-strategy/).

### North Star

Our North Star is to grow the value created with customers and individuals through two outcomes:

- [Customer Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/35): expansion pipeline through co-creation.
- [Product Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/36): valuable contributions.

### FY28 Direction

Our FY28 work connects the funnel stages to these two outcomes.
Numeric ambitions from previous planning require reconfirmation under the updated outcomes.

#### Co-Create: with customers to grow accounts

Turn building together with customers into durable account expansion.

- **Outcome:** [Customer Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/35).
  Attribution (sourced versus influenced pipeline), measurement window, baseline, and target are being defined.

#### Co-create: with individuals to add value to the product

Grow reusable product value delivered by contributors, and deliver it faster.

- **Outcome:** [Product Growth](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/36).
  The definition of value, contribution scope, measure, baseline, and target are under development.
  Contribution volume and SHIP Time provide supporting context, not proof of value.

## Team Responsibilities

These high-level responsibilities support the contributor flywheel and the two growth outcomes.

- Lead contributor engagement and grow valuable community contributions.
- Support and attract customers who co-create GitLab with us.
- Increase the efficiency of the contribution process through technical and process improvements, and reduce SHIP Time.
- Coach, review, and unblock community contributions as a point of escalation to GitLab DRIs.
- Recognize impactful contributors and contributions.
- Build and run the [contributor platform](https://contributors.gitlab.com) and the tooling that drives contributions forward.
- Collaborate with our [Marketing counterparts](/handbook/marketing/developer-relations/), the [Core team](https://about.gitlab.com/community/core-team/), and Product and Engineering.

Operational detail for these responsibilities lives in the [contributor workflows](/handbook/marketing/developer-relations/engineering/community-contributors-workflows) sub-page.

## Definitions

We describe our work as Co-Create (what), Community (who), and Engineering (how):

- Co-Create is what: contributing to GitLab.
- Community is who: the people who engage with us, as individuals or as organisations.
- Engineering is how: we build what is needed to enable the community to Co-Create.

Customers are part of the community.
We therefore split our audience into customers and individuals, not into customers and the community.

- **Community:** everyone who engages with and contributes to GitLab, as individuals or as organisations (customers and partners).
  Customers are part of the community.
  Technically team members are also part of the community, but we generally exclude them by default. We use **wider community** to exclude them explicitly.
- **Customers:** people contributing on behalf of an organisation or customer account (including partners).
  We measure these separately from individuals.
- **Individuals:** people contributing in a personal capacity.
  We measure these separately from customers.
- **Co-Create:** all wider community contributions, including those from customers and individuals.
- **Co-Create engagement:** our connection with a single customer.
  It covers discussing a potential collaboration, an onboarding workshop, and an on-site.
- **Co-Create on-site:** the part of a Co-Create engagement where we send one or more engineers to a customer to fast-boot their contributions.
- **Co-Create program:** the cross-functional initiative organising co-create engagements.
  We no longer have a separate team for this work.
  Whether the work is grouped under a collective term, and whether we keep this one, is still to be decided.

## Co-Create program

The GitLab [Co-Create program](https://about.gitlab.com/community/co-create/) is a cross-functional initiative led by the Co-Create & Community Engineering team, in combination with Product and Engineering.
It covers two paths: with customers to grow accounts, and with individuals to add value to the product.
Co-Create engagements are the guided path for customers and partners. See [Definitions](#definitions).
More GitLab specific instructions can be found in our [cocreate handbook page](/handbook/marketing/developer-relations/programs/cocreate/).

## Team Members

{{< team-by-departments "Co-Create & Community Engineering" >}}

## Contributor platform

Our [contributor platform](https://contributors.gitlab.com) is the central hub for open source contributors to GitLab and community activity.
It consumes contribution data from multiple platforms and is fully documented in the [contributors-gitlab-com project README](https://contributors.gitlab.com/docs/README).

[@leetickett-gitlab](https://gitlab.com/leetickett-gitlab) is the technical and engineering DRI.

## How we work

{{% a "project-management" %}}{{% a "file-an-issue" %}}{{% a "gitlab-orggitlab" %}}{{% a "gitlab-orgdeveloper-relationscontributor-successteam-task" %}}

See [How we work](/handbook/marketing/developer-relations/engineering/how-we-work/) for where to track work, how we organise epics and issues, assess impact and effort, set priorities, and deliver work.

## Reporting

{{% a "okrs" %}}{{% a "performance-indicators" %}}{{% a "unique-wider-community-contributors-per-month" %}}{{% a "community-contributions-and-ship-time" %}}

See [Reporting and measurement](/handbook/marketing/developer-relations/engineering/reporting/) for growth outcomes, supporting signals, reporting categories and ownership, and metric and dashboard references.

## How we plan work

See [assess and prioritise](/handbook/marketing/developer-relations/engineering/how-we-work/#assess-and-prioritise) and [deliver work](/handbook/marketing/developer-relations/engineering/how-we-work/#deliver-work) for planning and workflow.
See [team cadence](/handbook/marketing/developer-relations/engineering/how-we-work/#team-cadence) for our quarterly retrospective and team stand-up.

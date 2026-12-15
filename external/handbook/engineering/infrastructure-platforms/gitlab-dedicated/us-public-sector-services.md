---
title: US Public Sector Services team
description: The Dedicated Public Sector Compliance and Dedicated Public Sector Features teams, which build and operate GitLab Dedicated for Government
---

## Summary

US Public Sector Services (US PubSec) is two functional teams within the [Dedicated Group](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/): **Dedicated Public Sector Compliance** and **Dedicated Public Sector Features**. Together we build and operate [GitLab Dedicated for Government](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/government/) (GDG), the FedRAMP Moderate authorized, single-tenant GitLab Dedicated offering hosted in AWS GovCloud.

Both team charters live on this page because the teams share a manager, a product manager, and working processes.

**We follow the [GitLab Dedicated Group processes](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/) for anything this page does not explicitly call out.** Where this page describes a US PubSec process, it takes precedence for US PubSec work.

| Functional team | Serves | Scope and ownership | Key alignment | Tech Lead |
|---|---|---|---|---|
| **[Dedicated Public Sector Compliance](#dedicated-public-sector-compliance)** | GDG compliance and security needs | GDG controls, compliance and security automation, evidence workflows, FedRAMP/GDG audit and sign-off, release readiness, and GDG-specific Switchboard and operational workflows. | InfraSec, Dedicated Public Sector Features, and other Dedicated teams building for GDG. | {{< member-by-gitlab "ekelly1" >}} |
| **[Dedicated Public Sector Features](#dedicated-public-sector-features)** | GDG customer and feature needs | GDG customer feature intake and delivery, GDG-first adaptations, and shared feature paths with Commercial Features. | Dedicated Commercial Features, and Dedicated Public Sector Compliance when a feature affects controls or release readiness. | {{< member-by-gitlab "jburnitz" >}} |

## Team charters

### Dedicated Public Sector Compliance

#### Mission

Enable GDG to move quickly without compromising compliance by turning public-sector security and compliance requirements into reusable controls, automated evidence, paved paths, and release-readiness workflows.

#### Charter

The team owns GDG-specific compliance and security readiness. This includes FIPS and related hardening, evidence automation, FedRAMP/GDG audit and sign-off coordination for work entering GDG, and GDG-specific Switchboard and operational workflows. We partner early with InfraSec, Dedicated Public Sector Features, and other Dedicated teams so that requirements are part of the design, not a late-stage gate.

- **In scope:** GDG controls; compliance and security automation; evidence and evidence workflows; FedRAMP/GDG audit and sign-off; release readiness; GDG-specific Switchboard and operational workflows.
- **Out of scope:** customer feature delivery where the primary need is product capability rather than compliance, control, or release readiness. Dedicated Public Sector Features owns that work.

#### Team members

| Name | Role |
|---|---|
| {{< member-by-gitlab "mckgl" >}} | Engineering Manager |
| {{< member-by-gitlab "ekelly1" >}} | Senior Site Reliability Engineer, Tech Lead |
| {{< member-by-gitlab "curtmarker" >}} | Senior Site Reliability Engineer |
| {{< member-by-gitlab "sdghbtn-gl" >}} | Site Reliability Engineer |
| Open Role | |

#### Responsibilities

The team takes requirements from:

- Product Management
- InfraSec
- FedRAMP, FIPS, and related public-sector compliance requirements
- Internal GDG operational needs and FedRAMP/GDG audit needs
- Other Dedicated teams that need a GDG compliance or release-readiness path

Artifacts owned:

- GDG-specific Switchboard and operational workflows
- Compliance and security automation, evidence pipelines, and control-oriented checklists
- GDG release-readiness and FedRAMP/GDG audit and sign-off paths
- GDG control artifacts, including container-loader and private-registry paths

#### What success looks like

- GDG requirements are visible early and implemented as repeatable controls and paved paths.
- FedRAMP/GDG evidence, audit, and sign-off work is increasingly automated, which reduces manual effort and release friction.
- Other Dedicated teams can build and operate in GDG with clear compliance expectations and reliable GDG workflows.

We measure this through:

- Time and effort to move work through GDG compliance and release readiness
- Manual compliance steps compared with automated paved-path handling
- Cycle time added by FedRAMP/GDG audit, sign-off, or security review
- Reliability and consistency of GDG-specific controls and operational workflows

### Dedicated Public Sector Features

#### Mission

Deliver GDG customer capabilities in a GDG-first way while reusing common Dedicated and Commercial feature paths as much as possible.

#### Charter

The team owns customer-facing GDG feature intake and delivery, including work that comes from Product Management, customers, RFHs, and roadmap commitments. We stay closely aligned with Dedicated Commercial Features, share implementation paths where practical, and take a GDG-first approach where government needs require it. We coordinate with Dedicated Public Sector Compliance when a feature affects controls, access, vetting, or GDG release readiness.

- **In scope:** GDG customer feature intake and delivery; GDG-first adaptations of Dedicated features; shared feature paths with Commercial Features.
- **Out of scope:** compliance, security, or control work that is not a customer capability. Dedicated Public Sector Compliance owns that work.

#### Team members

| Name | Role |
|---|---|
| {{< member-by-gitlab "mckgl" >}} | Engineering Manager |
| {{< member-by-gitlab "jburnitz" >}} | Senior Site Reliability Engineer, Tech Lead |
| {{< member-by-gitlab "jedge1" >}} | Senior Site Reliability Engineer |
| {{< member-by-gitlab "rowens-gl" >}} | Senior Site Reliability Engineer |

#### Responsibilities

The team takes requirements from:

- Product Management and roadmap priorities
- GDG customers
- RFHs and other customer-driven requests
- Dedicated Commercial Features and other Dedicated teams when a feature path is shared

Artifacts owned:

- GDG-first customer-facing feature work
- Intake and execution paths for GDG customer requests
- Shared feature designs, plans, and implementation paths aligned with Commercial Features
- Bring Your Own Model (BYOM) and related GDG feature delivery

#### What success looks like

- GDG feature requests have a clear intake path, an accountable owner, and a path to customer delivery.
- GDG capabilities reuse shared Dedicated and Commercial feature paths wherever practical, and diverge only where government requirements justify it.
- Compliance and platform constraints are identified early and built into delivery plans, which minimizes rework and customer delay.

We measure this through:

- Time from GDG feature intake to customer-usable delivery
- GDG feature work delivered through shared paths compared with one-off divergence
- Rework caused by late compliance or platform constraints
- Clarity, ownership, and throughput of GDG feature intake and execution

## Shared roles

| Role | Name |
|---|---|
| Engineering Manager | {{< member-by-gitlab "mckgl" >}} |
| Product Manager | {{< member-by-gitlab "dmahalingam1" >}} |
| Design Partner | TBD |
| Technical Writer | TBD |

## Working with us

- We follow a modified [Request For Help (RFH)](/handbook/support/workflows/how-to-get-help/#the-request-for-help-landing-page) process. For customer tenant and FedRAMP-sensitive needs, create an [in-boundary RFH](https://compsecgov.gitlab-dedicated.us/gitlab-dedicated-us-public-sector/customer-support/-/issues/new?issuable_template=request-for-help).
  - [Dedicated RFH issues default to Severity 3](https://gitlab.com/gitlab-com/request-for-help/#responsiveness-guidelines) for first response time (FRT).
  - There is no resolution SLO. Resolution time depends on the need and on SRE availability.
- For general needs that are not customer or tenant specific and not FedRAMP-sensitive, [create an issue](https://gitlab.com/gitlab-com/gl-infra/gitlab-dedicated/team/-/work_items/new?issuable_template=uspubsec_operations) in the GitLab Dedicated team issue tracker with the `group::US PubSec` label.
- You don't need to `@`mention anyone when you create an issue. To get the team's attention, use a team handle from the [GitLab group hierarchy](#gitlab-group-hierarchy).
- For urgent, customer-impacting S1 or S2 incidents, follow [Urgent Availability or Security Events](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/#urgent-availability-or-security-events).
- For questions and discussion, see [Slack channels](#slack-channels).

### Issue trackers

We track our work in two official issue trackers. Additional trackers for specific customers may be owned by field teams (CSMs and SAs), but only these two are the single source of truth for US PubSec Product Management and Engineering.

#### CompSecGov (secure tenant)

**Link:** <https://compsecgov.gitlab-dedicated.us/gitlab-dedicated-us-public-sector/>

**Label:** `group::US PubSec`

| Attribute | Details |
|-----------|---------|
| **Purpose** | Customer-sensitive data and FedRAMP-compliant information |
| **Access** | US PubSec engineering, US PubSec Product Management, Security Compliance, Security, Support, and Public Sector field team members (no customer access) |
| **Access requirement** | [FedRAMP onboarding and Citizen Validation](https://gitlab.com/gitlab-com/gl-security/security-assurance/fedramp/fedramp-certification/-/blob/main/.gitlab/issue_templates/FedRAMP_Onboarding-Current_Employees.md) |
| **Owner** | Engineering / Product Management |
| **Response SLA** | 36 hours (excluding holidays and weekends) to **respond** to account teams on issues and comments. [Incidents and RFHs](#working-with-us) follow their own process. |

Use it for:

- Security-sensitive customer information
- Compliance documentation
- Internal planning with customer-specific details
- RFHs
- Incidents
- Trials
- Customer onboarding
- Self-service access for account teams

#### Dedicated team tracker

**Link:** <https://gitlab.com/gitlab-com/gl-infra/gitlab-dedicated/team/-/issues>

**Label:** `group::US PubSec`

| Attribute | Details |
|-----------|---------|
| **Purpose** | Internal planning and feature development |
| **Access** | GitLab team members only (no customer access). Shared with other Dedicated teams. |
| **Owner** | Product Management / Engineering |

Use it for:

- Sprint planning and roadmaps
- Feature development (using codenames where needed)
- Grand Review items
- Self-service access for account teams
- Feature requests
- Migration planning

### Slack channels

| Channel | Purpose |
|---------|---------|
| [#g_dedicated-us-pubsec](https://gitlab.slack.com/archives/C03R5837WCV) | Public channel for general US PubSec engineering discussion. Use the `@dedicated-uspubsec-team` Slack group to tag the team in any internal channel. |
| `#dedicated-for-gov-field` | Private channel for Dedicated for Government questions. It is private to protect public sector customer information. Members include US PubSec field team members, Dedicated for Government R&D, Security, Compliance, and Support. |
| `#dedicated-for-gov-stable` | Private channel for members of the Dedicated for Government stable working group. |
| [#g_dedicated-team](https://gitlab.slack.com/archives/C025LECQY0M) | Topics for the wider Dedicated Group. |

## How we work

### Meetings

We work synchronously within the team and asynchronously with other teams. The Engineering Manager, engineers, and our partner Product Manager work within a 3-hour time zone overlap. We use that overlap for pairing, design discussions, and unblocking each other quickly. With other teams we work asynchronously in our [issue trackers](#issue-trackers).

Regular calls:

- `Team call` to share information team members need day to day, and to discuss project items that need a synchronous conversation
- 1-1s between each engineer and the Engineering Manager

We create impromptu Zoom meetings as needed. These meetings should be private streamed or recorded[^1] and uploaded to the [GitLab Unfiltered playlist](https://www.youtube.com/playlist?list=PL05JrBw4t0KqC5FfUVPyndvLvTWifWbfB) where compliance allows. Share the outcome of every call in a persistent location such as an issue, since Slack is not persistent.

[^1]: Exceptions to the recording rule are 1-1 calls, discussions about non-project work, cases where participants are not comfortable being recorded, and cases where FedRAMP compliance does not allow recording. Even with these exceptions, record the outcome of project discussions in a persistent location such as the issue tracker.

### GitLab group hierarchy

We use [GitLab groups](https://docs.gitlab.com/ee/user/group/#groups) to organize team members working on US PubSec projects:

1. `@gitlab-dedicated/uspubsec` includes all permanent US PubSec team members, who are added during onboarding. Only mention this group when the information is relevant to the whole team.
1. `@gitlab-dedicated/uspubsec/reviewers` includes everyone who reviews US PubSec changes, including external contractors and team members on borrow. Request reviews from this group, for example with `/assign_reviewer @gitlab-dedicated/uspubsec/reviewers`.
1. `@gitlab-dedicated/uspubsec/maintainers` holds merge rights through [CODEOWNERS approval rules](https://docs.gitlab.com/ee/user/project/codeowners/#code-owners) on projects where compliance requirements restrict who may approve changes. See [Code review](#code-review).

### Code review

We follow the R&D risk-based code review model, adjusted for where the code runs:

- **Code that does not run in the GitLab Dedicated for Government authorization boundary** (for example shared Dedicated tooling, documentation, and internal automation): standard Act 2 tiers. Low-risk changes auto-merge after Duo findings are addressed and checks pass, medium-risk changes need one reviewer, and high-risk changes need a second independent reviewer. Any engineer in the CODEOWNERS eligible set can review.
- **Changes deployed into the authorization boundary:** reviewed under our compliance change management process, which maps change criticality to Act 2 risk tiers and requires a reviewer other than the author. Auto-merge is not used for these changes. Details are in the internal handbook [Change Management](https://internal.gitlab.com/handbook/engineering/infrastructure/platforms/gitlab-dedicated/us-public-sector-services/procedures/change-management/) procedure.

Both follow the R&D review-cycle target: we aim to complete reviews within 24 hours, including for changes inside the authorization boundary.

### Project management

We follow the [Dedicated Group project management process](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/#project-management), including its epic structure and [status updates](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/#status-updates). For US PubSec:

- The [GitLab US Public Sector Services epic](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/876) is the single source of truth for all US PubSec work. Its description holds the current status.
- The [US PubSec issue board](https://gitlab.com/gitlab-com/gl-infra/gitlab-dedicated/team/-/boards/4964764?label_name[]=group%3A%3AUS%20PubSec) shows the issues the team is working on.
- We work kanban style. Engineers self-assign prioritized issues from the board, and we track progress with the Dedicated [workflow labels](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/#workflow-labels).

## Resources

- [GitLab Dedicated for Government](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/government/) product page
- [GitLab US Public Sector Services epic](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/876)
- [CompSecGov US PubSec group](https://compsecgov.gitlab-dedicated.us/gitlab-dedicated-us-public-sector/)
- [GitLab Dedicated team issue tracker](https://gitlab.com/gitlab-com/gl-infra/gitlab-dedicated/team/-/issues)
- [Dedicated Group](/handbook/engineering/infrastructure-platforms/gitlab-dedicated/) handbook page

---
title: Security Platform charter and ways of working
description: >-
  Charter and ways of working for the Security Platform stage, which replaced the
  Software Supply Chain Security sub-department in the FY27 Sec reorg.
---

This page replaces the Software Supply Chain Security (SSCS) sub-department page. The FY27
Sec reorg replaced the SSCS stage with the
[Security Platform stage](/handbook/engineering/development/sec/security-platform/), and
the Compliance group moved to the
[Security Governance stage](/handbook/engineering/development/sec/security-governance/).
The stage page lists the groups, their engineering managers, and their labels. This page
covers the stage's charter and how its teams work.

## Vision

To support GitLab's product vision through alignment with the product direction for our
categories, which is still published under the
[Software Supply Chain Security direction](https://about.gitlab.com/direction/software_supply_chain_security/).

## Security Platform Charter

### Our Mission

Own the platform primitives that every other part of GitLab depends on for identity and
trust: authentication, authorization, abuse prevention, secrets management, and the
software supply chain.

We protect GitLab customers from supply chain attacks while maintaining developer velocity.

### What We Do

Security Platform secures four surfaces:

#### 1. Identity and access

- Authentication: how users, services, and agents prove identity
- Authorization: what an authenticated identity can do
- GATE, the GitLab Adaptive Trust Environment, and the Policy Decision Point
- Groups: [Authentication](/handbook/engineering/development/sec/security-platform/authentication/),
  [Authorization](/handbook/engineering/development/sec/security-platform/authorization/),
  [GATE Core](/handbook/engineering/development/sec/security-platform/gate-core/), and
  [GATE Infra](/handbook/engineering/development/sec/security-platform/gate-infra/)

#### 2. Abuse prevention

- Controls that prevent abuse of the GitLab product
- Group: [Abuse Engineering](/handbook/engineering/development/sec/security-platform/abuse-engineering/)

#### 3. Secrets management

- GitLab Secrets Manager
- Group: [Secrets Manager](/handbook/engineering/development/sec/security-platform/secrets-manager/),
  with an Application team and an OpenBAO team

#### 4. Software supply chain

- SLSA conformance and hardened build pipelines
- The Dependency Firewall product
- Groups: [Build Security](/handbook/engineering/development/sec/security-platform/build-security/)
  and [Dependency Firewall](/handbook/engineering/development/sec/security-platform/dependency-firewall/)

Compliance and policy work is no longer part of this stage. See the
[Security Governance stage](/handbook/engineering/development/sec/security-governance/).

### Our Priorities

We don't keep priorities or a roadmap on this page. Each group's planning issues say what
the group is working on now and next, and the product direction pages say why.

### AI Security: Our Newest Frontier

#### Why AI Security Matters

AI features (GitLab Duo, AI agents, code generation) are fundamentally changing our security model:

- AI agents act on behalf of users - requiring composite identity
- AI generates code and modifies repositories - requiring attribution and auditability
- AI accesses customer data - requiring privacy and compliance controls
- AI crosses organizational boundaries - requiring robust authorization

The challenge: We're securing AI features while simultaneously building the platform capabilities they need. This creates unavoidable dependencies and unplanned work.

### How We Work

#### Agentic Development

Every engineer uses agents to write, test, and improve code, and delegates complete,
longer-running tasks to them. Manual editing is the exception. Engineering managers use
agents to deliver product-code improvements too, and own engineering delivery planning for
their groups. We write issues so they can be handed to an agent from start to finish: a
stated goal, acceptance criteria, and the tests that prove it works.

Groups track team adoption of agentic development alongside throughput, cycle time,
reverts, and incidents. These measure team capacity and flow, not individual quotas.

#### Ownership

Each group owns the services it ships, from the first commit to production. That includes
on-call, which the stage's teams cover through the
[Sec on-call rotation](/handbook/engineering/development/sec/oncall/), and the quality of
what the group ships, including its end-to-end tests.

#### Code Review

We follow the [Code Review Guidelines](/handbook/engineering/workflow/code-review/). Most
of what this stage owns, such as authentication, authorization, and secrets, is high-risk
code. The [Sec Section page](/handbook/engineering/development/sec/) describes how Sec
projects set up code owners and approvals.

#### Resource Allocation Model

- **70%** - Planned work
- **30%** - Unplanned work

Unplanned work is not the exception—it's part of the job. Cross-functional dependencies, urgent customer needs, security issues, and tech debt from re-orgs consume 30% of capacity in typical milestones. We budget for this reality rather than pretending it doesn't exist.

#### Managing Unplanned Work

The 30% unplanned budget includes:

- Cross-functional dependencies (Protocells, Dedicated, DAP, etc.)
- Security incidents and vulnerability fixes
- Customer escalations and support
- Tech debt from re-orgs and domain transfers
- Infrastructure issues requiring urgent attention

#### Visibility & Accountability

**Unplanned Work Log** (updated weekly):

- What unplanned work arrived
- Capacity consumed (eng-weeks)
- What got delayed as a result
- Link to the relevant request

This visibility creates accountability and helps justify pushback on future requests.

## Groups

The [Security Platform stage page](/handbook/engineering/development/sec/security-platform/#teams)
is the single list of groups, engineering managers, tech leads, and labels:

- [Authentication](/handbook/engineering/development/sec/security-platform/authentication/)
- [GATE Infra](/handbook/engineering/development/sec/security-platform/gate-infra/)
- [GATE Core](/handbook/engineering/development/sec/security-platform/gate-core/)
- [Authorization](/handbook/engineering/development/sec/security-platform/authorization/)
- [Abuse Engineering](/handbook/engineering/development/sec/security-platform/abuse-engineering/), formerly Anti-Abuse
- [Build Security](/handbook/engineering/development/sec/security-platform/build-security/)
- [Dependency Firewall](/handbook/engineering/development/sec/security-platform/dependency-firewall/), formerly Dynamic Analysis
- [Secrets Manager](/handbook/engineering/development/sec/security-platform/secrets-manager/), formerly Pipeline Security

[Compliance](/handbook/engineering/development/sec/security-governance/compliance/) was
part of SSCS and is now in the Security Governance stage.

### Product Documentation Links

- [Authentication and Authorization](https://docs.gitlab.com/administration/auth/)
- [Security glossary](https://docs.gitlab.com/ee/user/application_security/terminology/)
- [Pipeline Security](https://docs.gitlab.com/ee/ci/pipelines/pipeline_security.html)

## All Team Members

Group membership is sourced from Workday and published on the
[product categories page](/handbook/product/categories/#sec-section).

## Stable Counterparts

The following members of other functional teams are our stable counterparts:

{{% engineering/stable-counterparts role="Software Supply Chain Security" other-manager-roles="Engineering Manager(.*)Software Supply Chain Security:(.*)|Director of Engineering(.*)Software Supply Chain Security" %}}

## Security Platform staff meeting

The Security Platform stage engineering leaders meet weekly to discuss stage and group topics. This meeting is open to all team members and is published on the stage calendar.

Meetings have an agenda and are async-first, where the aim is to resolve discussions async and leave time in the meeting to deep dive into topics that require more discussion.

We use the [sub-department board](https://gitlab.com/gitlab-com/software_supply_chain_security-sub-department/-/boards/4833026) to better organize our discussions. The project and the board still carry the Software Supply Chain Security name.

### Weekly updates

The Security Platform development teams provide [weekly status updates](https://gitlab.com/groups/gitlab-com/-/epics/2126) using an issue template and CI scheduled job.
As priorities change, engineering managers update the [template](https://gitlab.com/gitlab-com/software_supply_chain_security-sub-department/-/blob/main/.gitlab/issue_templates/sscs_stage_weekly_update.md) to include areas of interest such as priorities, opportunities, risks, and security and availability concerns. The updates are GitLab internal.

### Quarterly review updates

Every quarter, the engineering manager for each group in the Security Platform stage prepares the quarterly review update using the issue template and records approximately 5 minutes to summarize the last quarter from the engineering perspective and present a high-level plan for the group for the next one to respond to quarterly Product strategy and explain our goals for next quarter.

We aim to foster collaboration and communication between engineering managers in the stage, align groups on product priorities for the next quarter, and celebrate our successes together.

The quarterly review update template is in the [sub-department project](https://gitlab.com/gitlab-com/software_supply_chain_security-sub-department/-/blob/main/.gitlab/issue_templates/sscs_stage_quarterly_review.md).

### PTO

We follow the [Engineering process for taking time off](/handbook/engineering/#taking-time-off) and [GitLab team members Guide to Time Off](/handbook/people-group/time-off-and-absence/time-off-types/).

#### Engineering Leadership - PTO or unavailable

Team members should contact any Security Platform Engineering Manager by mentioning in `#sd_sscs_engineering` or `#sscs-development-people-leaders` if they need management support for a problem that arises, such as a production incident or feature change lock, when their direct manager is not available. The Security Platform manager can provide guidance and coordination to ensure that the team member receives the appropriate help. These channels still carry the SSCS name; the renames are tracked in [Sec reorg issue 2](https://gitlab.com/gitlab-org/software-supply-chain-security/reorg-act2-2026-06/-/issues/2).

Some people management tasks, including [Workday](https://theloop.gitlab.com/site/4455aa7f-24d9-41f2-b940-467b54962e4d/page/0fa19bf4-fd6a-41b9-9316-c2dcf3add854) and [Navan Expense](/handbook/business-technology/enterprise-applications/guides/navan-expense-guide), may require for escalation or delegation.

## Skills

Because we have a wide range of domains to cover, it requires a lot of different expertise and skills:

| Technology skills | Areas of interest    |
|-------------------|----------------------|
| Ruby on Rails     | Backend development  |
| Go                | Backend development  |
| Vue, Vuex         | Frontend development |
| GraphQL           | *Various*            |
| SQL (PostgreSQL)  | *Various*            |
| Docker/Kubernetes | Threat Detection     |
| [New Auth Claude Expert](https://claude.ai/project/019a0ff4-0efe-7373-af96-82a23aaac734) | New Auth Design |

## Everyone can contribute

At GitLab our goal is that everyone can contribute. This applies to GitLab team members and the wider community through community contributions. We welcome contributions to any and all features, but recognize that first time contributors may prefer to start with smaller features. To support this we maintain a list of `quick wins` that may be more suitable for first time contributors, and contributors new to the domains in Security Platform.

If the contributor needs an EE license, we can point towards the [Contributing to the GitLab Enterprise Edition (EE)](/handbook/marketing/developer-relations/engineering/community-contributors-workflows/#contributing-to-the-gitlab-enterprise-edition-ee) section on the Community contributors workflows page.

## Testing

Each group owns the quality of what it ships, including its end-to-end tests. Engineers write tests at the appropriate level, review feature coverage, and add specs or E2E tests as needed. The intent of [shifting left and testing at the right level](https://docs.gitlab.com/ee/development/testing_guide/testing_levels.html#how-to-test-at-the-correct-level) is that teams are responsible for testing and quality end-to-end.

During the planning phase of a milestone, the EM for each group creates a new issue for any major new features using the template in this [epic](https://gitlab.com/groups/gitlab-org/quality/quality-engineering/-/epics/70). For guidance on testing strategy and tooling, reach out to the [Developer Experience](/handbook/engineering/infrastructure-platforms/developer-experience/) team by creating an [RFH](/handbook/engineering/infrastructure-platforms/developer-experience/#request-for-help-process).

## Links and resources

{{% include "includes/engineering/software_supply_chain_security-shared-links.md" %}}

### AI and Learning Resources

- [New Auth Expert Claude Project](https://claude.ai/project/019a0ff4-0efe-7373-af96-82a23aaac734) - AI expert for getting answers and information about the New Auth and Code Purple initiative, design, and progress
  - **Note:** Access to this project requires organizational Claude access. Team members need to be part of the GitLab organization in Claude to access this project.

#### Example Prompts for New Auth Expert

**Architecture & Design**

- "What is the GATE architecture and its L0/L1/L2 layers?"
- "Explain the difference between TS (Topology Service) and IAM services"
- "What are the key architectural decisions made for Code Purple?"
- "Show me the 3-level architecture design"

**Timeline & Deliverables**

- "What's the delivery timeline for Code Yellow vs Code Purple?"
- "What are the Q2/Q3 FY27 deliverables?"
- "When will GATE be in production?"
- "What's the roadmap for token consolidation?"

**Token & Permissions**

- "What's the plan for granular Personal Access Token (PAT) permissions?"
- "How will OAuth token permissions work?"
- "Explain Workload Identity Federation timeline"
- "What are the requirements for CI/CD job tokens?"

**Implementation Status**

- "What POCs are currently in progress?"
- "Which features are in scope vs out of scope for Code Purple?"
- "What are the current blockers?"
- "Show me the latest weekly status notes"

**Dependencies & Infrastructure**

- "What infrastructure dependencies exist for GATE deployment?"
- "How does this relate to the Cells architecture?"
- "What database operations are needed?"
- "What's required for self-managed vs GitLab.com deployment?"

**Service Accounts & Machine Identity**

- "How are service accounts being consolidated?"
- "What's the plan for machine identities?"
- "When will service accounts be available on Free tier?"

**Specific Issues & Epics**

- "Find GitLab issues related to granular PAT permissions"
- "What epics are tracking Code Purple delivery?"
- "Show me recent discussions about token scopes"

**Quick Status Checks**

- "What's the latest Code Purple status?"
- "Are there any blockers this week?"
- "What was decided in the most recent sync meeting?"

### Technical Documentation Links

- [End-to-end tests](https://gitlab.com/gitlab-org/gitlab/-/tree/master/qa/qa/specs/features/ee/browser_ui/10_govern)

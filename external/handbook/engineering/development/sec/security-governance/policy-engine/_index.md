---
title: Policy Engine Group
description: >-
  The Policy Engine group owns the evaluation core: how a policy's rules run
  against an input and return a decision.
---

## Mission

Own the evaluation core: how a policy's rules run against an input and return a decision.
That covers the OPA and Rego integration, the evaluation language choice, evaluation
performance at agentic scale, and the sandbox boundaries that keep evaluation pure and
fast.

## Team

| Role | Person |
| --- | --- |
| Engineering Manager | Alan Paruszewski (`@alan`) |
| Tech Lead | Martin Cavoj (`@mcavoj`) |

Current membership is sourced from Workday and published on the
[product categories page](/handbook/product/categories/#sec-section).

## Areas

- OPA and Rego integration, and the choice of evaluation language.
- Evaluation performance at agentic scale.
- Sandbox boundaries that keep evaluation pure and fast.
- Policy storage and distribution through the Policy Platform (Policy Store) service.
- The `glaz-govern` crate in [GLAZ](https://gitlab.com/gitlab-org/auth/glaz/-/tree/main/crates/glaz-govern),
  the GitLab Authorization Subsystem.

## Working agreements

- Team members work in EMEA and AMER time zones.
- We hold one synchronous meeting a week: a joint sync with
  [Policy Management](/handbook/engineering/development/sec/security-governance/policy-management/)
  on Wednesdays, at a time that works for both EMEA and AMER.
- Everything else is async, in issues, merge requests and Slack.

## How we work

- **Service ownership:** we own the Policy Platform (Policy Store) service and `glaz-govern`
  from first commit to production, including their reliability and error budgets.
  Evaluation code that still lives in the Rails monolith is ours too.
- **On-call:** team members take part in the
  [Sec Tier 2 on-call rotation](/handbook/engineering/development/sec/oncall/).
- **Code review:** review effort matches the risk of the change, and we aim to complete reviews within 24 hours:
  - Low risk: merges once Duo findings are addressed and required checks are green. No human review.
  - Medium risk: one human reviewer, who can be the engineer who steered the agent.
  - High risk (database schema, authentication and authorization, billing, secrets, customer data, public API contracts): a second, independent reviewer.
- **Agentic development:** engineers use agents to write, test and improve code, and hand
  complete, longer-running tasks to agents.
- **Planning:** the Engineering Manager owns planning and delivery. We follow the
  [Policy Management planning process](/handbook/engineering/development/sec/security-governance/policy-management/planning/).

## Labels

| Scope | Label |
| --- | --- |
| Stage | `devops::security governance` |
| Group | `group::policy engine` |

## Slack

The group Slack channel rename is in progress, tracked in
[Sec reorg issue 2](https://gitlab.com/gitlab-org/software-supply-chain-security/reorg-act2-2026-06/-/issues/2).

## History

This group was created in the FY27 Sec reorg as a split of the former Security Policies
group. The `group::security policies` label history moved to
[Policy Management](/handbook/engineering/development/sec/security-governance/policy-management/),
whose charter maps more closely onto the historical scope. Policy Engine work items are
retagged after the cutover.

---
title: Security Controls Group
description: >-
  The Security Controls group owns enablement and product-led growth for GitLab
  security features.
---

## Mission

Own enablement and product-led growth for GitLab security features, including the security
inventory, security attributes and project classification, configuration profiles, and the
agentic enablement workflows built on top of them.

## Team

| Role | Person |
| --- | --- |
| Engineering Manager | Alan Paruszewski (`@alan`) |
| Tech Lead | Gal Katz (`@gkatz1`) |

Current membership is sourced from Workday and published on the
[product categories page](/handbook/product/categories/#sec-section).

## Areas

- Security inventory.
- Security attributes and project classification.
- [Security configuration profiles](https://docs.gitlab.com/user/application_security/configuration/security_configuration_profiles/),
  including automated triage and remediation profiles.
- Agentic enablement workflows built on these features.

## Working agreements

- Team members work in EMEA and AMER time zones.
- We hold one synchronous meeting a week, on Tuesdays, at a time that works for both EMEA and AMER.
- Everything else is async, in issues, merge requests and Slack.

## How we work

- **Service ownership:** our features live in the Rails monolith, and we have no standalone
  service yet. We own our features from first commit to production, including their reliability.
- **On-call:** team members take part in the
  [Sec Tier 2 on-call rotation](/handbook/engineering/development/sec/oncall/).
- **Code review:** review effort matches the risk of the change, and we aim to complete reviews within 24 hours:
  - Low risk: merges once Duo findings are addressed and required checks are green. No human review.
  - Medium risk: one human reviewer, who can be the engineer who steered the agent.
  - High risk (database schema, authentication and authorization, billing, secrets, customer data, public API contracts): a second, independent reviewer.
- **Agentic development:** engineers use agents to write, test and improve code, and hand
  complete, longer-running tasks to agents.
- **Planning:** the Engineering Manager owns planning and delivery.

## Labels

| Scope | Label |
| --- | --- |
| Stage | `devops::security governance` |
| Group | `group::security controls` |

## Slack

The group Slack channel rename is in progress, tracked in
[Sec reorg issue 2](https://gitlab.com/gitlab-org/software-supply-chain-security/reorg-act2-2026-06/-/issues/2).

## History

This group was renamed from Security Platform Management in the FY27 Sec reorg. The
`group::security platform management` label was renamed to `group::security controls`,
so the label ID and all attached issues and merge requests carried over and metric
history is preserved.

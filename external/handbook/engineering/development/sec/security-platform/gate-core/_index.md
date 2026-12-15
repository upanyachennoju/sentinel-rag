---
title: GATE Core Group
description: >-
  The GATE Core group owns the GATE layers, authentication flows, authorization
  policies, and the Policy Decision Point.
---

## Mission

Own the GATE layers: authentication flows, authorization policies, and the Policy Decision
Point that evaluates them.

## Team

| Role | Person |
| --- | --- |
| Engineering Manager | Mike Eddington (`@mikeeddington`) |
| Tech Lead | Shilpa Kundapur (`@skundapur`) |

Current membership is sourced from Workday and published on the
[product categories page](/handbook/product/categories/#sec-section).

## How we work

### Time zones and sync

The engineering manager, engineers, and partner product manager and designer work within
about three hours of each other's time zones, so the team can plan, pair, and decide
synchronously. We work asynchronously with other teams, and keep decisions and context
written down in issues and on this page so people and agents can pick them up.

### Services we own

The group owns the services below in production, from first commit through deployment,
monitoring, and on-call.

- The Policy Decision Point.
- The IAM repository and the OAuth Rails code.

### On-call

The group carries on-call for the services it owns. Until a group rotation is
in place, the group takes part in the
[Sec on-call rotation](/handbook/engineering/development/sec/oncall/).

### Code review

We follow the engineering-wide risk-based code review process: low-risk changes merge once
automated checks and Duo review findings are addressed, medium-risk changes need one
reviewer, and high-risk changes, which include authentication, authorization, and secrets,
need a second independent reviewer.

## Labels

| Scope | Label |
| --- | --- |
| Stage | `devops::security platform` |
| Group | `group::gate core` |

## Slack

The group Slack channel rename is in progress, tracked in
[Sec reorg issue 2](https://gitlab.com/gitlab-org/software-supply-chain-security/reorg-act2-2026-06/-/issues/2).

## History

This group was created in the FY27 Sec reorg. It covers changes in the IAM repository and
the OAuth Rails code, and draws people from both Authentication and Authorization. It
deliberately does not inherit Authorization label history, so its metrics start at the
reorg cutover.

Contributions from the group are welcome, see
[how to update the handbook](/handbook/about/).

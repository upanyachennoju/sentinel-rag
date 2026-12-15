---
title: GATE Infra Group
description: >-
  The GATE Infra group builds and operates the GitLab Adaptive Trust Environment
  infrastructure and Cloud Connector v2.
---

## Mission

Build, operate, and migrate GitLab onto GATE, the GitLab Adaptive Trust Environment, and
deliver Cloud Connector v2.

## Team

| Role | Person |
| --- | --- |
| Engineering Manager | Mike Eddington (`@mikeeddington`) |
| Tech Lead | Matthias Käppler (`@mkaeppler`) |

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

- GATE, the GitLab Adaptive Trust Environment infrastructure.
- Cloud Connector v2.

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
| Group | `group::gate infra` |

## Slack

The group Slack channel rename is in progress, tracked in
[Sec reorg issue 2](https://gitlab.com/gitlab-org/software-supply-chain-security/reorg-act2-2026-06/-/issues/2).

## History

This group was created in the FY27 Sec reorg as a split of the former Authentication
group. The `group::authentication` label history stayed with
[Authentication](/handbook/engineering/development/sec/security-platform/authentication/);
work for GATE Infra starts at the reorg cutover.

Contributions from the group are welcome, see
[how to update the handbook](/handbook/about/).

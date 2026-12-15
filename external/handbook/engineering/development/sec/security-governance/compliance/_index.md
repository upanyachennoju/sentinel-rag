---
title: "Compliance Group"
description: "The Compliance group gives organizations visibility into their compliance posture in GitLab and tools to identify non-compliant activity and enforce compliance requirements."
---

## Mission

The Compliance group's mission is to provide visibility into an organizations compliance posture within GitLab and provide tools for organization's to identify non-compliant activities and scope enforcement of compliance requirements.

## Areas

1. Audit events: event streaming and data retention.
1. Compliance frameworks, requirements and controls.
1. Compliance reporting and violations.

## What we work on

- Our high-level goals are in the Mission and Areas above.
- From those goals we filter down to a prioritised list of epics, labelled `group::compliance`. Each epic carries a `roadmap::` label that shows when we plan to work on it. See the [`roadmap::now` epics](https://gitlab.com/groups/gitlab-org/-/epics?label_name%5B%5D=group%3A%3Acompliance&label_name%5B%5D=roadmap%3A%3Anow).
- We use this list when planning each milestone, which we do together with the AI Governance and AI Control Plane groups (see Planning below).

## Working agreements

- Our engineers are in India, Germany and Wales, so the group spans APAC and EMEA time zones.
- The group owns the services it builds and is accountable for their reliability, within
  the Act 2 default that new features ship as modular services owned by a single team.
  The group manages its own error budgets.

{{% include "includes/engineering/security-governance-compliance-ai-ways-of-working.md" %}}

## Group Members

The following people are permanent members of the group:

{{< engineering/stable-counterparts role="Software Supply Chain Security.+Compliance" >}}

## Labels

| Scope | Label |
| --- | --- |
| Stage | `devops::security governance` |
| Group | `group::compliance` |

## Links and resources {#links}

- GitLab
  - [gitlab-org/software-supply-chain-security/compliance](https://gitlab.com/gitlab-org/software-supply-chain-security/compliance)
  - [General issues and discussions](https://gitlab.com/gitlab-org/software-supply-chain-security/compliance/general/-/issues)
  - [Planning epic](https://gitlab.com/groups/gitlab-org/software-supply-chain-security/compliance/-/epics/2)
  - [Engineering issues and discussions](https://gitlab.com/gitlab-org/software-supply-chain-security/compliance/engineering)
  - Compliance alias: `@gitlab-org/software-supply-chain-security/compliance`
  - Compliance engineering alias: `@gitlab-org/software-supply-chain-security/compliance/engineering`
  - [Milestone retrospectives](https://gitlab.com/gl-retrospectives/govern/compliance/-/issues)
  - Issue boards
    - [Build board](https://gitlab.com/groups/gitlab-org/-/boards/1305010)
    - [Planning board](https://gitlab.com/groups/gitlab-org/-/boards/4657720)
- Our Slack channels
  - Compliance [#sec-compliance](https://gitlab.slack.com/archives/CN7C8029H)
  - Daily standups and shared team channel [#sec-comply-govern-control-team](https://gitlab.slack.com/archives/C0BANSQARCP)
  - Group related alerts [#sec-compliance-alerts](https://gitlab.slack.com/archives/C05GEBG97V3)
  - Team channel [#sec-compliance_team](https://gitlab.slack.com/archives/C013E163FD0)
  - Group alias: `@sec_compliance_governance_control`

- Group playlists on GitLab Unfiltered channel
  - [Product](https://www.youtube.com/playlist?list=PL05JrBw4t0KqWds1BN41IJxLd1AvpZxGu)
  - [Meetings](https://www.youtube.com/playlist?list=PL05JrBw4t0Kq7_yBKIYHi8qvCWeU0Q3yH)

{{% include "includes/engineering/software_supply_chain_security-shared-links.md" %}}

## History

AI-specific governance work moved to the
[AI Governance group](/handbook/engineering/development/sec/security-governance/ai-governance/)
in the FY27 Sec reorg. The `group::compliance` label history stays with Compliance.

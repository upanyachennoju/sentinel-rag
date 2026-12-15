---
title: Dependency Firewall Group
description: >-
  The Dependency Firewall group owns the user experience for software supply
  chain security and the Dependency Firewall product.
---

The Dependency Firewall group owns the user experience for software supply chain security
and builds the Dependency Firewall product.

## What we own

The group owns the Dependency Firewall and the product capabilities that support it. This page
covers team context. For customer-facing setup and usage, use the product documentation.

- Product documentation: [Dependency Firewall](https://docs.gitlab.com/user/application_security/dependency_firewall/)
- Internal architecture and design: [Dependency Firewall architecture](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/dependency_firewall)

## Product overview

The Dependency Firewall checks package requests against the Dependency Firewall policies
that apply to a project. Users run supported package-manager commands through the firewall with the
GitLab CLI (`glab df`). The Dependency Firewall dashboard and audit events show the decisions
the firewall made.

The [user documentation](https://docs.gitlab.com/user/application_security/dependency_firewall/)
covers setup, supported package managers, policy behavior, and troubleshooting. Keep detailed
customer instructions there instead of copying them to this page.

## Current scope and rollout

- Current capabilities and supported package managers: see the
  [user documentation](https://docs.gitlab.com/user/application_security/dependency_firewall/).
- Current priority: [Dependency Firewall GA](https://gitlab.com/groups/gitlab-org/-/work_items/22126).
  The work item is the source of truth for GA scope, status, and decisions.
- Feature flag: the `dependency_firewall_access` flag controls access to the Dependency Firewall.

## Dashboards

- [Dependency Firewall error budget dashboard](https://dashboards.gitlab.net/d/stage-groups-detail-dependency_firewall/)
- [Engineering error budgets](/handbook/engineering/error-budgets/): how stage group budgets
  are calculated and investigated

## Request for Help

Support engineers raise Request for Help (RFH) issues when they need engineering help to
resolve a customer ticket. RFH issues for this group have the `Help group::dependency firewall` label.

- [Open Dependency Firewall RFH issues](https://gitlab.com/gitlab-com/request-for-help/-/work_items?sort=created_date&state=opened&label_name%5B%5D=Help+group::dependency+firewall)
- [Create an RFH issue with the Dependency Firewall template](https://gitlab.com/gitlab-com/request-for-help/-/issues/new?issuable_template=SupportRequestTemplate-Dependency-Firewall)
- [Request for Help process](/handbook/support/workflows/how-to-get-help/)

## How we work

- Planning and prioritization: [Dependency Firewall GA](https://gitlab.com/groups/gitlab-org/-/work_items/22126)
- Request for Help and support intake: see [Request for Help](#request-for-help)
- Team communication: [#g_sscs-dependency-firewall](https://gitlab.slack.com/archives/C0AABH72B5L) on Slack

## Team

The [Dependency Firewall group on the product categories page](/handbook/product/categories/#dependency-firewall-group)
lists the group's product manager, product designer, engineering manager, and engineers.

## Labels

| Scope | Label |
| --- | --- |
| Stage | `devops::security platform` |
| Group | `group::dependency firewall` |

## History

This group was renamed from Dynamic Analysis in the FY27 Sec reorg, and its charter moved
from DAST and fuzzing to software supply chain security. The `group::dynamic analysis`
label was renamed to `group::dependency firewall`, so the label ID and all attached issues
and merge requests carried over and metric history is preserved.

The previous charter's pages are kept here for reference:

1. [Dynamic Analysis](dynamic-analysis/)
1. [API Security](api-security/)

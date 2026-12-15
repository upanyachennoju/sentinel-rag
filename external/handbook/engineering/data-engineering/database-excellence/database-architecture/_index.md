---
title: "Database Architecture Team"
description: "The Database Architecture team helps GitLab engineering teams build sustainably with data through retention and placement frameworks that keep growth in check and a database review process that scales with the codebase."
---

The Database Architecture team is the result of a split of the [Database Frameworks Team](/handbook/engineering/data-engineering/database-excellence/database-frameworks/).

## Mission

Help GitLab's teams build sustainably with data, so the databases grow with the product instead of ahead of it. We do that with retention and placement frameworks that keep growth in check, and a database review process that scales with the codebase rather than with a small tier of reviewers.

## Scope

The Database Architecture team is responsible for:

* **Data placement frameworks** — Providing decision frameworks and guidance that help teams choose the right datastore for their needs across PostgreSQL, Redis, OpenSearch, ClickHouse, Object Storage, and other application datastores, including the data of [modular services](/handbook/engineering/development/principles/#build-new-features-as-modular-services).
* **Data growth controls** — Building frameworks and tooling that help teams manage data growth proactively, including retention policies, lifecycle management, and strategies for keeping database size sustainable over time.
* **Database review standards** — Owning the standards and tooling for database review under [risk-based review](/handbook/engineering/workflow/code-review/#risk-based-review). Database schema changes and migrations are high risk and need a second, independent human reviewer. We keep that review reliable and fast, support database reviewers and maintainers, and build the automated checks that let lower-risk database changes merge without waiting on a specialist. All three Database Excellence teams participate in reviews.

## Team

The team is composed primarily of backend engineers, with reliability engineers to help achieve its infrastructure and operational goals. Regardless of role, all team members share stage-level responsibilities including database reviews, oncall rotations, and operational needs alongside the other Database Excellence teams.

{{< group-by-slugs alexander-sosna amritasinha l.rosa mattkasa maximeorefice panoskanell praba.m7n vporalla >}}

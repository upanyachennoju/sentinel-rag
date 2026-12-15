---
title: "Design System Review Process"
description: "The roles of reviewer and maintainer in approving and merging merge requests in projects related to the Pajamas Design System."
---

## Overview

The Pajamas Design System lives in one repository, [`design.gitlab.com`](https://gitlab.com/gitlab-org/gitlab-services/design.gitlab.com). It contains:

1. The Pajamas guidance, in `contents/`.
1. GitLab UI, the Vue component library, in `packages/gitlab-ui/`. Design tokens live in `packages/gitlab-ui/src/tokens/`.
1. GitLab SVGs, the icons and illustrations, in `packages/gitlab-svgs/`.

This page describes how [risk-based review](#risk-based-review) applies to Pajamas, and the roles of [reviewer](#reviewer) and [maintainer](#maintainer) in approving and merging your (or a community member's) merge request (MR). For Figma files, see [Figma file reviews](#figma-file-reviews).

## Risk-based review

We use risk-based review. The review an MR needs depends on its risk tier:

| Tier | What it covers | Review |
|---|---|---|
| Low | Bug fixes, regression fixes, typos, broken links, docs and example corrections, test and snapshot updates for those fixes, and routine dependency updates. | Merges automatically once GitLab Duo review findings are addressed and all required automated checks pass. |
| Medium | Anything new: tokens, components, variants, icons, illustrations, patterns, and guidance. Also intended changes or enhancements to existing behavior, visuals, or guidance. | One reviewer: the code owner for the changed path. |
| High | Breaking changes for consumers: removing or renaming tokens, icons, or illustrations, and breaking component APIs (props, slots, or events). Also changes to `CODEOWNERS`. | A second, independent reviewer who is a maintainer. |

The MR author sets the tier. When in doubt, choose the higher tier. Changes in SOX compliance scope keep their required approvals.

## Reviewer

The reviewer for a medium-risk MR is the code owner for the path it changes, as listed in the repository's [`CODEOWNERS`](https://gitlab.com/gitlab-org/gitlab-services/design.gitlab.com/-/blob/main/.gitlab/CODEOWNERS) file. For example, Design System maintainers own design tokens and core components, Product Designers own UX patterns and extended components, and the data visualization group owns charts and dashboards.

All GitLab Product Designers can (and are encouraged to) perform design and code reviews on MRs that impact Pajamas. This includes contributions from [GitLab Team Members](/handbook/communication/top-misused-terms/) and the wider GitLab community.

To perform a review, follow:

- Our general [Code Review guidelines](https://docs.gitlab.com/development/code_review/).
- Our general [MR review guidelines for Product Designers](/handbook/upstream-studios/product-design/workflow/mr-reviews/).
- The [contribution guidelines for Pajamas](https://gitlab.com/gitlab-org/gitlab-services/design.gitlab.com/-/blob/main/CONTRIBUTING.md).

Focus your review on what automated checks can't cover: interaction design, accessibility, visual design, content, and how the change affects the product areas that use the component. Use the [Pajamas UX maintainer review checklist](https://gitlab.com/gitlab-org/gitlab-services/design.gitlab.com/-/blob/main/doc/maintainer-checklist.md) as a guide, and respond according to our [review-response Service-level Objective (SLO)](/handbook/engineering/workflow/code-review/#review-response-slo).

Product Designers are builders in Pajamas, not only reviewers, so much of your design system work is MRs you author (see [Build and ship](/handbook/upstream-studios/product-design/workflow/#build-and-ship)).

## Maintainer

Maintainers know the GitLab product, design guidelines, and code base very well. Maintainers don't approve every change. They:

- Review high-risk changes.
- Own the risk tier definitions and the `CODEOWNERS` file.
- Keep the automated checks strong enough for low-risk changes to merge on their own, including visual regression, accessibility, and test coverage.
- Mentor contributors.

Read more about what makes great maintainers in the [Engineering Review Workflow](/handbook/engineering/workflow/code-review/#maintainer).

## Figma file reviews

Components are built in production code. Designers on the Design System team maintain the [Pajamas UI Kit](https://design.gitlab.com/get-started/uik-file-structure) Figma files as a supporting reference. Figma files do not use the review process described on this page. All other Figma reviews are handled per team, and sometimes per designer, through each team's Figma organization settings.

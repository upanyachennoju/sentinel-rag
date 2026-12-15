---
title: Preview Merge Request Changes
description: "How to preview merge request (MR) changes, to review, test, or even contribute them."
---

## Overview

This page shows different ways to preview merge request (MRs) changes.
For the full review process, see [Product Designer MR Reviews](/handbook/upstream-studios/product-design/workflow/mr-reviews).

## Preview options

You can preview MR changes for the app, documentation, Pajamas, or company handbook using these methods:

- **GitLab Development Kit (GDK)** ([Get started](#gdk) and [Help](#help)): Run GitLab on your local machine. Requires technical knowledge and can break during updates.
- **Review Apps** ([Get started](#review-apps)): Unique links created for each MR. Great for documentation but limited for GitLab instances ([improvements planned](https://gitlab.com/groups/gitlab-org/-/epics/6660)).
- **Sync with author**: Although we have a bias towards asynchronous communication, sometimes a quick call with the MR author is the most efficient approach.

{{% details summary="Comparison table" %}}

| | GDK (local) | Review App | Sync with author |
|------|------|------|------|
| First start* | 🐢 Very slow (30+ min) | GitLab (>30 min)<br>Docs (>20 min)<br>Pajamas (~10 min)<br>Handbook (~10 min)| 🏃‍♀️ Fast (few mins) |
| Restarts | 🤷 Depends on your machine | 🚀 Very fast (secs) | 🏃‍♀️ Fast (few mins) |
| Make changes | ✅ | ❌ | ✅ |
| Preview/test | ✅ | ✅ | ✅ |
| Save state<sup>§</sup> | ✅ | ✅ | N/A |
| Toggle feature flags | ✅ | ✅ | ✅ |
| Test data for GitLab instances | ✅ | ✅ | N/A |

{{% /details %}}

### Contributing

Product Designers ship production merge requests, ramping up to at least five a month (see Build and ship on the [Product Design workflow](/handbook/upstream-studios/product-design/workflow/) page), often using coding agents to write and test changes. A local environment is what makes this possible. Using GitLab in a live environment and contributing directly helps build:

- Empathy for user workflows.
- Understanding of the product.
- Skills to ship improvements directly, from UI copy and component migration to evolving validated prototypes into production features.

### GDK

- [One-line installation](https://gitlab-org.gitlab.io/gitlab-development-kit/#one-line-installation)
- [📺 Review MRs with GDK](https://www.youtube.com/watch?v=M7b19Dq-1tw&list=PL05JrBw4t0KqrLsB8wlEhl2F9hXZlMmNR&index=11)
- [Browse your dev server](https://gitlab-org.gitlab.io/gitlab-development-kit/howto/browse/)
- [GDK commands](https://gitlab-org.gitlab.io/gitlab-development-kit/gdk_commands/) (start, stop, update, etc.)
- [Preview/change GitLab](https://gitlab-org.gitlab.io/gitlab-development-kit/howto/preview_gitlab_changes/)
- [Preview/change docs](https://gitlab-org.gitlab.io/gitlab-development-kit/howto/gitlab_docs/)
- [Apply GitLab paid license](https://gitlab-org.gitlab.io/gitlab-development-kit/index/#use-gitlab-enterprise-features)
- [Toggle feature flags](https://gitlab-org.gitlab.io/gitlab-development-kit/howto/preview_gitlab_changes/#enable-or-disable-gitlab-feature-flags)
- [More how-to topics for GDK](https://gitlab-org.gitlab.io/gitlab-development-kit/howto/)

### Review Apps

- [Use Review Apps in MRs](https://docs.gitlab.com/ci/review_apps/#how-review-apps-work)
- [Log into Review Apps](https://docs.gitlab.com/development/testing_guide/review_apps/#log-into-my-review-app)
- [Prevent auto-stopping](https://docs.gitlab.com/development/testing_guide/review_apps/#auto-stopping-of-review-apps)
- [📺 Toggle feature flags](https://www.youtube.com/watch?v=VBo667LiwBQ). You can enable feature flags using tools like `curl` or [Postman](https://www.postman.com).

## Help

If you get stuck:

1. If using GDK, try to [troubleshoot it yourself](https://gitlab-org.gitlab.io/gitlab-development-kit/troubleshooting/) first.
   Then, don't hesitate to reach out for help (see below).
1. **GDK help**
    1. See [getting help](https://gitlab.com/gitlab-org/gitlab-development-kit#getting-help).
    1. Ask in the `#gdk` Slack channel.
    1. Contact: [Taurie Davis](https://gitlab.com/tauriedavis), [Sunjung Park](https://gitlab.com/sunjungp)

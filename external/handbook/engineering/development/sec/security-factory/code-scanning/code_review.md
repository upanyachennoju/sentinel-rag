---
title: "Code Scanning Group Code Review Process"
description: "How the Code Scanning group reviews and merges changes to its analyzers and rules under risk-based review."
---

## Overview

This page documents the code review process used by the Code Scanning group, formerly the Static Analysis group. It applies GitLab's [Code Review Guidelines](/handbook/engineering/workflow/code-review/) to the projects the group owns.

### Risk-based review

We follow [risk-based review](/handbook/engineering/workflow/code-review/#risk-based-review). The review a merge request needs depends on its risk, not on whether the reviewer is a project maintainer:

| Risk | Review needed |
| ---- | ------------- |
| Low | No human review. The change merges once GitLab Duo's findings are addressed and all required checks pass. |
| Medium | One human reviewer from the group, other than the author. |
| High | A second, independent human reviewer. |

High-risk changes are the ones listed in the Code Review Guidelines, such as database schema changes and material changes to authentication, authorization, secrets, customer data, or public API contracts. For our projects, that includes changes to the security report format that the analyzers emit, because GitLab ingests it.

The [MR Risk Labeler](/handbook/engineering/architecture/non-linear-productivity/mr-risk-labeler/) sets the rating in projects that are onboarded to it, using each project's own risk rules. A merge request that the labeler does not rate, or that is in a project not onboarded yet, goes through normal review as the [Code Review Guidelines](/handbook/engineering/workflow/code-review/) describe.

At every risk level:

- The pipeline is green, security scans are clean, test coverage is close to 100% of changed lines, and new behavior has functional tests.
- The author addresses GitLab Duo's findings before merging.
- The author can always ask a person to review.
- Changes subject to SOX or other compliance controls keep their required reviews and approvals.
- A person always approves wider community contributions, changes under FedRAMP controls, and changes where law, regulation or contract requires it.

We are working toward a review cycle time of 24 hours or less. If you can't review within that time, say so in the merge request so another reviewer can pick it up.

### Reviewer

All Code Scanning group members are expected to regularly participate in code reviews. This includes contributions from both GitLab Team Members and the wider community, as done as a part of our MR coach rotation.

As part of the final steps of the onboarding process, the team member page should be updated to add the team member as a reviewer for each SAST analyzer.

```yaml
  secure-SAST-kics: reviewer
  secure-SAST-kubesec: reviewer
  secure-SAST-pmd-apex: reviewer
  secure-SAST-security-code-scan: reviewer
  secure-SAST-semgrep: reviewer
  secure-SAST-sobelow: reviewer
  secure-SAST-spotbugs: reviewer
  secure-SAST-tracking-calculator: reviewer
  secure-common-command: reviewer
  secure-common-report: reviewer
  secure-common-ruleset: reviewer
```

### Code owners

Every engineer is eligible to approve as a [code owner](/handbook/engineering/workflow/code-review/#code-owner-approvals) for the group's projects. Engineers in the Code Scanning group are added to each project's `CODEOWNERS` file when they finish onboarding, and engineers from other groups can ask to be added. We are expanding approval beyond the maintainer role, and we no longer use a tiered path to maintainership that needs approval from two existing maintainers.

- Keep each project's `CODEOWNERS` file current when people join or leave the group.
- Pressing merge and tagging releases still need merge rights on the project. The Engineering Manager arranges that access as part of onboarding.
- For projects outside the group, such as `gitlab-org/gitlab`, the maintainer expectations in the [Code Review Guidelines](/handbook/engineering/workflow/code-review/#maintainer) apply as written there.

New reviewers can use the reviewer mentorship program documented in the [Engineering Review Workflow](/handbook/engineering/workflow/code-review/#reviewer-mentorship-program).

### Gotchas

There are certain aspects of our projects that require a critical eye. Every author and reviewer in the group should check these, whatever the risk rating:

1. Execution of downstream pipelines prior to merge: this should occur automatically for members of `gitlab-org` but require manual triggering for community contributions
1. Failing pipelines must be fixed prior to tagging releases, see [versioning and release process](https://gitlab.com/gitlab-org/security-products/analyzers/common#versioning-and-release-process)
1. Analyzers must be kept in sync with our CI templates. In certain cases the analyzer versions must be kept in sync, such as mobsf

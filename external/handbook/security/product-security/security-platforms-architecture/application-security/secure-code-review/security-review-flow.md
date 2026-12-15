---
title: "Security Review Flow"
description: "How the GitLab Duo Security Review Flow reviews merge requests for security issues, and how to work with its findings."
---

## What the Security Review Flow is

The GitLab Duo Security Review Flow (SRF) reviews merge requests for security issues. It posts a summary as
an internal note on the MR. On private projects it also adds an inline comment on the changed line for each
finding. On public projects, findings are only in the internal note, so security details aren't exposed.

SRF's findings are advisory. Validate each finding before you act on it. SRF never approves an MR. For
medium, low, or no findings, it sets its reviewer state to **Comment**.

When SRF reports a critical or high severity finding, it sets its reviewer state to **Request changes**. This
blocks the MR from merging, and the merge request reports area shows **Change requests must be approved by
the requesting user**. Because SRF can't approve, unblock the MR from that message after you address the
finding or decide it's a false positive:

- [Select **Remove**](https://docs.gitlab.com/user/project/merge_requests/reviews/#remove-a-change-request)
  if SRF reviewed the MR on your behalf: you're the MR author and the review ran automatically, or you
  requested the review.
- [Select **Bypass**](https://docs.gitlab.com/user/project/merge_requests/reviews/#bypass-a-request-for-changes)
  if you have permission to merge the MR.

You don't need to turn off automatic reviews to unblock an MR.

For more about how the flow works, see the [Security Review Flow documentation](https://docs.gitlab.com/user/application_security/security_review/).

SRF replaces the legacy custom [Automated MR Security Reviewer](/handbook/security/product-security/security-platforms-architecture/application-security/secure-code-review/automated-mr-reviewer/). If a
project used the custom flow, it's removed there once the project moves to SRF.

## Request a review

To run SRF on an MR, assign **Duo Security Review** as a reviewer. This works on any MR in a top-level group
where SRF is turned on. See [Request a review](https://docs.gitlab.com/user/application_security/security_review/#request-a-review).

To review the MR again after you change the code, [re-request a review](https://docs.gitlab.com/user/project/merge_requests/reviews/#re-request-a-review)
from **Duo Security Review**. It reviews the current code, confirms the findings that you fixed, and reports
any new findings.

To ask a question about a finding, mention `@duo-security-review-gitlab-org` in a reply to the finding. This
doesn't start a new review.

{{% alert title="Note" color="primary" %}}
Be careful not to expose an unfixed vulnerability when you ask SRF about a fix in a public comment.
{{% /alert %}}

## Automatic reviews

In projects with automatic reviews turned on, SRF is assigned as a reviewer and runs once when a non-draft
MR is created or a draft MR is marked as ready. It doesn't run again when you push new commits, and some MRs,
such as MRs from forks, aren't reviewed automatically. For when it runs and when it doesn't, see
[Run reviews automatically](https://docs.gitlab.com/user/application_security/security_review/#run-reviews-automatically).

### Turning automatic reviews on or off

Automatic reviews run in projects that have the GitLab-provided
[**Security Review** scan profile](https://docs.gitlab.com/user/application_security/configuration/security_configuration_profiles/#security-review-profile)
applied. A project maintainer can turn them on by applying the profile:

1. In your project, select **Secure** > **Security configuration**.
1. Under **Scanner** > **Business logic**, select **Security Review**.
1. Select **Apply profile**.

For other ways to apply it, see
[Apply profiles in the UI](https://docs.gitlab.com/user/application_security/configuration/security_configuration_profiles/#apply-profiles-in-the-ui).

To turn them off, remove the profile on the same page, and let the AppSec team know why by mentioning
`@gitlab-com/gl-security/product-security/appsec` in an issue in your project. You can still request reviews
manually.

## Feedback

Where to send feedback depends on what it's about:

- **A single review**: add a 👍 or 👎 to SRF's summary note on the MR, or to an individual finding. Your
  ratings help improve the flow's reviews.
- **The flow itself**, such as finding quality, false positives, or failed runs: comment on the
  [Security Review Flow feedback issue](https://gitlab.com/gitlab-org/gitlab/-/issues/600304). The product
  team that builds the flow manages this issue, not the AppSec team. The issue is public, so don't include
  details of an unfixed vulnerability.
- **Automatic reviews in your project**, such as when they run or how much noise they add: reply on the work
  item where the AppSec team asked you to turn them on, or mention
  `@gitlab-com/gl-security/product-security/appsec` in an issue in your project.

## Limitations

Findings can include false positives and need human validation. A review with no findings doesn't mean the
MR is secure. See the [known limitations](https://docs.gitlab.com/user/application_security/security_review/#known-limitations)
in the product documentation.

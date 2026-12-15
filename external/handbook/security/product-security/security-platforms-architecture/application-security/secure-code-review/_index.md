---
title: "Secure Code Review"
description: "How the Application Security team reviews code for security vulnerabilities at GitLab."
---

Secure code review is the practice of examining source code changes with a security focus — looking for exploitable vulnerabilities, logic flaws, and design issues before they reach production. At GitLab, the Application Security team performs secure code reviews as part of our [triage rotation](/handbook/security/product-security/security-platforms-architecture/application-security/runbooks/triage-rotation/), for smaller, ad-hoc MR reviews and as part of the broader [AppSec review process](/handbook/security/product-security/security-platforms-architecture/application-security/appsec-reviews/) and is actively investing in automation to extend that coverage.

## Approaches

### Automated MR Security Review

**This is the preferred method for AppSec's triage rotation / ad-hoc MR security reviews**

The GitLab Duo [Security Review Flow](security-review-flow/) reviews merge requests for security issues. It runs automatically on MRs in a growing set of projects, and you can request it as a reviewer. See the [Security Review Flow](security-review-flow/) page for when it runs and how to use it.

The Security Review Flow replaces the legacy custom [Automated MR Security Reviewer](automated-mr-reviewer/), which is triggered by mentioning a service account on an MR. Projects that use the custom flow keep it until they move.

### Manual Reviews

Manual AppSec reviews are performed by Application Security engineers in two ways.

**Triage rotation reviews** are ad-hoc, unscheduled MR reviews. If you need a quick security look at an MR that does not warrant a full scheduled review, try the [Security Review Flow](security-review-flow/), or the [legacy Automated MR Security Reviewer](automated-mr-reviewer/) in projects that still use it, before contacting the AppSec engineer on the weekly [triage rotation](/handbook/security/product-security/security-platforms-architecture/application-security/runbooks/triage-rotation/).

**Scheduled reviews** cover high-priority features, infrastructure changes, and other work submitted through the [AppSec review process](/handbook/security/product-security/security-platforms-architecture/application-security/appsec-reviews/). See the [AppSec Review Template Process](/handbook/security/product-security/security-platforms-architecture/application-security/runbooks/review-process/) for how those reviews are structured and documented.

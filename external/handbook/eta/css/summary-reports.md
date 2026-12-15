---
title: Summary Reports
description: Documentation and process for CSS summary reports
---

Once a week, we generate a summary report of our issues and notify key members.

## The process

### Generate a report

Every Friday at 1800 UTC, a scheduled pipeline runs in the [CSS Summary Generator](https://gitlab.com/gitlab-com/eta/css/css-summary-generator) project. It generates a summary issue and posts a link to that issue and to this handbook page in the CSS Lounge Slack channel (`#css-lounge`).

Once the issue is generated and the Slack post is made, you should move to [Review the report](#review-the-report).

### Review the report

Review the contents of the report for any errors or bad summaries. Rectify any issues you find.

After you are done reviewing, move to [Generate Duo summary](#generate-duo-summary).

### Generate Duo summary

After reviewing the issue, you need to generate a summary of the current milestone's closed issues using GitLab Duo.

To do this:

- Copy the link to the comment for the current milestone
- Open a new Duo chat
- Use the `Duo prompt` (below), making sure to replace `COMMENT_LINK` with the link you copied previously

  <details>
  <summary>Duo prompt</summary>

  > 
  > Review the issues linked in the comment COMMENT_LINK
  > 
  > For each issue in the "closed" list, fetch the issue details and its comments, then:
  > 
  > 1. Determine which Zendesk instance(s) were impacted using these sources in priority order:
  >    - The [x] checkboxes in the issue description (e.g. [x] Zendesk Global or [x] Zendesk Government) — always present and authoritative
  >    - The parent epic title if one exists (e.g. "Add alerting for errors on Zendesk Global actions flows") — use this when multiple instances are checked or the description is ambiguous
  > 2. Determine if the issue was implemented by looking for a comment near the end of the issue that says either:
  >    - "The work on this issue has been completed at this time. As components of the changes are tied to ad-hoc deployments, it is now fully live." — confirms immediate production deployment
  >    - "The work on this issue has been completed at this time. As components of the changes are tied to scheduled deployments, it will be fully live [date]." — confirms deployment on the stated date
  >    - Variations of the above (e.g. "it is now live", "it is fully live now", "it will be fully live YYYY-MM-DD")
  >    - A status being set to "Complete" alone is not sufficient — the completion comment described above must be present
  > 
  > Only include an issue in the deployment summary if the implementation completion comment is present.
  > 
  > Generate a deployment summary grouped by category. Where issues within a category impact different instances, either sub-group by instance or note the impacted instance(s) alongside each item.

  </details>

Once Duo is done generating the summary, use the content to reply in the thread of the current milestone comment (the one you copied previously).

After you have done this, move to [Notify others](#notify-others).

### Notify others

After you have generated and reviewed the report, add a command pinging TJ, Jeff, Kirsty, and Kasey:

```plaintext
cc @tjpais @jstone10 @KirstyAllen @ktague
```

After you have done so, close out the issue.

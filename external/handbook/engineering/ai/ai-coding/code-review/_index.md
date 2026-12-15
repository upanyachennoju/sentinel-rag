---
title: "AI Coding:Code Review"
description: "The Code Review organization within AI Coding, focused on AI-powered code review features and the developer code review experience."
---

## Overview

The Code Review organization within AI Coding is focused on making code review faster and higher quality through AI. The organization spans both the core code review workflow and AI-powered Code Review features, and is working toward a unified team structure.

The organization currently has two functional teams:

1. [Code Review Workflow](workflow/) - Core code review workflow features, moving from the Create stage into AI Coding.
1. [DAP Code Review](dap/) - AI-powered DAP Code Review features for merge requests.

## Key Information

| | |
|---|---|
| **Slack Channel** | `#g_code-review` |
| **Stage Label** | `devops::ai coding` |
| **Group Label** | `group::code review` |

## Group Members

The following people are permanent members of the Code Review Group:

{{< team-by-manager-role role="Engineering Manager, Create:Code Review" team="Code Review" >}}

## Stable Counterparts

The following members of other functional teams are our stable counterparts:

{{< engineering/stable-counterparts role="Code Review" manager-role="Engineering Manager, Create:Code Review" >}}

## Work

### How we work

In general, we use the standard GitLab [engineering workflow](/handbook/engineering/workflow/).
To get in touch with us, it's best to create an issue in the relevant project (typically [GitLab](https://gitlab.com/gitlab-org/gitlab))
and add the `~"group::code review"` label, along with the appropriate category label (`~category:code review workflow` or `~category:dap code review`).
Then, feel free to ping the Product Manager and/or Engineering Manager as listed above.

For more urgent items, feel free to use [#g_code-review](https://gitlab.slack.com/archives/g_code-review) on Slack.

On the first of the month a new [planning issue](https://gitlab.com/gitlab-org/create-stage/-/issues/?sort=created_date&state=opened&label_name%5B%5D=group%3A%3Acode%20review&label_name%5B%5D=Planning%20Issue) is automatically created for the next milestone.

The [EM dashboard](https://gitlab.com/gitlab-com/create-stage/code-review-be/-/wikis/Project-Management/EM-dashboard)
is used to track high-priority issues that need attention.

### Announcement issues

To facilitate the distribution of information across the team and increase transparency, we use announcement issues instead of Slack to share team-wide messages. These issues are sent whenever needed rather than on a fixed cadence.

Announcement issues are labeled with `~Announcements` and typically target backend engineers plus the Engineering Manager. The [announcement issue template](https://gitlab.com/gitlab-com/create-stage/code-review-be/-/issues/new?description_template=announcement) provides options to also notify the Product Manager and/or stable counterparts.

Anyone on the team can share announcements using this format. Minor or repetitive announcements may still be sent via Slack (e.g., milestone reminders for PTO).

### Retrospectives

We don't have a regularly scheduled retrospective, instead, we open a one-off retro issue when there's a specific topic we want to discuss together.
The background for this is in [#261](https://gitlab.com/gitlab-com/create-stage/code-review-be/-/work_items/261).

Anyone on the team can open a retro issue when a topic comes up, like an incident, the end of a project, or a process that slows us down.
The retro should include the topic, a few questions, and a deadline.

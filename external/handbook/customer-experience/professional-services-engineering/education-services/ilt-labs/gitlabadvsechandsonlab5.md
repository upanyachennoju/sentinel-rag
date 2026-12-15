---
title: "GitLab Advanced Security - Hands-On Lab: Auditing"
description: "This Hands-On Guide demonstrates how to use GitLab auditing features including audit events, streaming audit events, and compliance frameworks"
---

> Estimated time to complete: 20 minutes

## Preface

In this lab, you will explore GitLab's auditing capabilities. Auditing gives security and compliance teams visibility into who did what, when, and where across a GitLab instance or group. You will:

- Browse and filter audit events at the project and group level
- Configure streaming audit events to forward logs to an external endpoint
- Create a compliance framework and apply it to a project
- Observe how compliance frameworks surface in audit trails

Audit events are recorded automatically by GitLab whenever a security-relevant action occurs, such as a user signing in, a protected branch being modified, or a CI/CD variable being changed.

## Task A. Review Project-Level Audit Events

GitLab records audit events at the project level whenever a member, setting, or security configuration changes.

1. Open the **Advanced Security Demo** project you created in a previous lab.

1. In the left sidebar, select **Secure > Audit events**.

1. Review the list of events. You should see entries for actions performed in previous labs, such as:

   - Protected branch settings being changed (from Lab 2)
   - CI/CD variables being added (from Lab 3)
   - A security policy being linked (from Lab 4)

1. Use the **Member Events** filter to narrow events to a specific user by typing in 'Member Events', and selecting the option when it appears. Select or enter your username and observe that only events performed by your account are shown.

1. Pick any event row to review the full event details, including:

   - **Author**: the user who performed the action
   - **Action**: a description of what changed
   - **Target**: the object that was affected
   - **IP address**: the originating IP of the request
   - **Date**: the timestamp of the event

   > **Note:** Project-level audit events are available on GitLab Premium and Ultimate. The event types recorded depend on your GitLab tier.

## Task B. Review Group-Level Audit Events

Group-level audit events aggregate activity across all projects within a group, making them useful for organization-wide compliance reviews.

1. In the top navigation bar, select your group name to navigate to the group overview.

   > If you are working in a personal namespace, skip to Task C. Group-level audit events require a group.

1. In the left sidebar, select **Secure > Audit events**.

1. Review the events listed. Group-level events include actions such as:

   - Members being added or removed from the group
   - Group settings being changed
   - Projects being created or transferred within the group

## Lab Guide Complete

You have completed this lab exercise. You can view the other [lab guides for this course](/handbook/customer-experience/professional-services-engineering/education-services/ilt-labs/gitlabadvsechandson).

## Suggestions?

If you wish to make a change to the lab, please submit your changes via Merge Request.

---
title: "GitLab Advanced Security - Hands-On Lab: Enforcing Security"
description: "This Hands-On Guide demonstrates how to configure a scheduled Scan Execution Policy"
---

> Estimated time to complete: 15 minutes

## Preface

In this lab, you will create a scheduled Scan Execution Policy that enforces SAST, Secret Detection, and Dependency Scanning to run once a week on the **Advanced Security Demo** project. Scan Execution Policies allow security teams to centrally enforce security scans across projects, independent of the project's own CI/CD configuration.

## Task A. Navigate to the Security Policy Editor

1. Open the **Advanced Security Demo** project you created in a previous lab.

1. In the left sidebar, select **Secure > Policies**.

1. Select **New policy**.

1. On the **Select a policy type** page, locate the **Scan execution** option and select **Select policy**.

## Task B. Configure the Policy Details

1. In the **Name** field, enter a descriptive name for the policy, such as `Weekly Security Scans`.

1. In the **Description** field, enter a brief description, such as `Runs SAST, Secret Detection, and Dependency Scanning once a week on the main branch`.

1. Ensure the **Policy status** toggle is set to **Enabled**.

## Task C. Define the Schedule Rule

1. Under the **Rules** section, select **Add rule**.

1. In the rule type dropdown, select **Schedule**.

1. In the **Branches** field, select **All default branches** to target the `main` branch of the project.

1. In the **Cadence** field, configure the schedule to run once a week. Select a day and time that suits your needs. For example, to run every Monday at 8:00 AM UTC, set the cadence to:

   - **Frequency**: Weekly
   - **Day**: Monday
   - **Time**: 08:00 UTC

   > **Note:** Scheduled policies use cron syntax internally. A weekly Monday 8 AM schedule corresponds to `0 8 * * 1`. Timing is based on UTC for GitLab.com.

## Task D. Add the Security Scan Actions

1. Under the **Actions** section, select **Add action** to add the first scan.

1. In the scan type dropdown, select **SAST**.

1. Select **Add action** again to add the second scan.

1. In the scan type dropdown, select **Secret Detection**.

1. Select **Add action** one more time to add the third scan.

1. In the scan type dropdown, select **Dependency Scanning**.

## Task E. Save and Review the Policy

1. Review your policy configuration. Your policy should now show:

   - **Rule**: Schedule - runs once a week on all default branches
   - **Actions**: SAST, Secret Detection, and Dependency Scanning

1. Select **Configure with a merge request** to save the policy.

   > GitLab will automatically create a **Security Policy Project** linked to your project and open a merge request to add the policy configuration file.

1. Review the generated merge request. The policy YAML will look similar to the following:

   ```yaml
   name: Weekly Security Scans
   description: Runs SAST, Secret Detection, and Dependency Scanning once a week on the main branch
   enabled: true
   rules:
     - type: schedule
       branches:
         - main
       cadence: '0 8 * * 1'
   actions:
     - scan: sast
     - scan: secret_detection
     - scan: dependency_scanning
   ```

1. Select **Merge** to apply the policy.

## Task F. Verify the Policy is Applied

1. Navigate back to the **Advanced Security Demo** project.

1. In the left sidebar, select **Secure > Policies**.

1. Confirm that the **Weekly Security Scans** policy appears in the list with a status of **Enabled**.

   > The policy will trigger a scheduled pipeline on the next occurrence of the configured cadence. You will not see an immediate pipeline run, as scheduled policies only execute at their defined schedule time.

## Lab Guide Complete

You have completed this lab exercise. You can view the other [lab guides for this course](/handbook/customer-experience/professional-services-engineering/education-services/ilt-labs/gitlabadvsechandson).

## Suggestions?

If you wish to make a change to the lab, please submit your changes via Merge Request.

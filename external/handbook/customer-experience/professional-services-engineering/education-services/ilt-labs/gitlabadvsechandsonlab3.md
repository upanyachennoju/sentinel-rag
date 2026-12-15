---
title: "GitLab Advanced Security - Hands-On Lab: Authentication"
description: "This Hands-On Guide demonstrates how to configure authentication and run a DAST scan on an application"
---

> Estimated time to complete: 15 minutes

## Preface

In this lab, you will configure a DAST (Dynamic Application Security Testing) scan against a running web application. You will use the OWASP Juice Shop as the target application, spin it up as a CI/CD service, configure authenticated scanning using masked CI/CD variables, and review the resulting vulnerabilities.

DAST scans a live, running application from the outside, simulating how an attacker would interact with it. Configuring authentication allows DAST to scan pages and features that are only accessible after login, providing much deeper coverage.

> **Warning:** Never run an authenticated DAST scan against a production system. Authenticated scans can perform any action the logged-in user can, including modifying or deleting data.

## Task A. Open the Advanced Security Demo Project

1. Open the **Advanced Security Demo** project you created in a previous lab.

1. Confirm that the project has a `.gitlab-ci.yml` file at the root of the repository from the previous lab.

## Task B. Store Authentication Credentials as Masked CI/CD Variables

To avoid exposing credentials in your `.gitlab-ci.yml` file, you must store the username and password as masked CI/CD variables in the GitLab UI.

1. In the left sidebar, select **Settings > CI/CD**.

1. Expand the **Variables** section.

1. Select **Add variable** and configure the first variable:

   - **Key**: `DAST_AUTH_USERNAME`
   - **Value**: `admin@juice-sh.op`
   - **Type**: Variable
   - Check **Mask variable** to prevent the value from appearing in job logs
   - Uncheck **Protect variable** so it runs on all branches

1. Select **Add variable** to save it.

1. Select **Add variable** again and configure the second variable:

   - **Key**: `DAST_AUTH_PASSWORD`
   - **Value**: `admin123`
   - **Type**: Variable
   - Check **Mask variable**
   - Uncheck **Protect variable**

1. Select **Add variable** to save it.

## Task C. Update the CI/CD Pipeline to Run DAST

1. In the left sidebar, select **Code > Repository**.

1. Select the `.gitlab-ci.yml` file, then select **Edit > Edit single file**.

1. Replace the entire contents of the file with the following:

```yaml
stages:
  - test
  - dast

include:
  - component: gitlab.com/components/sast/sast@~latest
  - template: Security/DAST.gitlab-ci.yml

dast:
  services:
    - name: bkimminich/juice-shop:v16.0.0
      alias: juiceshop
  variables:
    DAST_TARGET_URL: "http://juiceshop:3000"
    DAST_AUTH_URL: "http://juiceshop:3000/#/login"
    DAST_AUTH_USERNAME_FIELD: "css:[name=email]"
    DAST_AUTH_PASSWORD_FIELD: "css:[name=password]"
    DAST_AUTH_SUBMIT_FIELD: "css:button[type=submit]"
    DAST_AUTH_VERIFY_LOGIN_URL: "http://juiceshop:3000"
    DAST_SCOPE_EXCLUDE_URLS: "http://juiceshop:3000/#/logout"
```

   > **Note:** The `DAST_AUTH_USERNAME` and `DAST_AUTH_PASSWORD` variables are intentionally **not** defined here. They are read automatically from the masked CI/CD variables you created in Task B.

1. In the **Commit message** field, enter `Add DAST scan with Juice Shop authentication`.

1. Ensure **Commit to the current main branch** is selected, then select **Commit changes**.

## Task D. Monitor the Pipeline

1. In the left sidebar, select **Build > Pipelines**.

1. Select the most recent pipeline to open it.

1. You will see two stages: `test` (running SAST) and `dast`. Wait for the `dast` job to appear and select it to view the live log output.

1. In the job log, look for lines beginning with `AUTH` that confirm authentication succeeded, for example:

   ```yaml
   INF AUTH  login attempt succeeded
   ```

   If you see `login attempt failed`, double-check the masked CI/CD variables and the field selectors in your `.gitlab-ci.yml`.

1. Wait for the `dast` job to complete. DAST scans can take several minutes as the browser crawls the application.

## Task E. Review the DAST Findings

1. Once the pipeline has completed, in the left sidebar select **Secure > Vulnerability report**.

1. In the **Tool** filter, select **DAST** to show only DAST findings.

1. Review the list of vulnerabilities discovered. Because the scan was authenticated, you should see vulnerabilities across pages that require a logged-in user, in addition to publicly accessible pages.

1. Select any vulnerability to view its details, including:

   - **Description**: What the vulnerability is and why it is a risk.
   - **Location**: The URL where the vulnerability was found.
   - **Solution**: Recommended remediation steps.

## Lab Guide Complete

You have completed this lab exercise. You can view the other [lab guides for this course](/handbook/customer-experience/professional-services-engineering/education-services/ilt-labs/gitlabadvsechandson).

## Suggestions?

If you wish to make a change to the lab, please submit your changes via Merge Request.

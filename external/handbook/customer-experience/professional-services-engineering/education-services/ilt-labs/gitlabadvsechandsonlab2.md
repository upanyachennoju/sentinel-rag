---
title: "GitLab Advanced Security - Hands-On Lab: Securing GitLab Code"
description: "This Hands-On Guide demonstrates how to configure a CODEOWNERS file"
---

> Estimated time to complete: 20 minutes

## Preface

In this lab, you will explore the `CODEOWNERS` file and its different rule formations. A `CODEOWNERS` file lets you define who is responsible for specific files and directories in your repository. When combined with protected branches, it enforces that the right people review and approve changes before they can be merged.

You will build up a `CODEOWNERS` file step by step, exploring:

- Default ownership with wildcards
- File and directory-specific ownership
- Sections for organizing rules
- Optional sections
- Multiple required approvals

Throughout this lab, you will use two accounts available in the lab environment:

- `@root` - the administrator account
- `@user*` - your own lab user account (for example, `@user1`)

> **Note:** Replace `@user*` in all examples below with your actual lab username (for example, `@user1`).

## Task A. Enable Code Owner Approval on the Protected Branch

Before the `CODEOWNERS` file can enforce approvals, Code Owner approval must be enabled on the protected `main` branch.

1. Open the **Advanced Security Demo** project.

1. In the left sidebar, select **Settings > Repository**.

1. Expand **Branch rules**.

1. Next to the `main` branch rule, select **View details**.

1. Turn on the **Require approval from code owners** toggle.

1. Select **Save changes**.

## Task B. Create the CODEOWNERS File

1. In the left sidebar, select **Code > Repository**.

1. Select **+ > New file**.

1. In the **File name** field, enter `CODEOWNERS`. The filename is case-sensitive and must be in all caps.

   > GitLab checks for the `CODEOWNERS` file in the root directory first, then `docs/`, then `.gitlab/`. We will place ours in the root.

1. Leave the file empty for now and select **Commit changes**, committing directly to `main`.

## Task C. Default Ownership with a Wildcard

The most common starting point for a `CODEOWNERS` file is a catch-all rule using the `*` wildcard. This assigns an owner to every file in the repository that is not matched by a more specific rule.

1. Select the `CODEOWNERS` file, then select **Edit > Edit single file**.

1. Add the following content:

```plaintext
# Assign @root as the default owner for all files in the repository
* @root
```

1. Commit the changes directly to `main`.

1. Navigate to the `reporting.js` file in the repository. At the top of the file view, you will see **@root** listed as the Code Owner.

## Task D. File and Directory-Specific Ownership

More specific rules override the wildcard default. You can target individual files, file extensions, or entire directories.

1. Select the `CODEOWNERS` file, then select **Edit > Edit single file**.

1. Replace the file contents with the following:

```plaintext
# Default owner for everything
* @root

# Assign your user account as owner of all JavaScript files
*.js @user*

# Assign @root as the owner of the CI/CD configuration
/.gitlab-ci.yml @root

# Assign your user account as owner of everything inside the .gitlab directory
/.gitlab/ @user*
```

   > **Remember:** Replace `@user*` with your actual lab username.

1. Commit the changes directly to `main`.

1. Navigate to the `reporting.js` file. You should now see your user account listed as the Code Owner, because the `*.js` rule is more specific than the `*` wildcard.

1. Navigate to the `.gitlab-ci.yml` file. You should see **@root** listed as the Code Owner.

   > **Key concept:** Rules defined later in the file take precedence over earlier rules when both match the same file.

## Task E. Organizing Rules with Sections

Sections let you group related ownership rules under a named heading. Each section appears as a separate approval requirement in merge requests, making it clear which team needs to approve which changes.

1. Select the `CODEOWNERS` file, then select **Edit > Edit single file**.

1. Replace the file contents with the following:

```plaintext
# Default owner for all files not matched by a section rule
* @root

[Application Code]
*.js @user*
*.toml @user*

[CI/CD Configuration]
/.gitlab-ci.yml @root
/.gitlab/ @root
```

1. Commit the changes directly to `main`.

1. Create a new merge request by making a small change to `reporting.js` on a new branch:

   - Select the `reporting.js` file, then select **Edit > Edit single file**.
   - Add a comment at the top of the file: `// Updated for CODEOWNERS demo`
   - In the **Target branch** field, enter a new branch name such as `codeowners-demo`.
   - Select **Commit changes**.
   - When prompted, select **Create merge request**.

1. On the merge request page, scroll down to the **Approvals** section. You will see two separate approval requirements listed:

   - **Application Code** - requires approval from your user account
   - **CI/CD Configuration** - not triggered because no CI/CD files were changed

1. Close the merge request without merging. We will reuse the branch in the next task.

## Task F. Optional Sections

Optional sections notify Code Owners without blocking the merge. They are prefixed with the `^` character. This is useful for teams that want visibility into changes without being a hard gate.

1. Select the `CODEOWNERS` file, then select **Edit > Edit single file**.

1. Replace the file contents with the following:

```plaintext
# Default owner for all files not matched by a section rule
* @root

[Application Code]
*.js @user*
*.toml @user*

[CI/CD Configuration]
/.gitlab-ci.yml @root
/.gitlab/ @root

# This section is optional - owners are notified but approval is not required
^[Security Review]
*.js @root
```

1. Commit the changes directly to `main`.

1. Navigate back to the open merge request on the `codeowners-demo` branch (or create a new one targeting a `.js` file).

1. In the **Approvals** section of the merge request, you will now see:

   - **Application Code** - required approval from your user account
   - **Security Review** - listed as optional, with **@root** as the notified owner

   > Optional sections are shown in the merge request widget but do not block merging.

## Task G. Requiring Multiple Approvals

For critical files, you can require more than one Code Owner to approve. Add the number of required approvals in square brackets after the section name.

1. Select the `CODEOWNERS` file, then select **Edit > Edit single file**.

1. Replace the file contents with the following:

```plaintext
# Default owner for all files not matched by a section rule
* @root

# This section requires approval from 2 Code Owners before merging
[Application Code][2]
*.js @user*
*.toml @root

[CI/CD Configuration]
/.gitlab-ci.yml @root
/.gitlab/ @root

^[Security Review]
*.js @root
```

1. Commit the changes directly to `main`.

1. Navigate back to the merge request. In the **Approvals** section, the **Application Code** section now shows that **2 approvals are required**. Because both `@user*` and `@root` are listed as owners of `.js` files in that section, both must approve before the merge request can be merged.

   > **Note:** In the lab environment, you can switch between the `@root` and `@user*` accounts to approve the merge request from each account and observe how the approval count changes.

## Lab Guide Complete

You have completed this lab exercise. You can view the other [lab guides for this course](/handbook/customer-experience/professional-services-engineering/education-services/ilt-labs/gitlabadvsechandson).

## Suggestions?

If you wish to make a change to the lab, please submit your changes via Merge Request.

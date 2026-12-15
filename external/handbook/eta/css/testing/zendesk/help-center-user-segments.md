---
title: 'Help Center User Segments'
description: 'Documentation on testing Zendesk user segment changes'
---

{{% alert title="Technical Details" color="primary" %}}

- Zendesk Global test mechanisms enabled:
  - [CustSuppOps Zendesk Test Suite Generator](/handbook/eta/css/testing/zendesk/#custsuppops-zendesk-test-suite-generator)
  - [Test Suite Script](/handbook/eta/css/testing/zendesk/#test-suite-script)
- Zendesk US Government test mechanisms enabled:
  - [CustSuppOps Zendesk Test Suite Generator](/handbook/eta/css/testing/zendesk/#custsuppops-zendesk-test-suite-generator)
  - [Test Suite Script](/handbook/eta/css/testing/zendesk/#test-suite-script)

{{% /alert %}}

## Manual Testing Protocol

When testing user segment changes, there are two areas we need to confirm:

- The user segment exists in the sandbox after the merge request is created
- A comparable JSON object from the API matches what is in the YAML file

### The user segment exists in the sandbox

This is a test the Sandbox sync from the merge request created the user segment properly. To do this test, login to the Sandbox (as an admin), and navigate to the Knowledge product, and then to `Knowledge Admin > User permissions > User segments`. If the user segment you are creating/updating is listed there, the test passes.

### API object matches YAML object

This requires reviewing the API object from the Zendesk Sandbox and the YAML object from the file you are editing. Ensure the values of the following keys match:

- `user_type`
- `group_ids`
- `organization_ids`
- `tags`
- `or_tags`
- `added_user_ids`
- `name`

The test passes if the values between the two objects match _exactly_.

## Test Suite Script

### Presetup

Before running the script, ensure the following has been done:

- `GITLAB_TOKEN` is defined in your environment
- `SB_ZD_SECRET` is defined in your environment (for Zendesk Global testing)
- `SB_ZD_CLIENT_NAME` is defined in your environment (for Zendesk Global testing)
- `SB_ADMIN_EMAIL` is defined in your environment (for Zendesk Global testing)
- `SB_ADMIN_PASSWORD` is defined in your environment (for Zendesk Global testing)
- `US_SB_ZD_CLIENT_NAME` is defined in your environment (for Zendesk US Government testing)
- `US_SB_ZD_SECRET` is defined in your environment (for Zendesk US Government testing)
- `US_SB_ADMIN_EMAIL` is defined in your environment (for Zendesk US Government testing)
- `US_SB_ADMIN_PASSWORD` is defined in your environment (for Zendesk US Government testing)

As this will involve a login as an admin/agent, you should also have the admin page for that user ready to generate recovery codes.

### How it works

The script runs in "stages":

- Pre setup
  - This stage defines various core functions for the script to use (various Faraday connections primarily)
- Pre tests
  - This stage checks to ensure [Presetup](#presetup) has been done correctly. It will check for
    - the environment variables it needs to run
    - the current branch you are in is not `master` or `main`
- Definitions
  - This stage defines various variables that are needed for the script to use
- GitLab Info
  - This stage locates the merge request for your git branch, the corresponding parent issue, and the user segment changes that have been made within the merge request.
- User Segment tests
  - This stage defines the tests to do and performs them
  - For each user segment change detected previously, a child task item is created (linked to the parent item)
  - As the tests are performed, it will add comments to the corresponding child task item with the details of the test and the results
    - If browser testing was done, screenshots should be provided on the comments made
- Postrun instructions
  - This stage adds a summary comment on the parent issue (linking to all child task items)
    - It will also point to the location of all screenshots created in case the upload failed for any tests

For a more detailed explanation, please see the [corresponding recording](https://drive.google.com/file/d/1Z7wChmjcBvnr-XsfP9nsoffKULLE4oSs/view?usp=drive_link) (internal link).

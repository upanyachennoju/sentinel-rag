---
title: 'Zendesk Testing'
description: 'Documentation on testing Zendesk items'
---

{{% alert title="This is a work in progress" color="warning" %}}

This page and the underlying pages are a work in progress. If you do not find the information you need, please speak with other members of the CSS team.

{{% /alert %}}

Testing can vary based on what is being tested. For information on testing specific items within Zendesk, please see the matching documentation.

## Manual testing

This is the default if no other mechanism is in place. This will vary based on the item being tested, so see underlying documentation for more information.

## CustSuppOps Zendesk Test Suite Generator

This is a GitLab Duo agent we have configured (located [here](https://gitlab.com/gitlab-support-readiness/duo-agents/-/automate/agents/1009244)). The agent will use the merge request you are working out of (and the linked issue) to generate the test suite for you. As the agent runs, it will:

- State what it is doing and checking (and the logic it is using)
- Ask for approval on child task item content
- Ask for approval on adding a summary comment on the parent issue
- Summarize all actions taken

To use this on projects where it is enabled, navigate to the merge request you have created, open a GitLab Duo chat, select the agent `CustSuppOps Zendesk Test Suite Generator`, and ask it to perform its task (the exact wording does not really matter).

## Test Suite Script

{{% alert title="Beta feature" color="warning" %}}

This is a very new beta feature we are implementing. As such, it is not live in all projects and may encounter issues in running. See [gitlab-com/eta/css&28](https://gitlab.com/groups/gitlab-com/eta/css/-/work_items/28) for more information on releases and development.

Should you encounter problems using this method, please file a [Bug issue](https://gitlab.com/gitlab-com/eta/css/issue-tracker/-/issues/new?issuable_template=Bug) and assign it to `@jcolyer`. After doing so, please use an alternative method of testing.

{{% /alert %}}

### Presetup

For all items, the test suite will check to ensure all presetup has been done. At a minimum, you need the following done to run the test suite:

- `GITLAB_TOKEN` is defined in your environment
- `SB_ZD_SECRET` is defined in your environment (for Zendesk Global testing)
- `SB_ZD_CLIENT_NAME` is defined in your environment (for Zendesk Global testing)
- `US_SB_ZD_CLIENT_NAME` is defined in your environment (for Zendesk US Government testing)
- `US_SB_ZD_SECRET` is defined in your environment (for Zendesk US Government testing)
- Your local repo is in a branch that is not `master` or `main`
- An open merge request exists for your branch (and only one)
- The parent issue can be located from your branch's name (should be the numbers after the last hyphen)

It is also recommended you are prepared to generate recovery codes if the testing will require logging in as an agent.

This can vary slightly from item to item, so please check corresponding documentation for more specific needs.

### Using the tool

To use the tool:

1. Create the merge request for your changes
1. Navigate to the repo on your local computer via CLI
1. Ensure you are in the branch for your MR (example: If your branch was `jcolyer-issue-tracker-123`, you should go to the repo and run `git checkout jcolyer-issue-tracker-123`).
1. Ensure you have all needed ruby gems by running bundler (`bundle install`)
   - Don't forget to remove the `Gemfile.lock` file, as it could block getting updated gems
1. Run the script using the command `./bin/perform_test_suite`

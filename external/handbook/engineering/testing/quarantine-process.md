---
title: Test Quarantine Process
description: Complete guide to GitLab's test quarantine process
---

This page describes GitLab's quarantine process for managing flaky and broken tests. For debugging flaky tests, see [Unhealthy Tests (Developer Docs)](https://docs.gitlab.com/development/testing_guide/unhealthy_tests/).

The quarantine process helps maintain pipeline stability by temporarily ignoring flaky or broken tests to unblock our internal CI process when a fix cannot be implemented quickly. It helps reduce test failure noise and ensures engineers are not blocked by unrelated failures. Quarantining a test is temporary: tests must be fixed, removed, or moved to a lower test level within the expected timeframe.

## How tests become quarantined

Before quarantining a test, it must be identified as flaky or failing. GitLab uses automated systems to detect and track test failures.

For complete information about how flaky tests are detected, tracked, and reported, see the [Flaky Tests handbook page](./flaky-tests/).

### Manual identification

The owning team (per `feature_category`) or other team members identify repeated failures and use the associated issue from the [Test Failure Issues](https://gitlab.com/gitlab-org/quality/test-failure-issues/-/issues) project to [fast-quarantine](#fast-quarantine) the test.

### You're assigned to a flaky test without an immediate solution

If you've quarantined a flaky test, you remain the DRI for resolving that flakiness. There are different strategies you can use, but you remain responsible for the resolution until you explicitly hand off the work to someone else with immediate capacity.

**Review and decide the best approach**:

- **Fix immediately**: If the root cause has become clear and a fix is known, fix the test!
- **Delete the test**: If it's low-value or redundant.
- **Convert to a lower level**: If it can be tested more reliably as a unit, integration, frontend integration (MSW), or service spec. This is the most common resolution for flaky feature specs.

**If no action is taken:**

Fast-quarantine entries are cleared every Sunday at 10:00 UTC, so a fast quarantine lasts **at most one week**, and less if you add it mid-week. While the entry is in the file, ci-alerts keeps the flaky test issue open. Once the entry is cleared and the test fails again, ci-alerts opens a fresh `[Flaky Test File]` issue for the file.

You may re-add an entry once after a reset. If the test is still not fixed by the second reset, delete it or move it to a lower test level; do not keep re-adding it.

### Fast quarantine

Use fast quarantine when:

- A test failure is blocking critical development work and needs immediate quarantine.
- The root cause is known or easily identifiable.
- You can commit to fixing, deleting, or moving the test before the next Sunday 10:00 UTC reset.

After the fix merges, remove the fast-quarantine entry (do not wait for the Sunday reset), link the fix MR on the flaky test issue, and set the issue to `workflow::verification`. Do not close the issue manually; ci-alerts verifies the fix over several days of pipelines and closes it.

**Long-term quarantine:** Using an in-code designation with an associated quarantine issue is deprecated. It may no longer be used for new flaky test issues in the GitLab project.

**Process:**

1. **Immediate action**:
    - Follow [the fast quarantining process](https://gitlab.com/gitlab-org/quality/engineering-productivity/fast-quarantine/-/blob/main/.gitlab/merge_request_templates/Default.md#fast-quarantine-process)
    - Update related test failure issue in the [Test Failure Issues](https://gitlab.com/gitlab-org/quality/test-failure-issues/) project with correct stage and group labels

1. **Re-running failed jobs with the latest fast quarantine file**:
    - **RSpec tests (unit/integration/system)**: Re-trigger the `retrieve-tests-metadata` job, then retry the failed RSpec job. Simply restarting the job will NOT pick up new fast quarantine updates.
    - **E2E tests**: Simply retry the failed E2E job - E2E tests automatically download the latest fast quarantine file.
    - **Alternative**: Running a new pipeline will pick up the latest fast quarantine for all test types.

1. **By the next Sunday 10:00 UTC reset** (fast quarantine expectation):
    - **Option A**: Implement a fix for the flaky test
    - **Option B**: Remove the test entirely (if it's duplicating other tests or the flakiness cannot be fixed)
    - **Option C**: Move the test to a lower test level where it can run reliably

1. **After the fix is merged**:
    - Remove the fast-quarantine entry
    - Update the flaky test issue with a link to the fix
    - Set the issue to `workflow::verification` and wait for ci-alerts to close it automatically

**Important notes:**

- Fast quarantine commits you to resolving the flakiness by the next Sunday 10:00 UTC reset
- If you cannot meet the timeline, you may re-add the entry once after the weekly reset. After the second reset, delete the test or move it to a lower test level
- Fast-quarantined tests still run locally by default
- Fast-quarantined tests apply to all branches including stable branches (e.g., `17-6-stable-ee`)
- Fast-quarantined tests can be ignored in merge requests by applying the ~"pipeline:run-flaky-tests" label

> ⚠️ Warning: The fast quarantine file is automatically cleared every Sunday at 10:00 UTC via scheduled pipeline. Follow up with a fix before the reset, otherwise the tests may start failing again.

## Dequarantine a test

### Prerequisites

Before you dequarantine a test, ensure that one of the following is true:

- The test passes consistently (more than 100 local runs), and the root cause is identified and fixed.
- The test is removed or replaced with better coverage.

You must also have a plan to monitor the test until ci-alerts closes the flaky test issue, and commit to re-quarantine immediately if failures occur.

### Steps

To dequarantine a test:

1. Verify the fix locally by running the test multiple times without failure.
1. Create a merge request with the fix:
    1. Link to the flaky test issue.
    1. Include evidence of your verification.
    1. If the test still carries legacy in-code `quarantine:` metadata, remove it in the same merge request.
1. Remove the test's entry from the fast-quarantine file as soon as the fix merges; do not wait for the Sunday reset.
1. Hand the flaky test issue off for verification:
    1. Link the fix merge request and document the root cause.
    1. Set the issue to `workflow::verification`.
    1. Do not close the issue manually; ci-alerts verifies the fix over several days of pipelines and closes it.
1. Monitor the test until ci-alerts closes the issue:
    1. Watch `#ci-health-incidents` for failures.
    1. Check test failure issues for new reports.
    1. Be prepared to re-quarantine immediately if needed.

### If the test fails again

If a dequarantined test fails again:

1. Re-quarantine immediately using fast quarantine.
1. Update the original issue with new failure information.
1. Reassess whether the test should be:
    - Moved to a lower test level.
    - Removed entirely.
    - Subject to deeper investigation.

If a test needs fast quarantine a third time:

- Delete the test or move it to a lower test level; do not keep re-adding it.
- The owning team decides how to proceed and considers alternative testing approaches. For guidance, reach out to Developer Experience in `#s_developer_experience`.

## Ownership and accountability

### Who owns a quarantined test

Ownership is determined by `feature_category`. Each feature category maps to a specific engineering group, which is responsible for all tests with their feature category.

### Ownership responsibilities

When one of your tests is detected as flaky and an issue is created:

1. Acknowledge within 48 hours.
1. Investigate the root cause.
1. Update the flaky test issue with your plan for resolution.
1. Fix, remove, or move the test to a lower test level before the next Sunday 10:00 UTC reset, or at the latest before the second reset if you re-add the entry once.

If you don't maintain ownership:

- The fast-quarantine entry is cleared at the weekly reset, the test starts failing again, and a new flaky test issue is opened for your team.
- Your team's test health metrics might be impacted.

## Quarantine reporting

To maintain visibility and accountability:

- **Team dashboards**: Available to track your team's quarantined tests by feature category.
- **Test Health scores**: Quarantined tests count against your group's Quarantine pillar score. See [Test Health](/handbook/engineering/infrastructure-platforms/developer-experience/development-health/test-health) for how the scores work.

These reports help ensure quarantine remains a temporary state.

For more information, see the [quarantine improvement initiative epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/259).

## Special cases

### Environment-specific issues

For live environment test failures:

- Only applies to E2E tests
- Infrastructure team involvement is required.
- Different SLA expectations apply.

### Backport support (stable branches)

Fast quarantine applies to all stable branches also. Use it only to unblock pipelines until the fix is backported to the affected stable branch.

## Tools and resources

### Fast quarantine tool

The [fast-quarantine](https://gitlab.com/gitlab-org/quality/engineering-productivity/fast-quarantine) repository automates merge request creation for immediate quarantine.

### Flaky test tracking and dashboards

For information about flaky test tracking systems, metrics, and dashboards, see the [Flaky Tests handbook page](./flaky-tests/).

## Glossary

- **Test Failure Issue**: Failure issues raised when a test fails in a pipeline. They can also be manually created. See the [Test Failure Issue project](https://gitlab.com/gitlab-org/quality/test-failure-issues/).
- **Fast-quarantine merge request**: A merge request in the [fast-quarantine](https://gitlab.com/gitlab-org/quality/engineering-productivity/fast-quarantine) project that adds a test to the fast-quarantine file so it is skipped in pipeline executions until the next weekly reset.
- **Flaky test**: An unreliable test that occasionally fails but passes eventually if you retry it enough times. See [Flaky Tests handbook page](./flaky-tests/).

## Related topics

- [Top Flaky Tests: Reporting](./flaky-tests/_index.md#reporting-of-top-flaky-test-files) - How the top flaky tests are automatically detected and reported
- [Quarantine improvement initiative epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/259) - Full context on the quarantine improvement project

## Get help

- **Process & guidance questions**: `#s_developer_experience` - [Developer Experience Stage](../infrastructure-platforms/developer-experience)
- **Technical help**: `#development` - General development help
- **Urgent issues**: `#ci-health-incidents` - Immediate pipeline issues
- **Test Ownership questions**: Check the feature category mapping and ask in the relevant team channels. For guidance, reach out in `#s_developer_experience`.

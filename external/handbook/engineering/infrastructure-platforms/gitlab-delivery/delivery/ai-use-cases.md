---
title: Release and Deployment LLM/AI Use Cases
summary: This page outlines how the Release and Deploy team adopts agents in its daily work, in line with the expectation that from FY28 engineers use agents to write, test and improve code and delegate complete, longer-running tasks to them. It tracks the status of each use case and how we measure its impact.
---

## Agent adoption plan

Engineers use agents to write, test and improve code and delegate complete, longer-running tasks to them. Each use case below has a status: **In use**, **Piloting** or **Planned**.

### 1. Assist with handovers for Release Managers

**Status:** Planned

Release Managers can have complex daily handovers.  Incident.io provides nice summaries that end up in incident issues.  We could have Duo Agent look over the production issue queue for the `~incident` label and then look for incidents that have summary items or implications for release managers.  A summary comment could be done for each regional handoff (APAC -> EMEA), (EMEA -> AMER), (AMER -> APAC) in an issue.

### 2. Assist in summarizing and reading out weekly release metrics like deployment blockers

**Status:** Planned

In our weekly Delivery meeting, we have a readout on [our metrics](/handbook/engineering/deployments-and-releases/#weekly-delivery-metrics-review) for how the last week went.  One of those steps is to categorize, describe and look at trends in [Deployment Blockers](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/1496).  This work is currently manual.  The summarization work could be done by asking for a summary on a given release task issue ([example](https://gitlab.com/gitlab-org/release/tasks/-/issues/21317)).

### 3. Future extensions of chatops to ease deployment manager work

**Status:** Planned

We are looking at further extending chatops to add a deployment manager like role.  New chatops commands will need to be added [1](https://gitlab.com/gitlab-org/release/tasks/-/merge_requests/133#note_2746357795), [2](https://gitlab.com/gitlab-org/release/tasks/-/merge_requests/133#note_2747860135). We should attempt to use Duo Agent to help with that development.

### 4. Automation of Backport work

**Status:** Planned

With the extension of the [maintenance policy soft launching](https://gitlab.com/gitlab-com/gl-infra/delivery/-/issues/21474), we are continuing to look at ways to make it easier for development teams to do backports to supported versions.  Part of that work is creating MRs to stable branches after a bug has been fixed for the version currently in development.  Agents will generate these backport MRs, with the engineer steering and validating them. Backport MRs still follow the review requirements for [stable branches](/handbook/engineering/releases/stable_branches/), and security backports are always high risk.

### 5. Assist finding release documents

**Status:** In use

Release&Deploy team has extensive documentation at https://gitlab.com/gitlab-org/release/docs for knowledge sharing and guiding engineers how a code change makes it to different types of release. Using GitLab Duo Agentic Chat saves time for both stakeholders and Release&Deploy team members by reducing question&answer effort.

## Measuring impact

We track agent usage and AI spend for these use cases and investigate changes in them. We favor visibility over rationing: the goal is to understand where agents save time and where they do not, not to cap usage. We review agent usage and AI spend against cost per accepted change, alongside the measures on the [Delivery team metrics page](/handbook/engineering/infrastructure-platforms/gitlab-delivery/delivery/metrics/).

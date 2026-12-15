---
title: "Runner"
description: "The GitLab Runner team page."
---

## Vision

Our vision for GitLab Runner is that the runner's setup and day-to-day operations at scale be an almost zero-friction experience.

The [Environment Service](https://gitlab.com/gitlab-org/cluster-integration/gitlab-agent/-/blob/master/doc/specs/environment/README.md) is a GitLab Platform primitive. GitLab Runner provides its capacity.

## Mission

Our mission is to enable organizations to efficiently run GitLab CI/CD jobs on any computing platform and do so in an operationally efficient and highly secure way at any scale.

## Who We Are

Verify:Runner is made up of two teams:

- [CI Functions Platform](/handbook/engineering/devops/runner/ci-functions-platform/_index.md)
- [Runner Core](/handbook/engineering/devops/runner/runner-core/_index.md)

### CI Functions Platform

{{< team-by-manager-slug manager="nicole-williams" team="(Principal|Functions)" >}}

### Runner Core

{{< team-by-manager-slug manager="adebayo_a" >}}

### Runner Leadership

{{< team-by-manager-slug manager="nicole-williams" team="(Principal|Manager)" >}}

## How To Contact Us

Slack

- [`#runner_help`](https://gitlab.slack.com/archives/CBQ76ND6W)
- [`#g_runner_core`](https://gitlab.slack.com/archives/C09EDQXBMPH)
- [`#g_ci_functions_platform`](https://gitlab.slack.com/archives/C09HJ2UL9L4)

Requests for Help:
For customer support requests please [open an issue](https://gitlab.com/gitlab-com/request-for-help/-/issues/new?issuable_template=SupportRequestTemplate-Runner) in the Request for Help project.

## Stable Counterparts

For a comprehensive list of counterparts, look at the [runner product categories](/handbook/product/categories/#runner-group).

## Technical Vision

The Runner Core and CI Functions Platform teams' priorities and technical roadmap are guided by the [Runner technical vision](/handbook/engineering/architecture/design-documents/runner_technical_vision/), an architectural blueprint defining how GitLab Runner will evolve to support effortless installation, configuration, and execution of CI/CD workloads at any scale.

## How We Work

### Prioritization Framework

Our team maintains a clear commitment to prioritizing and scheduling work based on several critical factors (in priority order):

- **Forced prioritization issues** (infradev, security, availability) receive immediate resource allocation as our highest priority. When a service we own exhausts its error budget, feature work stops until it is back within budget.
- **Critical Bug resolution** to maintain quality and reliability
- **Platform primitive features** that advance the [Runner technical vision](#technical-vision) and GitLab Runner's role as a capacity provider for the Environment Service
- **Technical debt reduction** to ensure sustainable development velocity, including funded time to fix fragile pipelines
- **Maintenance activities** that keep our systems healthy
- **Community contributions** that deliver value to our users and support contributor engagement

This framework guides our resource allocation decisions and ensures we maintain focus on what matters most to GitLab Runner's reliability, security, and continued evolution.

### Agentic Development

We build with agents by default:

- Every engineer uses agents to write, test and improve code instead of editing it by hand, and delegates complete, longer-running tasks (for example an entire refined issue, a test suite, or a dependency upgrade across Runner projects) to agents rather than only asking for suggestions.
- The engineer who steers the agent stays accountable for the change: its quality, security, reliability and rollout.
- EMs also use agents to deliver product-code improvements and own engineering delivery planning.

Team resources for working with agents:

- The [AI-Assisted Development Playbook](/handbook/engineering/workflow/ai-assisted-development/) is the shared R&D framework: autonomy levels, the harness and efficiency techniques.
- [`AGENTS.md`](https://gitlab.com/gitlab-org/gitlab-runner/-/blob/main/AGENTS.md) in the `gitlab-runner` project gives agents the codebase layout and coding standards.
- The [`release-manager` skill](https://gitlab.com/gitlab-org/ci-cd/runner-tools/releases/-/tree/main/.claude/skills/release-manager) in the releases project guides the release manager through feature freeze, the monthly release, backports, patch releases and fleeting plugin releases. It checks status and proposes each step. The release manager confirms every release action.
- The [issue triager](https://gitlab.com/gitlab-org/ci-cd/runner-tools/issue-triager) assesses new bug reports that have no severity, labels their severity and priority, and recommends closure where a rule in the [Runner Core Bug Triage Decision Matrix](/handbook/engineering/devops/runner/runner-core/bug-triage-matrix/) applies. It never replaces a label a person set.

### Service Ownership

Each team is moving to owning what it ships from first commit to production, including on-call for the services it runs:

- Teams own the quality, security, reliability and operability of their components, not only the code.
- Services we deploy ourselves use progressive rollout, feature flags and automated rollback.
- SRE partners with us on infrastructure, automation and reliability engineering, rather than operating our services for us.

## Shared Responsibilities

The Runner Core and CI Functions Platform groups operate autonomously but collaborate on specific responsibilities to distribute maintenance overhead.

### Releases

At the end of each iteration, we release Runner and associated projects. The release process is documented in the [releases project README](https://gitlab.com/gitlab-org/ci-cd/runner-tools/releases/-/blob/main/README.md).

We maintain a [list of released Runner versions](https://gitlab.com/gitlab-org/gitlab-runner/-/wikis/Released-runner-versions) in the Runner project wiki.

#### Release Manager Rotation

Each milestone, an automated issue is created in the [team-tasks project](https://gitlab.com/gitlab-com/runner-group/team-tasks/-/issues?sort=created_date&state=opened&first_page_size=100) assigning one engineer as the release manager for that iteration. The automation is managed through the [team-tasks-release-rotation project](https://gitlab.com/gitlab-org/ci-cd/runner-tools/team-tasks-release-rotation).

Each generated issue contains detailed instructions for completing the release process. If the assigned team member will be out of office during their assigned release period, they are responsible for finding a replacement.

Release managers use agents to run and verify release steps. Any step that still needs manual work is a candidate for automation, and the release manager opens an issue for it.

### Maintenance Rotations

The Runner teams have weekly rotating maintenance assignments to ensure consistent coverage for support, triage, and community engagement activities.

#### How It Works

Each week, an automated issue is created in the [team-tasks project](https://gitlab.com/gitlab-com/runner-group/team-tasks/-/issues) with role assignments for the week. Team members are automatically rotated through different responsibilities to balance the workload and ensure everyone maintains familiarity with all aspects of team operations.

#### Responsibilities

Detailed instructions for each section can be found in the team task generator [issue template](https://gitlab.com/gitlab-org/ci-cd/runner-tools/runner-team-task-issue-generator/-/blob/main/template.md?ref_type=heads).

| Task | Description |
| ------ | ------ |
|    **🐛 Bug Wrangler 🤠**     |   Responsible for triaging incoming bugs to ensure they have appropriate severity and priority labels.     |
|   **🛟 Support & Security Responder 🚒**     |    Responsible for monitoring, labeling and responding to incoming security vulnerabilities and support requests. You can find more details on our security review process on the team resources page.    |
|     **🥷 Merge Marauder 🏴‍☠️**    |    Responsible for ensuring community contributor merge requests receive timely attention.    |
|     **💬 Community Contribution Triager 📌**    |    Responsible for initial triage of new community contributions.    |

Rotation duties are agent-first: use agents to triage and label bugs, investigate support requests and security reports, and review and move community contributions forward. The team member on rotation stays accountable for the decisions and responses.

#### Finding Your Assignment

Check the current week's issue in the [team-tasks project](https://gitlab.com/gitlab-com/runner-group/team-tasks/-/issues) to see your assignment. Issues are automatically created each Monday with the week's rotation schedule and include checkboxes for tracking completion of duties throughout the week.

## Team Resources

See [dedicated page](/handbook/engineering/devops/runner/team-resources/#overview).

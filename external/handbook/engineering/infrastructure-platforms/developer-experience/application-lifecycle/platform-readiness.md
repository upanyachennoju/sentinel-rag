---
title: "Developer Experience: Application Lifecycle / Platform Readiness"
description: "The Platform Readiness team owns the processes, requirements, automation, and infrastructure used to assess whether GitLab features and capabilities are ready for reliable operation across all deployment environments."
---

The Platform Readiness team owns the processes, requirements, automation, and infrastructure used to assess whether GitLab features and capabilities are ready for reliable operation across deployment environments. Its flagship project is the [Platform Readiness Enablement Process (PREP)](../../production/prep.md).

## Overview

Where the other Application Lifecycle teams build the tooling that _deploys and operates_ GitLab, Platform Readiness builds the capability that _decides whether something is ready to be deployed and operated_ in the first place. Readiness at GitLab is a cross-cutting concern: the same feature can be safe on GitLab.com and unsafe on Self-Managed, and those gaps have historically surfaced late, after timelines were committed and sometimes after rollout. This team exists to catch them early and consistently.

We treat readiness as a system rather than a review step. The team owns the standard (what "ready" means, expressed as maintainable requirements), the process that applies it, the automation that scales it, and the infrastructure that runs it. Our direction is to move readiness assessment from expert-mediated, per-feature review toward an evidence-based, largely automated capability embedded in the GitLab development lifecycle, without removing human judgment from the decisions that need it.

### We own PREP; We are not PREP

This distinction matters for how teams engage with us. PREP is the _process_ GitLab uses to evaluate feature readiness, and it has its own [PREP handbook page](../../production/prep.md) aimed at feature teams performing an assessment. Feature Readiness is the _team_ that owns, operates, and evolves that process along with the requirement model, automation, and supporting infrastructure behind it. If you are running an assessment, start with the PREP page. If you are contributing requirements, changing the process, or asking about the roadmap, this is the team.

## What we own

- **Processes.** The PREP assessment process end to end, including the GA readiness gate, the evaluation and governance workflows that keep requirements current, and the quality control that measures whether assessments are accurate and useful. See the [PREP architecture](../../../architecture/design-documents/prep/_index.md) for the process design.
- **Requirements.** The platform requirement model and its knowledge base: the schema, the requirement lifecycle, and the integration of requirements contributed by Infrastructure Platforms domains and Security into a single shared model.
- **Automation.** The agentic assessment workflow and its orchestration, the Requirements Agent that supports requirement authoring, and the metrics and monitoring that report on readiness across the organization.
- **Infrastructure.** The repositories, pipelines, and tooling that run assessments, publish results, and keep the requirement knowledge base and automation operable.

## What we do not own

Readiness is collaborative, and the boundaries are deliberate:

- **Feature teams own their assessments** and the implementation evidence behind them (containers, charts, configuration, documentation). We provide the process, requirements, and tooling; we do not complete assessments on a team's behalf.
- **Platform and security teams own their requirement content.** They are the authority on whether a requirement is current, applicable, and correctly stated. We own the model those requirements live in, not the domain truth inside them.
- **Deployment tooling belongs to our sibling teams.** [Lifecycle Management](lifecycle-management.md) owns the Helm chart, platform charts, Operator, and Bridge; [Instance Configuration](instance-configuration.md) owns the configuration experience. We assess readiness across the environments those teams enable; we do not own the deployment tooling itself.
- **Architectural Guidelines and the Product Lifecycle** are adjacent processes we connect to and consume from, not ones we govern.

## Working with the team

For the shared Application Lifecycle intake and the general request-for-help process, see the [Application Lifecycle page](_index.md). Beyond that, the common ways teams engage with Platform Readiness are:

- **Running a readiness assessment on a feature.** Follow the [PREP handbook page](../../production/prep.md) and the [readiness project](https://gitlab.com/gitlab-org/architecture/readiness) README. A completed and approved PREP is needed before a feature can be promoted to GA.
- **Contributing or updating a requirement.** Platform and security domains extend the shared requirement model rather than maintaining separate checklists. Reach out before authoring a new requirement so we can help with placement and avoid duplication.
- **Process or roadmap questions.** Ask in `#prep-support` for assessment and process questions, or `#g_application_lifecycle` for team-level topics.

## Projects and resources

Work happens in the open under the [`gitlab-com/gl-infra/prep`](https://gitlab.com/gitlab-com/gl-infra/prep) group. Key entry points:

- **PREP process (for feature teams):** [PREP handbook page](../../production/prep.md) and the [readiness project](https://gitlab.com/gitlab-org/architecture/readiness) (templates, examples, and the current checklist-driven assessment).
- **PREP Hub:** [`prep/meta`](https://gitlab.com/gitlab-com/gl-infra/prep/meta) — team issue tracker and architectural decisions.
- **Requirement model and domain knowledge base:** the requirement schema and the body of platform requirements the assessment evaluates against.
- **Automation:** [`prep/workflows`](https://gitlab.com/gitlab-com/gl-infra/prep/workflows) — the agentic assessment workflow and supporting tools.

## Team members

The following people are members of the team:

{{< team-by-manager-slug manager="cjwilburn" team="Platform Readiness">}}

Product Manager: [Martin Brümmer](https://gitlab.com/mbruemmer)

## Stakeholders and cross-functional partners

- **Feature and product teams** — the primary consumers of readiness assessments.
- **Platform teams (Infrastructure Platforms domains)** — own and contribute Platform Requirements and act as reviewing stakeholders at the GA gate.
- **Security** — a first-class contributor of requirements and a reviewing stakeholder.
- **Theseus / Developer Experience** — the internal developer-platform direction that treats readiness as code; our requirement model is the layer that work anticipates.
- **AI Frameworks and AI Foundations / Duo Agent Platform** — the platform our automation runs on; we are a demanding first customer.
- **Architecture Board** — owns the Architectural Guidelines PREP consumes as resolution guidance.

---
title: "Duo-First Development"
---

## Overview

Development Standards define how we work as engineers at GitLab. These standards establish expected practices, workflows, and tools that help us maintain quality, consistency, and efficiency across our codebase.

Our development standards are informed by our values, customer feedback, and data on what improves our productivity and the quality of our work. As you apply these standards to your work, please keep in mind the [best practices for communicating when using generative AI tools](/handbook/communication/#communicating-when-using-generative-ai-tools).

At GitLab, engineers use agents to write, test, and improve code. Rather than asking an agent for single steps, delegate complete tasks, including longer-running ones, and spend your time steering the agent, checking its work, and owning the result.
Editing code by hand is the exception, for specific changes that it would be uneconomical to use an agent for.

For the broader framework — autonomy levels, maturity assessment, the harness pattern, and efficiency techniques — see the [AI-Assisted Development Playbook](/handbook/engineering/workflow/ai-assisted-development/).

## Standard Development Practices

All team members are expected to use Duo and other agents for these use cases as part of our standard development practice:

### 1) Issue and Epic Creation

Always generate issues using Duo, with cross-references to similar issues to reduce duplication.

### 2) MR Generation

Assign the issue to an agent, such as the Duo Developer flow, and let it carry the change through to a merge request, including the tests and the MR description. Steer it with clear goals and context, and have it address review comments. Do not start by drafting the code by hand.

### 3) Code Review

Duo review should run automatically on every MR. Work with an agent to address its findings before anyone else reviews it.
How much human review follows depends on the risk of the change, as set out in the [Code Review Guidelines](/handbook/engineering/workflow/code-review/):

- **Low risk:** changes not affected by compliance controls such as SOX merge automatically once Duo findings are addressed and all required checks are green.
- **Medium risk:** one human reviewer.
- **High risk** (database schema, authentication, billing, secrets, customer data, public API contracts): a second, independent reviewer. Ask Duo for focused summaries first to help that reviewer, for example "Outline the database-specific implications for the database reviewer".

Code in SOX scope follows its own segregation-of-duties controls.

### 4) Tests

The agent writes the tests together with the change. Every MR must pass the required checks: a green pipeline, clean security scans, close to 100% coverage of changed lines, and functional tests for any new behavior.

### 5) Documentation Generation

Use Duo to generate technical and marketing documentation with specialized skillsets, making it the standard for all documentation updates. Consider doing this before any work has started as part of spec-driven development, then moving on to TDD.

## Our Goal

Our goal is to be a true customer zero of our own product. Every R&D team uses the internal Software Factory for its own work, and reports what it finds as bugs, feedback, or merge requests. Please use [this issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/636766) to share your experiences.

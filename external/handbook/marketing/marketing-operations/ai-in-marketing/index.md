---
title: "AI in Marketing"
description: "How Marketing team members submit AI ideas, share skills and plugins in the AI Marketplace, and request MCP or API connections in Claude, and who owns Marketing's AI work."
---

## Overview

This page covers what Marketing team members ask about most:

1. [Submit an AI idea](#submit-an-ai-idea)
1. [Add a skill or plugin to the AI Marketplace](#add-a-skill-or-plugin-to-the-ai-marketplace)
1. [Request an MCP or API connection in Claude](#request-an-mcp-or-api-connection-in-claude)
1. [Roles and responsibilities](#roles-and-responsibilities): who owns, builds and approves Marketing's AI work

All of it follows GitLab's [Hub & Spoke & Hub](/handbook/eta/ai/strategy/hub-and-spoke/) model. Enterprise AI owns the platforms, governance and security review. Marketing's [AI Transformation Owner (ATO)](/handbook/eta/ai/strategy/hub-and-spoke/ato/) owns which Marketing problems we solve with AI, and in what order.

Questions? Ask in [#ai-in-marketing](https://gitlab.slack.com/archives/C07GGMS6C57) on Slack.

## Submit an AI idea

Use this for a new use case, project work, or a problem you think AI could solve for your team or more. Every idea starts as a message to Claude in [#ai-in-marketing](https://gitlab.slack.com/archives/C07GGMS6C57), and the Marketing ATO triages it. Ideas go to the ATO first, never straight to Enterprise AI. For help with your own prompts or Claude setup, ask in the channel instead: the intake is for ideas that help a team.

```mermaid
%%{init: { "fontFamily": "GitLab Sans" }}%%
flowchart LR
    accTitle: How a Marketing AI idea moves through intake
    accDescr: A team member tags Claude in the ai-in-marketing Slack channel and Claude interviews them in a thread. The Marketing ATO reviews it, scores it, and decides whether it needs engineering. Ideas that need engineering go to the team that will build them, and that team creates the issue, which is the formal approval.

    A[Tag Claude in #ai-in-marketing] --> B[Claude interviews you in the thread]
    B --> C{ATO: ready for scoring?}
    C -->|No| D[Rework or table]
    C -->|Yes| E[ATO scores it and posts the result]
    E --> F{Needs engineering?}
    F -->|No| G[You or the ATO build it]
    F -->|Yes| H[Buy or build decision]
    H --> I[Receiving team creates the issue]
```

1. **Tag `@Claude` in [#ai-in-marketing](https://gitlab.slack.com/archives/C07GGMS6C57)** in a new message, with your idea in your own words. Claude replies in a thread, and the whole request stays in that thread.
1. **Describe the problem, not the tool.** Claude asks, a few questions at a time, what goes wrong today, how the work is done now, the impact if nothing changes, the systems involved, and your timeline. Ideas with numbers attached are easier to prioritize, and "I don't know" is an acceptable answer.
1. **Check the summary and reply `submit`.** Claude posts your answers on one screen. Correct anything that's wrong, then reply `submit` to send it to the ATO.
1. **The Marketing ATO reviews it within 2 business days.** They ask for changes, table it with a reason, or score it on value and feasibility and post the result in your thread.
1. **Decisions are posted in your thread.** Larger asks go to the Exec Sponsor first. If the idea needs engineering, the Director, Marketing Engineering & Operations decides whether to buy or build, and the work goes to Marketing Operations, Marketing Engineering, or Enterprise AI following [Who builds what](#who-builds-what). If it doesn't, you or the ATO build it.
1. **The receiving team creates the issue.** That is the formal approval, and its link is posted in your thread.

Bugs, security issues and platform feedback don't go through the intake. Post them in `#ent-ai-champions` on Slack.

**Learn more:**

- [Operating Rhythm: routing rules](/handbook/eta/ai/strategy/hub-and-spoke/operating-rhythm/#champion-model) for where each kind of request goes
- [AI Transformation Owner](/handbook/eta/ai/strategy/hub-and-spoke/ato/) for what the ATO owns

## Add a skill or plugin to the AI Marketplace

The AI Marketplace is where GitLab team members share Claude skills and plugins, and where everyone finds and installs them. A skill teaches Claude one task, done the same way every time. A plugin bundles related skills for a role, so one install gives you all of them.

Company-wide plugins live in the [`global/`](https://gitlab.com/gitlab-com/marketplace/-/tree/main/global) (internal) folder of the marketplace and are already installed for every team member. `/build-marketplace-skill` is one of them. A plugin belongs in `global/` only when it's for everyone at GitLab, such as brand, design system or search content. A skill that supports a Marketing process goes in Marketing's plugin, even if it looks like a general tool.

You can build skills for your own use without approval. Once a team will rely on one, it is shared process, so it goes through the marketplace and its review. See [Prompts are Process](/handbook/eta/ai/strategy/prompts-are-process/) for why.

```mermaid
%%{init: { "fontFamily": "GitLab Sans" }}%%
flowchart LR
    accTitle: How to add a skill to the AI Marketplace
    accDescr: Check the marketplace first. If nothing fits, build the skill with the build-marketplace-skill command in Claude, open a merge request, and the Marketing ATO reviews it. Once merged, it appears in the marketplace.

    A{Already in the marketplace?} -->|Yes| B[Install it, or add to it]
    A -->|No| C[Build it with /build-marketplace-skill]
    C --> D[Open a merge request]
    D --> E[Marketing ATO reviews]
    E --> F[Live in the marketplace within a day]
```

1. **Check what exists.** Browse the [AI Marketplace](https://marketplace.entai.gtlb.com/) (internal). If a plugin already does the job, install it or add your skill to it.
1. **Build it.** In Claude, type [`/build-marketplace-skill`](https://marketplace.entai.gtlb.com/#/explore/global%2Fmarketplace%2Fbuild-marketplace-skill). It checks for similar skills, sets up your plugin folder, helps you build the skill to marketplace standards, and opens the merge request.
1. **Open a merge request** in the [AI Marketplace repository](https://gitlab.com/gitlab-com/marketplace) (internal).
1. **Review.** The Marketing ATO reviews skills in the `marketing/` directory. New plugins, and higher-impact components such as MCP servers, hooks and agents, also need review from the AI Marketplace maintainers.
1. **Publish.** Once merged, it appears in the AI Marketplace within a day.

Have an idea for a skill but won't build it yourself? [Open an issue in the marketplace](https://gitlab.com/gitlab-com/marketplace/-/issues/new?issuable_template=Plugin%20or%20skill%20idea) (internal) with the **Plugin or skill idea** template.

**Learn more:**

- [Claude Skills and Plugins Contribution Guide](https://internal.gitlab.com/handbook/eta/ent-ai/claude-skills) (internal)
- [AI Marketplace contributing guide](https://gitlab.com/gitlab-com/marketplace/-/blob/main/CONTRIBUTING.md) (internal) for templates, conventions and review routing
- [Prompts are Process](/handbook/eta/ai/strategy/prompts-are-process/)

## Request an MCP or API connection in Claude

A connector (an MCP server or API connection) lets Claude read from or act in another tool, such as Salesforce or Marketo. Claude admins add connectors centrally and decide which roles can use each one, so you can't add one for your team yourself.

```mermaid
%%{init: { "fontFamily": "GitLab Sans" }}%%
flowchart LR
    accTitle: How to request a connector in Claude
    accDescr: Check whether the connector already exists. If it does, use it in Claude. If not, tag Claude in the ai-in-marketing Slack channel with a data or access request. The Marketing ATO takes it to Enterprise AI as an admin request, with security review if the tool is not already approved.

    A{Already available?} -->|Yes| F[Use it in Claude]
    A -->|No| B[Tag Claude in #ai-in-marketing: data or access request]
    B --> C[Marketing ATO takes it to Enterprise AI]
    C --> D[Security review, if the tool is new]
    D --> E[Admin adds the connector]
```

1. **Check it doesn't already exist.** Look at the connectors already available to you in Claude, and check the [AI Marketplace](https://marketplace.entai.gtlb.com/) (internal) for a plugin that already does the job.
1. **Tag `@Claude` in [#ai-in-marketing](https://gitlab.slack.com/archives/C07GGMS6C57)** and say it's a data or access request. Name the tool, the data Claude would read or change, and the task it would help with.
1. **The Marketing ATO takes it forward** to Enterprise AI as an admin request.
1. **New tools need security review first.** If the tool, or the AI feature you want to use, isn't already approved in the [Tech Stack](https://techstack.gtlb.com/) (internal), it goes through security and privacy review before it can be connected. Your ATO will tell you if that applies.

Don't add an unreviewed MCP server to Claude Code yourself, because it skips that review. Claude is approved for Orange data and below, so don't request a connector that would bring Red data into Claude.

**Learn more:**

- [Claude at GitLab](/handbook/eta/ai/tools/claude/) for what Claude is approved for
- [Data Classification Standard](/handbook/security/policies_and_standards/data-classification-standard/)

## Roles and responsibilities

Marketing owns *what* AI work gets done and *why*. Enterprise AI owns *how* it is built and governed. This section applies the [Hub & Spoke & Hub](/handbook/eta/ai/strategy/hub-and-spoke/) model to Marketing, so every AI request has one owner, one builder and one approver.

### Roles

| Role | Owns | Does not own |
|---|---|---|
| **VP, Growth Marketing** (Exec Sponsor) | Marketing's AI priorities and the business metrics AI work is measured against. Approves larger or cross-functional asks before resources are committed. Champions Marketing's AI work with the exec team. | Day-to-day triage or technical approach |
| **Director, Enterprise AI** (Platform Hub lead) | The company's approved AI tools and shared components (plugins, skills, MCP connectors), tooling choices, standards and best practice. Security, data and governance review. Assigns the Enterprise AI Engineer to Marketing and owns cross-functional builds. | Use-case prioritization inside Marketing |
| **Director, Marketing Engineering & Operations** (function delivery lead) | Manages the ATO, Marketing Engineering and Marketing Operations. Allocates their capacity to the AI roadmap and settles build-ownership calls. | Platform, tooling or governance decisions |
| **[Marketing AI Transformation Owner (ATO)](/handbook/eta/ai/strategy/hub-and-spoke/ato/)** (Spoke) | Marketing's AI roadmap: qualifies and prioritizes use cases, checks what already exists, recommends a builder, gates in-function builds, triages requests, selects Champions, runs office hours, and reports value to the Exec Sponsor. | The platform, tooling choices, or building everything personally |
| **Marketing Engineering** (primary in-function builder) | Builds and maintains AI solutions in the Marketing ecosystem: skills, plugins, agents and integrations. Takes on technically complex builds in Marketing Operations' tools when asked. Supports what it builds. | — |
| **Marketing Operations** (martech and process owner) | Configuration, data access and integration approvals for the [martech tools it administers](/handbook/marketing/marketing-operations/#marketing-technology-stack). Builds AI within those tools. Owns the marketing processes the ATO redesigns. | — |
| **Enterprise AI Engineer** (Hub builder assigned to Marketing) | Scouts and prototypes use cases with the ATO. Builds cross-functional solutions and supports what it builds. | — |
| **Champions** | One per Marketing sub-team. Surface use cases, pilot, coach teammates and report bugs. | — |

### Who builds what

The Director, Marketing Engineering & Operations assigns a builder using this rule. Enterprise AI sets the technical approach in every case. Before any build, the ATO checks what already exists.

| If the work is… | Builder | Consulted |
|---|---|---|
| Inside a martech tool Marketing Operations owns | Marketing Operations | Marketing Engineering, if technically complex |
| Within the Marketing ecosystem, beyond one Marketing Operations tool | Marketing Engineering | Marketing Operations, Enterprise AI Engineer |
| Cross-functional (Marketing plus other departments) | Enterprise AI Engineer | Marketing Engineering, Marketing Operations |

### RACI

Each activity has exactly one Accountable. **R** = does the work · **A** = approves and owns the outcome · **C** = gives input · **I** = kept informed.

| Activity | VP, Growth Marketing | Director, Enterprise AI | Director, Mktg Eng & Ops | Marketing ATO | Marketing Engineering | Marketing Operations | Enterprise AI Engineer |
|---|---|---|---|---|---|---|---|
| Set Marketing AI priorities and success metrics | A | I | C | R | | | |
| Own and prioritize the Marketing AI roadmap | C | I | C | A/R | C | C | |
| Approve larger or cross-functional asks | A | C | C | R | | | |
| Allocate Mktg Eng and Marketing Operations capacity | I | | A/R | C | | | |
| Define technical approach and best practice | | A | C | C | C | C | R |
| Platform and tooling choices | | A/R | C | C | C | | |
| Security, data and governance review | | A/R | I | I | C | C | |
| Build within Marketing Operations-owned martech tools | | I | A | I | C | R | C |
| Build within the Marketing ecosystem | | I | A | I | R | C | C |
| Build cross-functional solutions | I | A | C | C | C | C | R |
| Gate in-function builds for alignment | | C | I | A/R | I | I | |
| Martech data access and integration approvals | | C | A | I | C | R | |
| Redesign marketing processes with AI | I | | A | R | C | C | C |
| Select Champions | | | C | A/R | C | C | |
| Report value | I | C | C | A/R | | | |

### Escalation

- **Use-case requests** go to the ATO, never straight to Enterprise AI. See [Submit an AI idea](#submit-an-ai-idea).
- **Bugs, security issues and platform outages** go straight to Enterprise AI, in `#ent-ai-champions` or through Serval.
- **Build-ownership or capacity disputes** go to the Director, Marketing Engineering & Operations, then the Exec Sponsor.

This section is reviewed each quarter, or when team structure changes.

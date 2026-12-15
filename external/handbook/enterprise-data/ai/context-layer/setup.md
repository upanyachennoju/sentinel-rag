---
title: "Context Layer Setup"
description: "How to set up Claude Desktop, Claude Code, or OpenCode to ask business questions through the GitLab AI Context Layer"
---

You can use the [AI Context Layer](/handbook/enterprise-data/ai/context-layer/) from Claude Desktop, Claude Code, or OpenCode. All three let you ask business questions in plain language and get answers built on governed GitLab data. Claude Desktop is the simplest option for most team members. Claude Code and OpenCode suit team members who already work in the terminal. Claude Code works from any directory, so you do not need a clone of the analytics repository. To use Claude Code, follow the [Claude Code setup](#claude-code-setup).

## Prerequisites

1. **A Snowflake account.** Request Snowflake access through [Lumos](/handbook/security/corporate/systems/lumos/ar/).
1. **The right role.** Apply for **Analyst**, or **Analyst Safe** if you need access to material non public information. Do not choose a custom user, because that delays the request.
1. **Designated insider status, for Analyst Safe.** With Analyst Safe you become a [designated insider](/handbook/legal/publiccompanyresources/#designated-insiders). See [SAFE data](/handbook/enterprise-data/platform/safe-data/) for what that means.

## Claude Desktop setup

Claude Desktop menu names can change. If a step below does not match the app, look for these three names instead: the **Snowflake** connector, the **ETA - Enterprise Data** plugin, and the `snowflake-query-guidance` skill.

### Step 1: Install or update Claude Desktop

1. Download or update the [Claude Desktop app](https://claude.ai/download).
1. Sign in with your GitLab email address through SSO.
1. Confirm you are on the latest version.

> **Note:** Keep Claude Desktop up to date. An outdated version can fail to complete the Snowflake SSO login.

You can also use the skill from the web at [claude.ai](https://claude.ai/new), but the desktop app gives the best experience.

### Step 2: Connect the Snowflake connector

1. Open Claude Desktop and select **Cowork**, then **Customize**.

   ![Claude Desktop left navigation with Cowork and Customize highlighted](/images/enterprise-data/ai/context-layer/claude-cowork-customize.png)

1. Select **Connectors** and search for Snowflake. Choose the **Snowflake** connector with type **Web**, then select **Connect**.

   ![Connectors list filtered to the Snowflake connector](/images/enterprise-data/ai/context-layer/claude-connectors-search.png)

1. Log in through **Okta SSO** when prompted.
1. Confirm the connector shows as **Connected**. Claude can now run queries.

   ![Snowflake connector showing Connected](/images/enterprise-data/ai/context-layer/claude-snowflake-connected.png)

> **Note:** The Okta login is tied to your Okta and Snowflake session length. When your session expires, Claude prompts you to log in again, so expect to see the Okta window regularly.

### Step 3: Enable the ETA, Enterprise Data plugin

1. In **Cowork**, open **Customize** and select **Plugins**.
1. Find the ETA, Enterprise Data plugin in the list (its label in the app is **ETA - Enterprise Data**) and open it.

   ![Plugins list with the ETA, Enterprise Data plugin highlighted](/images/enterprise-data/ai/context-layer/claude-plugins-eta.png)

1. Turn the plugin on with the toggle.
1. Confirm that `/snowflake-query-guidance` is listed under **Skills**.

   ![ETA, Enterprise Data plugin enabled with snowflake-query-guidance listed under Skills](/images/enterprise-data/ai/context-layer/claude-plugin-toggle.png)

### Step 4: Ask a question

Start a new task and ask a question in one of two ways:

1. Type `/snowflake-query-guidance` followed by your question.
1. Ask a natural language data question. Claude invokes the skill automatically when the question is about GitLab data.

![Example answer to a business question, with figures redacted](/images/enterprise-data/ai/context-layer/claude-example-answer.png)

## Claude Code setup

### Claude Code prerequisites

1. Snowflake access with the Analyst or Analyst Safe role (see [Prerequisites](#prerequisites)).
1. Claude Code installed and signed in. Follow the [Claude Code section of Agent Setup](/handbook/enterprise-data/ai/agent-setup/#claude-code-setup).
1. Claude Desktop installed, because you enable the plugin there in Step 2.

### Step 1: Connect to Snowflake with the Snowflake CLI

Claude Code queries Snowflake through the [Snowflake CLI](/handbook/enterprise-data/platform/snowflake/snowflake-cli/) (`snow`). If the CLI is not set up yet, follow the [Snowflake CLI](/handbook/enterprise-data/platform/snowflake/snowflake-cli/) page and the [Snowflake CLI section of Agent Setup](/handbook/enterprise-data/ai/agent-setup/#snowflake-cli). The CLI reads its connection from `~/.snowflake/config.toml`.

Confirm the connection works before you continue:

```bash
snow connection test
```

### Step 2: Enable the ETA, Enterprise Data plugin

1. In Claude Desktop, enable the ETA, Enterprise Data plugin by following [Claude Desktop Step 3](#step-3-enable-the-eta-enterprise-data-plugin).
1. Start Claude Code and run `/skills`.
1. Confirm that `ent-data:snowflake-query-guidance` is listed.

> **Note:** In Claude Code, the plugin's skills appear with the `ent-data:` prefix. If the skill is not listed, see [Troubleshooting](#troubleshooting).

### Step 3: Ask a question

Start Claude Code in any directory and ask a question in one of two ways:

1. Type `/ent-data:snowflake-query-guidance` followed by your question.
1. Ask a natural language data question. Claude Code invokes the skill automatically when the question is about GitLab data.

## OpenCode setup

### OpenCode prerequisites

1. Snowflake access with the Analyst or Analyst Safe role (see [Prerequisites](#prerequisites)).
1. A local clone of the [analytics repository](https://gitlab.com/gitlab-data/analytics).

### Step 1: Install OpenCode

Install and configure OpenCode by following the [OpenCode section of Agent Setup](/handbook/enterprise-data/ai/agent-setup/#opencode-setup). The [internal OpenCode setup guide](https://internal.gitlab.com/handbook/ai-security-at-gitlab/guides/setup-guides/opencode-setup/) has the full details.

### Step 2: Connect to Snowflake with the Snowflake CLI

OpenCode queries Snowflake through the [Snowflake CLI](/handbook/enterprise-data/platform/snowflake/snowflake-cli/) (`snow`). The analytics repository's `admin/onboarding_script.zsh` installs the CLI and writes `~/.snowflake/config.toml`. If you ran it during onboarding, the CLI is already set up. Otherwise, follow the [Snowflake CLI](/handbook/enterprise-data/platform/snowflake/snowflake-cli/) page and the [Snowflake CLI section of Agent Setup](/handbook/enterprise-data/ai/agent-setup/#snowflake-cli).

Confirm the connection works before you continue:

```bash
snow connection test
```

### Step 3: Add the `snowflake-query-guidance` skill

The skill source is [`marketplace-sync/snowflake-query-guidance/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/marketplace-sync/snowflake-query-guidance) in the analytics repository. OpenCode does not find it there on its own, so link it into your skills directory.

1. Set up the canonical skills directory, `~/agents/skills`, and point OpenCode at it by following the [`data-team-agentic-skills` README](https://gitlab.com/gitlab-data/data-team-agentic-skills). If you already use the team's shared skills, this is done.
1. Link the skill into that directory. Replace the path with the location of your clone.

   ```bash
   ln -sfn ~/repos/analytics/marketplace-sync/snowflake-query-guidance ~/agents/skills/snowflake-query-guidance
   ```

1. Keep your clone's `master` up to date. The link points at your local copy, so `git pull` is how you get skill updates.

### Step 4: Ask a question

Start OpenCode and ask a data question in the session. OpenCode invokes the skill when the question is about GitLab data, or you can type `/snowflake-query-guidance` followed by your question.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The Okta SSO window for Snowflake never completes, or fails, even though the connection flow starts | Claude Desktop is out of date | Update Claude Desktop to the latest version, then connect again |
| Claude returns SQL and says it cannot run the query because no Snowflake tool is connected | The Snowflake connector is not connected | Use the in chat button to connect to Snowflake, or connect it from **Customize**, **Connectors**, and complete the Okta login |
| Claude or OpenCode asks you to log in through Okta again | Your Okta and Snowflake session expired | Complete the Okta login. This is expected and follows your session length |
| `/snowflake-query-guidance` is not listed in Claude Desktop | The ETA, Enterprise Data plugin is off | Turn the plugin on in **Customize**, **Plugins** |
| `ent-data:snowflake-query-guidance` is not listed under `/skills` in Claude Code | The plugin is off in Claude Desktop, or Claude Code has not picked it up yet | Confirm the plugin is on in Claude Desktop, then restart Claude Code |
| The agent says your role lacks access to an object | Your Snowflake role does not have access to that table or view | Request the access you need through [Lumos](/handbook/security/corporate/systems/lumos/ar/) |
| Claude Code or OpenCode returns an insufficient privileges error from Snowflake | The role in your `~/.snowflake/config.toml` connection lacks access to the object, or is not your Analyst or Analyst Safe role | Check the role in the connection, then request any missing access through [Lumos](/handbook/security/corporate/systems/lumos/ar/) |
| `snow connection test` fails | The Snowflake CLI is not installed or `~/.snowflake/config.toml` is missing or wrong | Follow the [Snowflake CLI](/handbook/enterprise-data/platform/snowflake/snowflake-cli/) page, then test again |
| OpenCode does not use `snowflake-query-guidance` | The skill is not linked into your skills directory | Repeat [Step 3](#step-3-add-the-snowflake-query-guidance-skill) and confirm `ls -la ~/agents/skills/` shows the link |

## Usage guidance

### Ask good questions

1. **Be specific.** Name the metric, the period and the breakdown you want, for example "`<metric>` by `<dimension>` for this fiscal quarter".
1. **Ask what data can answer.** The Context Layer answers questions about governed data. It does not guess at causes the data does not record.
1. **Stay within the covered domains.** If a question is outside them, the agent says so and lists the domains it covers. To see them yourself, see [Available domains](/handbook/enterprise-data/ai/context-layer/#available-domains).
1. **Expect clarifying questions.** When a question has more than one reasonable meaning, the agent asks which one you mean instead of guessing.
1. **Check the period.** Every figure comes with the period it covers. Confirm it matches what you meant.

> **Note:** Quarters are fiscal by default. GitLab's fiscal year runs from February 1 to January 31 and is named for the calendar year it ends in, so Q1 is February to April and Q2 is May to July.

### Starter questions

These question shapes work in any domain. Replace the placeholders with the metrics and dimensions your domain covers.

| Question shape | Example |
|---|---|
| Single metric | What was `<metric>` last month? |
| Metric by dimension | Break down `<metric>` by `<dimension>` for this fiscal quarter |
| Period comparison | How does `<metric>` this quarter compare with the same quarter last year? |
| Target or pacing | Are we on track against the `<metric>` target, and which `<dimension>` are behind? |
| Definition | How is `<metric>` defined, and what does it exclude? |

For real questions that a domain answers, open its file in the [`test_cases/`](https://gitlab.com/gitlab-data/analytics/-/tree/master/agents/evals/snowflake_query_guidance/test_cases) folder of the eval harness. Each case is a question the domain is tested against.

## Next steps

1. To understand how the Context Layer works, read the [AI Context Layer overview](/handbook/enterprise-data/ai/context-layer/).
1. To add a business area, follow the [Add a Domain Guide](/handbook/enterprise-data/ai/context-layer/add-a-domain/).

---
title: Duo CLI
description: "We are building an intelligent command-line interface that brings GitLab Duo's AI capabilities directly to developers' terminals, enhancing productivity through natural language interactions with GitLab's DevSecOps platform."
---

## Overview

The Duo CLI functional team is part of the [Developer Clients group](/handbook/engineering/ai/ai-clients/developer-clients/) within the [AI Clients stage](/handbook/engineering/ai/ai-clients/).

For shared planning processes, workflow boards, useful links, and dashboards, see the [Developer Clients group page](/handbook/engineering/ai/ai-clients/developer-clients/).

## Public Docs

[GitLab Duo CLI documentation](https://docs.gitlab.com/user/gitlab_duo_cli/)

---

## 👨‍💻 Team Members

{{< group-by-slugs aelhusseiny tomasvik  elwyn-gitlab  mltheuser.gitlab ametke-jimenez andrei.zubov alexandergolubev >}}

### Stable Counterparts

The following people are [stable counterparts](/handbook/leadership/#stable-counterparts) of the Duo CLI team:

{{< group-by-slugs james.casey ychen16 >}}

---

## 💬 Slack

- **Team channel:** [#f_duo_cli](https://gitlab.enterprise.slack.com/archives/C09GLR7UK0D)
- **Public stage channel:** [#s_ai-clients-questions](https://gitlab.enterprise.slack.com/archives/C058YCHP17C)

---

## 💻 Scope

The Duo CLI team is focused on developing GitLab Duo CLI as an AI-powered command-line interface that enables developers to interact with GitLab's DevSecOps platform using natural language. Our goal is to streamline developer workflows by bringing AI-powered assistance directly to the terminal, where developers spend much of their time.

---

## 🔗 Active Work, Resources & Links

### Development Resources

- **Repository**: [GitLab Language Server — CLI package](https://gitlab.com/gitlab-org/editor-extensions/gitlab-lsp/-/tree/main/packages/cli?ref_type=heads)
- **Issue Tracker**: [Duo CLI Active Work](https://gitlab.com/groups/gitlab-org/-/boards/9839597?epic_id=3743089)
- **Epic**: [Duo CLI Development Epic](https://gitlab.com/groups/gitlab-org/-/epics/19070)

### Communication Channels

- **Slack**: [#f_duo_cli](https://gitlab.enterprise.slack.com/archives/C09GLR7UK0D)
- Or simply use [`/feedback`](https://docs.gitlab.com/user/gitlab_duo_cli/use/#slash-commands) command from duo cli to file a gitlab issue

### Issues' Labels

Check [AI Clients labeling guidance](/handbook/engineering/ai/ai-clients/#-how-we-label-issues-and-merge-requests)

---

### Getting Started

[Getting Started Guide](https://docs.gitlab.com/user/gitlab_duo_cli/#get-started)

To test the beta auto mode, see [Duo CLI auto mode (beta)](auto-mode/).

### GitLab as Customer Zero

GitLab is Duo CLI's customer zero. R&D teams use it as part of the internal Software Factory for their day-to-day work, so the bugs and friction GitLab team members hit are the first thing we fix before customers see them.

If you use Duo CLI at GitLab, use it for the work you'd normally do by hand and tell us where it falls short. MRs are welcome too. Workflows we especially want covered:

- **Code tasks**: Generation, explanation, refactoring, debugging, test writing
- **GitLab workflows**: MR reviews, issue analysis, CI/CD debugging, security reviews
- **Advanced scenarios**: Multi-file changes, architecture planning, large codebases

**Feedback Categories:**

- **Bugs**: Use bug template for crashes, errors, performance issues
- **Features**: Use feature template for missing capabilities or enhancements
- **Usability**: Report confusing workflows, unclear errors, documentation gaps
- **Success Stories**: Share what works well and productivity wins

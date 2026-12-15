---
title: "Create and self-review MRs"
description: "Practices for creating merge requests that get fewer review comments and converge faster, with AI."
weight: 2
---

<!-- Generated from https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/2_create-mr-phase.md (release v1.0.1). Changes made here are overwritten by the next sync. -->

Owners: [@jotolo_gl](https://gitlab.com/jotolo_gl), [@narendran-kannan](https://gitlab.com/narendran-kannan).

Each card has a **Start here** step that you can do on your next MR. **Try this** gives the
practices, from the simplest to the most involved, and they work with any harness. **See it
done** shows how far others took them. The examples are alternatives, not a required tool set.
Labels show where an example needs care:

- *Personal*: not packaged for others. Read it as an idea to copy, or ask your agent to build a
  similar one for you.
- *Adapt before use*: published, but written for one person's setup or repo. Change the paths
  and repo details before you run it.
- *OpenCode* or *Claude Code*: works only in that harness.
- *Higher autonomy*: the tool pushes or posts without asking you. Adapt it so that it asks for
  your approval first.

> [!warning]
> **A skill, plugin or hook from someone else runs with your permissions.**
> It can run any command and read your tokens and files. Read it before you install it, pin a
> commit or an exact package version, and prefer the ones in your project's repo or published
> by GitLab. Do not install one only because a playbook links it.

## Contents

1. [My MRs get too many comments](#my-mrs-get-too-many-comments)
1. [The code is kind of correct, but does not make sense in context](#the-code-is-kind-of-correct-but-does-not-make-sense-in-context)
1. [I don't understand the implementation](#i-dont-understand-the-implementation)
1. [My MRs are too big](#my-mrs-are-too-big)
1. [My agent repeats the same search or the same mistake](#my-agent-repeats-the-same-search-or-the-same-mistake)
1. [I lose the thread between sessions](#i-lose-the-thread-between-sessions)
1. [My agent writes facts that are no longer true](#my-agent-writes-facts-that-are-no-longer-true)
1. [I want my screenshots automated](#i-want-my-screenshots-automated)
1. [It's difficult to write proper query plans](#its-difficult-to-write-proper-query-plans)
1. [Merge checks are red on trivial things](#merge-checks-are-red-on-trivial-things)
1. [Review rounds don't converge](#review-rounds-dont-converge)

## My MRs get too many comments

**Start here:** before you assign a reviewer, run a review in a fresh session with only the
issue and the diff.

**Signs**

- Each round finds new problems.
- Reviewers comment on things a tool could find.
- The MR needs three or more rounds.

**Try this**

1. **Keep the MR small.** Review quality drops on big MRs, for humans and for AI. See
   [My MRs are too big](#my-mrs-are-too-big).
2. **Review it yourself first.** Run a review in a fresh session or a subagent, with only the
   issue and the diff or MR. A reviewer that knows your reasoning tends to accept it. Have it end
   with what it suspected and cleared, with one line of evidence each, so you can see what it
   checked.
3. **Check each finding.** Open the code, prove correctness findings with a failing spec, and drop
   the wrong ones.
4. **Prove the new specs.** Run the new specs with the fix reverted, or on the base branch.
   Each one must fail there and pass with your change.
5. **Get Duo's approval.** Request GitLab Duo Code Review. Answer every Duo thread with a fix and
   its commit link, or with evidence that it is wrong. Resolve it after the reply. Then assign a
   human.
6. **Review with another model.** Run the same review on a model from a different vendor, or in a
   different harness, and compare the findings. Each model misses different things.

<details>
<summary>Example prompts</summary>

- Self-review: "Review this diff against the issue. You don't know why I made these choices.
  List each finding with file, line and a failure scenario. End with what you suspected and
  cleared, with one line of evidence each. Don't post anything."
- Prove: "For each correctness finding, write a spec that fails on this branch. Drop the findings
  you can't prove, and tell me which ones."
- Revert: "Revert the fix, run the new specs, and list any that still pass. Don't change files."

</details>

**See it done**

- **Duo first, then one human round.** [@jotolo_gl](https://gitlab.com/jotolo_gl) had Duo review
  his 155-line MR before any person saw it. Duo's two threads became query plans in the
  description and a failure-path spec. Duo approved, a human reviewer was assigned, and the MR
  merged after one round of comments.
- **A reviewer that quotes its rules.**
  [`gitlab-coding-principles`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/gitlab-coding-principles)
  (in the repo) maps the changed paths to the repo's distilled principles. Narendran's
  [`mr-reviewer`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/mr-reviewer.agent.md) agent quotes the rule
  it applies. *OpenCode, adapt before use.*
- **Filter the findings before you read them.**
  [`/pr-review-toolkit:review-pr`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/pr-review-toolkit),
  then Dima's [`/review-digest`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/review-digest/SKILL.md) drops
  the wrong findings. Kerri's [`review-swarm`](https://gitlab.com/kerrizor/review-swarm) runs a
  multi-lens review with a cold challenger. *Claude Code, adapt before use.*
- **Another vendor's model.** [@10io](https://gitlab.com/10io) adds an adversarial review from
  another vendor's model, through OpenCode headless, to the review gates.
  [@pedropombeiro](https://gitlab.com/pedropombeiro) found one model much better than another at
  catching edge cases.
- **A review loop that runs by itself.** One agent reviews, another addresses the findings, and
  the loop runs until the review is clean or hits a round cap. Use another model or harness for
  the reviewer than for the author, and read the result before anyone else sees it. David's
  [`/x-ar-implement`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/david-fernandez.md#writing-code) chains [`/feature-dev`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/feature-dev), [`/code-review xhigh`](https://code.claude.com/docs/en/code-review-local) and [`/verify`](https://code.claude.com/docs/en/skills#run-and-verify-your-app) from a plan step to a
  shipped MR. *Claude Code, personal.*

**Extensions (tools, skills, hooks, etc.)**

- [GitLab Duo Code Review](https://docs.gitlab.com/user/project/merge_requests/duo_in_merge_requests/):
  reviews the MR before a human does, and each Duo thread gets a fix or evidence (*built in*).
- [`gitlab-coding-principles`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/gitlab-coding-principles):
  maps the changed paths to the repo's distilled principles.
- @narendran-kannan's [`mr-reviewer`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/mr-reviewer.agent.md)
  agent: quotes the rule it applies (*OpenCode, adapt before use*).
- [`/pr-review-toolkit:review-pr`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/pr-review-toolkit):
  runs the review whose findings you then filter (*Claude Code*).
- @dmeshcharakou's [`/review-digest`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/review-digest/SKILL.md):
  checks every finding again on the exact commit and removes the wrong ones
  (*Claude Code, adapt before use*).
- @kerrizor's [`review-swarm`](https://gitlab.com/kerrizor/review-swarm): runs a multi-lens review
  with a cold challenger (*adapt before use*).
- @10io's [`/x-ar-implement`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/david-fernandez.md#writing-code): chains
  `/feature-dev`, `/code-review xhigh` and `/verify` from a plan step to a shipped MR
  (*Claude Code, personal*).
- @10io's [adversarial review gate](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/david-fernandez.md#checking-correctness-tests-security-and-performance):
  a model from another vendor reviews the change through
  [OpenCode headless](https://opencode.ai/docs/cli/) (*OpenCode, personal*).
- [`/feature-dev`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/feature-dev):
  reads the code and asks you questions before it builds (*Claude Code*).
- [`/code-review xhigh`](https://code.claude.com/docs/en/code-review-local): reviews the change at
  the `xhigh` effort level (*Claude Code*).
- [`/verify`](https://code.claude.com/docs/en/skills#run-and-verify-your-app): checks that the
  change works (*Claude Code*).

<details>
<summary>Details and links</summary>

- Duo first, then one human round: [gitlab-org/gitlab!269356](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269356), 155 lines in 4 files.

</details>

> [!warning]
> **Check that the other model is an [approved tool](https://internal.gitlab.com/handbook/ai-security-at-gitlab/ai-tool-catalog) for this code.**
> A second model or harness sends your diff to another vendor. Do not send confidential
> issues, security-fix MRs or customer data to a tool that GitLab has not approved for that
> data class.

## The code is kind of correct, but does not make sense in context

**Start here:** before the agent writes any code, ask it for a table of every place the change
touches: location, problem, fix.

**Signs**

- The reviewer asks "why here?" or "we already have X".
- The fix duplicates a helper or treats a symptom.

**Try this**

1. **Research first.** Have the agent map every place the change touches into a table. Each item
   becomes one MR with one reviewer focus.
2. **Read the latest code.** Have the agent read the sibling code and the latest default branch
   (`git show origin/master:<path>`), not a local checkout on an old branch or a tree with
   uncommitted experiments. A planner once cited local experiments as if they were on master.
3. **Ask "why?" until you reach the root cause.** The first fix often treats a symptom.
4. **Ask the questions up front.** Before an unattended run, have the agent ask every open
   question in one batch. During the run it decides the rest itself and writes each choice down
   as `Assumed: X because Y`, so you can check it afterwards.

<details>
<summary>Example prompts</summary>

- Research: "Before you write code, read `origin/master` and list every place this change
  touches, as a table: location, problem, fix. Name the existing helpers or patterns the fix
  should reuse."
- Questions: "Ask me every open question about this plan now, in one list. After that, decide
  the rest yourself and write each choice as `Assumed: X because Y`."

</details>

**See it done**

- **One table, three small MRs.** [@jotolo_gl](https://gitlab.com/jotolo_gl) had the agent map a
  Jira issue into a research table before writing code. Each of the three gaps it found became its
  own MR, the largest 98 lines. All three merged within a week, with 6 to 10 notes each.
- **A plan that interviews you.** Pedro's
  [`grill-me`](https://github.com/pedropombeiro/dotfiles/blob/6bd59a59f096495c42c858c79a6ab33f0c64a178/.agents/skills/grill-me/SKILL.md)
  challenges the plan. Kerri's read-only [`researcher`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/kerri-miller.md#b1-agents-one-orchestrator-many-specialists) agent investigates and proposes an approach,
  and never writes code, *personal*. The
  [`/feature-dev`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/feature-dev)
  plugin reads the code and asks you questions before it builds, *Claude Code*. The
  [Generate Workplan](https://docs.gitlab.com/user/work_items/workplan/) flow drafts a plan on the
  work item.
- **Decisions that outlive the session.** Eduardo's
  [decision logs](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/decisions)
  keep one log per workstream. *Claude Code, adapt before use.*

**Extensions (tools, skills, hooks, etc.)**

- [`git show`](https://git-scm.com/docs/git-show): reads a file from `origin/master` instead of a
  local checkout on an old branch.
- @pedropombeiro's
  [`grill-me`](https://github.com/pedropombeiro/dotfiles/blob/6bd59a59f096495c42c858c79a6ab33f0c64a178/.agents/skills/grill-me/SKILL.md):
  challenges the plan before the agent writes code (*personal*).
- @kerrizor's read-only
  [`researcher`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/kerri-miller.md#b1-agents-one-orchestrator-many-specialists) agent:
  investigates and proposes an approach, and never writes code (*personal*).
- [`/feature-dev`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/feature-dev):
  reads the code and asks you questions before it builds (*Claude Code*).
- [Generate Workplan](https://docs.gitlab.com/user/work_items/workplan/) flow: drafts a plan on
  the work item (*built in*).
- @eduardobonet's
  [decision logs](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/decisions):
  keep one log per workstream, so decisions outlive the session (*Claude Code, adapt before use*).

<details>
<summary>Details and links</summary>

- One table, three small MRs: [gitlab-org/gitlab!261507](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261507) (98 lines), [gitlab-org/gitlab!261514](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261514) (16 lines) and [gitlab-org/gitlab!261543](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/261543) (57 lines).

</details>

## I don't understand the implementation

**Start here:** ask the agent to explain the change, then ask "why" and "simpler" until you can
explain it to a peer in three sentences.

**Signs**

- You can't explain the change in three sentences.
- You can't answer a reviewer's question without asking the agent first.

**Try this**

1. **Keep the MR small enough to read in one sitting.** See
   [My MRs are too big](#my-mrs-are-too-big).
2. **Explain it before you assign it.** If you can't explain the change, don't assign a reviewer
   yet.
3. **Give the agent rules for the description:**
   - What and why, in two sentences. If it takes more, the MR may be doing two things.
   - How you verified it.
   - Where the reviewer should look closely. Write this sentence yourself.
   - Design choices, alternatives and plans go in `<details>` blocks.
   - A full markdown link for every MR and issue, never a bare `!123`.

<details>
<summary>Example prompts</summary>

- Explain: "Explain this change to me as if I had not seen it. Then tell me why each file
  changed."
- Follow-up: "I don't understand, explain it better and simpler."
- Describe: "Draft the MR description: what and why in two sentences, how it was verified, and
  the rest in `<details>` blocks. Leave a placeholder for where the reviewer should look. Don't
  create the MR."

</details>

**See it done**

- **Three short paragraphs.** [@jotolo_gl](https://gitlab.com/jotolo_gl)'s description of a Jira
  Connect fix states the defect, the fix and the existing code it mirrors, in three short
  paragraphs.
- **Description skills.** Narendran's
  [`mr-description`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/mr-description.SKILL.md) drafts from the
  diff and the plan step, *OpenCode, adapt before use*. Eduardo's
  [`/create-mr`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/create-mr)
  has you review the draft before the MR exists, *Claude Code, adapt before use*.

**Extensions (tools, skills, hooks, etc.)**

- @narendran-kannan's
  [`mr-description`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/mr-description.SKILL.md): drafts the MR
  description from the diff and the plan step (*OpenCode, adapt before use*).
- @eduardobonet's
  [`/create-mr`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/create-mr):
  has you review the draft description before the MR exists (*Claude Code, adapt before use*).

<details>
<summary>Details and links</summary>

- Three short paragraphs: [gitlab-org/gitlab!269356](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269356).

</details>

## My MRs are too big

**Start here:** put a size limit in your `AGENTS.md` or `CLAUDE.md`, for example 200 lines. When
a change would go over it, the agent stops and proposes a split.

**Signs**

- The diff is over 200 lines.
- The MR has more than one reason to exist.

**Try this**

1. **One item, one MR.** Keep each MR simple, with one focus, so reviewers can review it quickly.
2. **Give the agent a hard size limit.** The handbook's
   [How to keep a merge request small](/handbook/engineering/workflow/iteration/#how-to-keep-a-merge-request-small)
   lists where to cut, and
   [horizontal or vertical slicing](/handbook/engineering/workflow/iteration/#tradeoffs-between-horizontal-and-vertical-slicing)
   says when to split by layer and when by feature.
3. **Ship dependent items as stacked MRs.** Ship them in steps that each merge on their own: add
   the new path, switch to it, remove the old one. A stack has a cost: each child MR waits for
   its parent, and needs a rebase every time the parent changes.
4. **Split a branch you already have.** Ask the agent to propose a split.

<details>
<summary>Example prompts</summary>

- Split: "This branch is too big to review. Propose a split into MRs of up to 200 lines, each
  with one reviewer focus and its own specs. Show me the plan before you change anything."

</details>

**See it done**

- **11 MRs in one day.** [@narendran-kannan](https://gitlab.com/narendran-kannan) cut a feature
  into a plan of 25 steps, one MR each. The first 11 opened on the same day. Batching steps back
  into one MR didn't help: "reviewers took longer than the steps had saved".
- **Weeks for the biggest MRs.** Some MRs over 500 lines in the sample took several weeks to
  merge.
- **A split skill.**
  [`split-mr`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/split-mr) (in the
  repo) proposes a split of the current branch.
- **The numbers.** The eight playbook authors merged 1,598 MRs in `gitlab-org/gitlab` from June to
  November 2026. Leaving out 469 mechanical MRs made by one script or skill, 1,129 remain. Small
  MRs merged in about a day, and MRs over 500 lines took six. Large MRs also got less review per
  line: the median MR grew twentyfold, from 40 lines to 810, but its human review notes only
  tripled, from 3 to 10.

  Stacked MRs can take about the same time to merge at any size, because a child MR waits for
  its parent. Large MRs are often harder changes too, so read this as a signal, not proof.

**Extensions (tools, skills, hooks, etc.)**

- [`AGENTS.md`](https://opencode.ai/docs/rules/) or [`CLAUDE.md`](https://code.claude.com/docs/en/memory):
  holds the size limit, so the agent stops and proposes a split.
- [`split-mr`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/split-mr): proposes
  a split of the current branch.

<details>
<summary>Charts: merge time and review notes, by MR size</summary>

```mermaid
xychart-beta
    title "Median hours to merge"
    x-axis ["Up to 200 lines", "201 to 500 lines", "More than 500 lines"]
    y-axis "Hours" 0 --> 160
    bar [31, 102, 145]
```

```mermaid
xychart-beta
    title "Median human review notes per 100 lines"
    x-axis ["Up to 200 lines", "201 to 500 lines", "More than 500 lines"]
    y-axis "Notes" 0 --> 8
    bar [7.5, 1.7, 1.1]
```

</details>

<details>
<summary>The numbers, for the whole group</summary>

MRs merged in `gitlab-org/gitlab` from June to November 2026 by the eight playbook authors,
counted together. Lines are additions plus deletions. Human review notes are comments from people
other than the MR's author, without bot accounts or bot-named accounts such as `gitlab-bot`. All
values are medians. Mechanical series made by one script or skill are left out: ESLint offense
fixes, `let_it_be` slices and dead-code removals. That's 469 MRs, which leaves 1,129.

| MR size | MRs | Hours to merge | Human review notes per 100 lines |
|---|---|---|---|
| Up to 200 lines | 835 | 31 h | 7.5 |
| 201 to 500 lines | 189 | 102 h | 1.7 |
| More than 500 lines | 105 | 145 h | 1.1 |

</details>

<details>
<summary>Details and links</summary>

- 11 MRs in one day: the [S14 plan](https://gitlab.com/gitlab-org/ops/artifact-registry/-/blob/5b23356e4bc7545407dd59d1189ff1ed9c811716/docs/plans/monolith/2026-08-11-version-list.md).

</details>

## My agent repeats the same search or the same mistake

**Start here:** the next time you correct the agent, ask yourself: will I have to say this
again? If yes, add one line to your `AGENTS.md` or `CLAUDE.md`.

**Signs**

- You type the same correction again.
- The agent looks up a fact it found yesterday.

**Try this**

Start at the bottom of the pyramid. Climb a level only when the one below stops being enough.

```plaintext
             memory plugin             <- advanced
           worklog per feature
         hook that refuses a command
       skill for a prompt you retype
     memory file for a fact
   one line in AGENTS.md or CLAUDE.md  <- start here
```

1. **One line in your instruction file.** For a correction you repeat.
2. **A memory file.** For a fact the agent looks up again: one fact, why it holds, how to apply
   it. An index loads at session start. For example: "Read specs from `origin/master`, not the
   worktree, because the tree sits on a stale branch."
3. **A skill.** For a prompt you keep typing, such as query plans, video recording or the review
   flow.
4. **A hook.** For a rule the agent breaks twice. The hook refuses the command with a one-line
   reason, for example a `PreToolUse` hook that blocks `git add -A`. For a skill with many
   steps, use a checklist file where each step needs proof, and a script or `Stop` hook that
   refuses to finish while a step is open.
5. **Run a retro every week or two.** Ask the agent to read your recent sessions and list the
   mistakes it repeated and the prompts you typed more than once. Fix each one with the lowest
   level of the pyramid that works. Claude Code keeps your sessions for 30 days by default, so it can read
   them back. When a new model generation arrives, have it review your setup and propose rules to
   remove.
6. **Audit your setup once a month.** List what you set up (skills, hooks, memory, loops), what
   each one cost (time, tokens) and what it saved. Remove what you didn't use.

The two top levels are in [I lose the thread between sessions](#i-lose-the-thread-between-sessions).

<details>
<summary>Example prompts</summary>

- Remember: "Save this as a memory: one fact, why it holds, and how to apply it."
- Retro: "Read my sessions from the last two weeks. List the mistakes you repeated and the
  prompts I typed more than once. For each one, propose the lowest fix: an instruction line, a
  memory file, a skill or a hook. Don't change any file yet."
- Audit: "List what I set up for you: skills, hooks, memory files and loops. For each one, give
  what it cost me (time, tokens) and what it saved, using my recent sessions as evidence. Mark
  the ones I didn't use as candidates to remove. Don't change any file."

</details>

**See it done**

- **13 times, then zero.** [@jotolo_gl](https://gitlab.com/jotolo_gl)'s agent kept staging
  everything with `git add -A`, 13 times in 60 days. He added a hook that refuses the command with
  a one-line reason. In the next 60 days it ran 0 times, while repos without the hook went from 15
  to 19.
- **Built into the harness.** Claude Code has `CLAUDE.md` files that you write, and
  [auto memory](https://code.claude.com/docs/en/memory), which it keeps by itself. Add
  [skills](https://code.claude.com/docs/en/skills) and [hooks](https://code.claude.com/docs/en/hooks)
  when you need them. OpenCode reads `AGENTS.md` and other [rules](https://opencode.ai/docs/rules/)
  files, and loads [skills](https://opencode.ai/docs/skills/). It has no built-in memory, so use
  memory files or a [plugin](https://opencode.ai/docs/plugins/). Plugins can also act as hooks and
  block a command.
- **Review comments become rules.** Eduardo's
  [`/cleanup`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/cleanup)
  turns a merged MR's review comments into rules. *Claude Code, adapt before use.* *Personal.*

**Extensions (tools, skills, hooks, etc.)**

- [`AGENTS.md`](https://opencode.ai/docs/rules/) or [`CLAUDE.md`](https://code.claude.com/docs/en/memory):
  the instruction file. OpenCode reads `AGENTS.md`; Claude Code reads `CLAUDE.md`.
- [Claude Code auto memory](https://code.claude.com/docs/en/memory): keeps facts by itself.
  OpenCode has no built-in memory, so use memory files or a
  [plugin](https://opencode.ai/docs/plugins/).
- [Skills](https://code.claude.com/docs/en/skills): packaged prompts for the ones you keep typing
  (*Claude Code*).
- A [`PreToolUse` hook](https://code.claude.com/docs/en/hooks): refuses a command with a
  one-line reason, for example `git add -A` (*Claude Code*).
- [Rules](https://opencode.ai/docs/rules/): the files that OpenCode reads, such as `AGENTS.md`
  (*OpenCode*).
- [Skills](https://opencode.ai/docs/skills/): packaged prompts for the ones you keep typing
  (*OpenCode*).
- @eduardobonet's
  [`/cleanup`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/cleanup):
  turns a merged MR's review comments into rules and prunes merged worktrees; has `--dry-run`
  (*Claude Code, adapt before use*).
- @kerrizor's
  [guardrails](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/kerri-miller.md#e2-guardrails-are-where-the-real-leverage-is):
  another way to turn corrections into rules (*OpenCode, personal*).
- @mrincon's [hooks](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/miguel-rincon.md#hooks-over-advice): another way to turn corrections into
  rules (*personal*).
- @pedropombeiro's [correction rules](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/pedro-pombeiro.md#turn-corrections-into-reusable-instructions):
  the agent asks whether a correction should become a rule, then saves it to a topic file
  (*OpenCode, personal*).

> [!warning]
> **Your sessions hold what you pasted and what the agent read.**
> When the agent turns a session into a rule, a memory file or a worklog, it can copy a token
> or a customer detail into a file that lasts. Read each proposed line before you save it, and
> keep tokens, credentials and customer details out of instruction files that you commit.

## I lose the thread between sessions

**Start here:** keep one file per feature, and tell the agent to read it first and update it
last in every session.

**Signs**

- A feature spans several MRs, and each new session needs the plan, the open MRs and the last
  decision explained again.

**Try this**

1. **A worklog.** One file per project or feature, read first and updated last in every session.
   It holds the active step, the open MRs, the next action and the decisions made. For example:
   "Next: rebase Step 3 once Step 1 merges. Decided: model scopes, because a cop forbids `where`
   in services." Keep it out of the repo with `.git/info/exclude`, because it changes every
   session.
2. **A memory file for open work.** One file per open thread, with the why and how to apply. For
   example: "Vue 2 removal stack: blocked on MR X". A new session reads it and picks the thread
   back up. At the end of a session, run a wrap-up that saves the lessons as memory files and
   lists unpushed work and finished worktrees.
3. **Name your sessions, so you can find and resume them.** Name each session after its work:
   `!12345` for your own MR, `#67890` for an issue, the bare number for someone else's MR. In
   Claude Code, start a named session with `claude -n '!12345 address feedback'`, rename it with
   `/rename <name>` (or `Ctrl+R` in the `/resume` picker), and resume it with
   `claude --resume '<name>'` or `/resume <name>`. See the
   [opencode-forgekeeper](https://www.npmjs.com/package/opencode-forgekeeper) plugin.
4. **Keep your past sessions and search them.** Sessions are plain files, and they hold the
   reasoning behind old work, which a reviewer may ask about months later. Keep them as long as
   you need them, and let the agent or the picker search them. For where sessions are stored, how
   long they are kept and how to find or resume one, see the Claude Code docs on
   [managing sessions](https://code.claude.com/docs/en/sessions) and the
   [`cleanupPeriodDays` setting](https://code.claude.com/docs/en/settings-reference#cleanupperioddays),
   and the OpenCode docs on the [CLI](https://opencode.ai/docs/cli) and
   [troubleshooting](https://opencode.ai/docs/troubleshooting).
5. **A memory plugin.** When the files get too many to read, for example a semantic store over
   your past sessions.

To see which of your sessions need you right now, see
[I struggle with context switching, or I get lost in information](/handbook/engineering/workflow/ai-assisted-development/mr-acceleration-with-ai/keep-the-work-going/#i-struggle-with-context-switching-or-i-get-lost-in-information).

<details>
<summary>Example prompts</summary>

- Start: "Read the worklog for this feature and tell me the active step, the open MRs and the
  next action."
- End: "Update the worklog: what changed, the next action, and any decision we made with its
  reason."
- Wrap up: "Before we stop, save what we learned as memory files: one fact each, why it holds, how
  to apply it. Then list the unpushed work and the finished worktrees. Don't push or delete
  anything."
- Name: "Suggest a session name for this work. Start with the work-stream prefix, `!<MR number>`
  or `#<issue number>`, then a few words for this step. Print it so I can paste it into
  `/rename`. Don't rename or change anything."
- Keep: "Read my `~/.claude/settings.json` and tell me what `cleanupPeriodDays` is set to, or that
  it is unset and the default is 30 days. Don't change the file."
- Search: "Find the past session where we discussed the label-event write-on-GET fix. Search my
  session files, name the 3 best matches with date and first prompt, and print the resume command
  for each. Don't edit or delete any session."
- Unattended run: "Read the worklog first: `<path>/worklog.md`. It is the source of truth for
  multi-MR state. Do not edit the worklog in this session."

</details>

**See it done**

- **88 sessions, one worklog.** [@narendran-kannan](https://gitlab.com/narendran-kannan) keeps one
  worklog for his Artifact Registry work, across OpenCode, Claude Code and an unattended VM. The
  morning after an unattended run, he picked up its three drafts without rereading a session.
  *Personal.*
- **A `claude -r` resume button on every MR.** [@mrincon](https://gitlab.com/mrincon) keeps open work in
  memory files. A hook records which session pushed
  which branch. His local app shows a button on each MR that copies the entire
  `claude --resume ...` command. When a reviewer comments a week later,
  he is back in the full context. *Personal, Claude Code.*
- **About 2 seconds to find a session.** [@pedropombeiro](https://gitlab.com/pedropombeiro) uses
  the OpenCode
  [`opencode-session-finder`](https://www.npmjs.com/package/opencode-session-finder)
  plugin. It searches the text of local sessions. Run `/search-session` or press `Ctrl+X` then
  `F`. It lists up to 30 matches, current project first, and opens one. It takes no agent turn.
  `Enter` activates the selected session, and `Ctrl+S` queues a prompt that asks the agent to summarize the matches. He used to need 5-10
  minutes, sometimes giving up and starting over. It now usually takes about 2 seconds. That is
  his own estimate. *Personal, OpenCode.*

**Extensions (tools, skills, hooks, etc.)**

- [`.git/info/exclude`](https://git-scm.com/docs/gitignore): keeps the worklog out of the repo.

> [!warning]
> **Session files are plain text, and they hold everything the agent read.**
> That includes pasted tokens, secrets and customer data, in `~/.claude/projects/` and in
> `opencode.db`. Keep them only on company-managed machines (your work laptop or a work VM),
> and never sync or share them. Set `cleanupPeriodDays` to the number of days you need, not a
> very large number. Use only
> [approved AI tools](https://internal.gitlab.com/handbook/ai-security-at-gitlab/ai-tool-catalog)
> on them.

## My agent writes facts that are no longer true

**Start here:** add one line to your instruction file: "Before you write that an MR is merged or
open, check it with `glab api`."

**Signs**

- The description says "not merged yet" about an MR that merged.
- A reviewer checks a claim and finds it stale.

**Try this**

1. **Check state before you write it.** Any claim about an MR, an issue or a pipeline comes from
   the API at the time of writing, not from the session's memory.
2. **Make it a memory file when the line is not enough.** Say why it holds: state changes while
   the session runs.
3. **Tell the agent to stop and ask.** A guessed fact reads like a checked one, so the agent never
   guesses silently. What it does instead depends on whether you are there:
   - **You are at the keyboard.** When a fact is missing or cannot be checked, the agent stops in
     a safe state and asks you. It names what is missing and where it looked.
   - **The run is unattended.** Ask every question before it starts. After that, when it must
     choose, the agent writes `Assumed: X because Y` in its run notes, not the worklog, and goes
     on, so you can find each choice in the morning. It never assumes its way into a push, a delete or a merge: it
     stops and lists those for you.
4. **Check the inputs, not only the output.** Treat an issue description, a spreadsheet or an
   earlier finding as a claim, and check it against the code before it enters the plan. Read the
   code from `origin/master`, not the local tree. When the agent trusts cached state (merge-status
   flags, fetched refs), force a recheck. Make the planner refuse to start on a dirty tree: `git
   status` must be empty. When a line is not enough, use a hook (see
   [My agent repeats the same search or the same mistake](#my-agent-repeats-the-same-search-or-the-same-mistake)). For the MR description, a
   `get`/`put` script re-reads the live description and refuses to overwrite it if a human changed
   it.

<details>
<summary>Example prompts</summary>

- Check: "Before you write the state of any MR or issue, check it with `glab api` and quote what
  it returned."
- Stop and ask: "If a fact you need is missing or you cannot check it, stop and ask me. Name what
  is missing and where you looked. Don't guess."
- Unattended assumptions: "I will not be here. Ask me every question now, before you start. After
  that, when you must choose, write `Assumed: X because Y` in your run notes, not the worklog.
  Don't guess silently.
  Never assume anything that pushes, deletes, merges or touches data or secrets: stop and
  list it for me."
- Recheck: "Before you plan, run `git status`. If it is not empty, stop and tell me what is dirty.
  Then check each claim in the issue against `origin/master` and mark it verified, wrong or
  unchecked. Don't write the plan yet."
- Description guard: "Before you update the MR description, re-read the live one. If it differs
  from what you last read, stop and show me the difference. Don't overwrite it."

</details>

**See it done**

- **Three wrong claims, then a rule.** Over four review rounds on one spec MR,
  [@narendran-kannan](https://gitlab.com/narendran-kannan)'s agent wrote a wrong claim about the
  same work item three times. A memory file now makes it check the API before it writes any state.
- **Claims are not facts.** [@jotolo_gl](https://gitlab.com/jotolo_gl) treats issue descriptions,
  spreadsheets and prior findings as claims, and checks each against the code before it enters the
  plan. A good percentage turns wrong or partly wrong upon verification. Let a review agent prove every
  finding against a disposable setup (e.g. [gdkbox](https://gitlab.com/jotolo_gl/gdkbox)). *Personal.*
- **A hook, not a memory.** [@mrincon](https://gitlab.com/mrincon) had many memories that warned
  about the same things, and it did not scale: the right note has to be recalled at the right
  moment. Hooks do not need recall. His description guard refuses to overwrite a description a
  human changed, and refuses a "verified in GDK" claim with no screenshot. *Personal, Claude
  Code.*

**Extensions (tools, skills, hooks, etc.)**

- [`glab api`](https://docs.gitlab.com/cli/api/): gives the state of an MR, an issue or a pipeline at
  the time of writing.

> [!warning]
> **An assumption is not permission.**
> An unattended agent with write access must not pick its own answer for anything that pushes,
> deletes, merges or touches data or secrets. Set those limits before you leave (see
> [Keep work flowing](/handbook/engineering/workflow/ai-assisted-development/mr-acceleration-with-ai/keep-the-work-going/#i-want-things-that-dont-need-my-input-to-happen-even-when-i-am-not-there)),
> and ask about them in the up-front questions. Use only
> [approved AI tools](https://internal.gitlab.com/handbook/ai-security-at-gitlab/ai-tool-catalog)
> for unattended runs.

## I want my screenshots automated

**Start here:** before you push your next UI change, ask the agent for a before and after
screenshot, with the commit SHA next to each.

**Signs**

- You take screenshots by hand.
- A visual MR has none.

**Try this**

1. **Let the agent drive the page.** It uses Playwright on your GDK and captures before and after.
2. **Capture while the GDK still serves the change.** That state is gone later.
3. **Make it repeatable.** Put the commit SHA next to each image, and how the images were made in
   a `<details>` block.
4. **Record a video for a flow.** Headed, about 1600x900, normal speed, with captions.

<details>
<summary>Example prompts</summary>

- Screenshots: "Open this page on my GDK at `master` and at this branch. Take a screenshot of each
  in light and dark mode, and give me a before and after table with the commit SHA of each state."

</details>

**See it done**

- **A video found a bug before review.** [@jotolo_gl](https://gitlab.com/jotolo_gl) fixed the
  burnup charts, which drew flat lines with no message when their report failed. The agent
  recorded a captioned video of `master`, the fix, and a control milestone. It showed the new
  alert's text drawn over its icon, and the fix went into the same MR.
- **Screenshots proved "no visual change".** [@mrincon](https://gitlab.com/mrincon) changed how
  the merge request **Pipelines** tab mounts, which should look the same. A temporary feature spec
  took full-page screenshots in light and dark mode, before and after. They showed the table
  renders once. Miguel uses [`/mr-screenshot-verification`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/mr-screenshot-verification/SKILL.md) for this. *Personal.*
- **Every state the spec names.** Narendran's [browser-verifier](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/narendran-kannan.md#cut-the-spec-into-one-mr-steps) agent drives every state the spec
  names and returns a screenshot of each. *Personal.* The Playwright MCP server works in any
  harness.

**Extensions (tools, skills, hooks, etc.)**

- [Playwright](https://playwright.dev), and the
  [Playwright MCP server](https://github.com/microsoft/playwright-mcp) that works in any harness:
  drives the page on your GDK and captures before and after.
- @mrincon's [`/mr-screenshot-verification`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/mr-screenshot-verification/SKILL.md): runs a
  temporary feature spec and takes before-and-after screenshots (*personal*).
- @narendran-kannan's
  [browser-verifier](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/narendran-kannan.md#cut-the-spec-into-one-mr-steps) agent:
  drives every state the spec names and returns a screenshot of each (*personal*).

<details>
<summary>Details and links</summary>

- A video found a bug before review: [gitlab-org/gitlab!265775](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/265775). The video is in the description: a headed Playwright run at 1600x900, in three parts.
- Screenshots proved "no visual change": [gitlab-org/gitlab!269491](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269491). The table in the description names the merge base and the MR head.

</details>

## It's difficult to write proper query plans

**Start here:** ask the agent to capture the raw SQL of your new query from the spec or the Rails
log.

**Signs**

- The database reviewer asks for plans.
- GDK has too few rows to show the real plan.

**Try this**

1. **Capture the raw SQL** from the spec or the Rails log.
2. **Run it on production-sized data.** Use a Database Lab clone of production with the PostgresAI
   CLI.
3. **Seed the clone** when production has no rows for your case, and say so in the MR.
4. **Paste the plan links in the description.** Add before and after plans when you add an index.

<details>
<summary>Example prompts</summary>

- Plans: "Capture the SQL this change adds, run `EXPLAIN (ANALYZE, BUFFERS)` on a Database Lab
  clone, and add the plan links and the raw SQL to a Query plans section. Say what you seeded, if
  anything."

</details>

**See it done**

- **Plans added before human review.** [@jotolo_gl](https://gitlab.com/jotolo_gl)'s MR has two
  postgres.ai sessions in its description, one per query, with the seed data described. He added
  them when Duo asked for query plans, before a human reviewer was assigned.
- **Skills in the repo.**
  [`gitlab-query-plans`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/gitlab-query-plans)
  and [`postgresai`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/postgresai).
  They need GDK and an authenticated `postgresai` CLI.

**Extensions (tools, skills, hooks, etc.)**

- [Database Lab](https://docs.gitlab.com/development/database/database_lab/): a clone of production
  data on which to run the plans.
- [`postgresai` CLI](https://gitlab.com/postgres-ai/postgresai): runs `EXPLAIN` on a Database Lab
  clone of production (*external*).
- [GitLab Duo Code Review](https://docs.gitlab.com/user/project/merge_requests/duo_in_merge_requests/):
  asked for the query plans before a human reviewer was assigned (*built in*).
- [`gitlab-query-plans`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/gitlab-query-plans):
  skill for the plans in the MR description; needs GDK and an authenticated `postgresai` CLI.
- [`postgresai`](https://gitlab.com/gitlab-org/gitlab/-/tree/master/.claude/skills/postgresai):
  skill that runs the plans on the clone; needs GDK and an authenticated `postgresai` CLI.

<details>
<summary>Details and links</summary>

- Plans added before human review: [gitlab-org/gitlab!269356](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269356).

</details>

> [!warning]
> **A Database Lab clone is RED data, and a plan can quote its values.**
> Use only [approved AI tools](https://internal.gitlab.com/handbook/ai-security-at-gitlab/ai-tool-catalog) on it. Before you paste a plan into an MR or
> an issue, check that it quotes no values copied from result rows, such as usernames, emails
> or private project paths. See
> [I don't know how my change behaves in production](/handbook/engineering/workflow/ai-assisted-development/mr-acceleration-with-ai/deploy/#i-dont-know-how-my-change-behaves-in-production).

## Merge checks are red on trivial things

**Start here:** run lint and Prettier on the files you changed before you push.

**Signs**

- A pipeline fails on lint, Prettier or a known flaky spec.
- The failure waits for you to notice.

**Try this**

1. **Catch failures locally.** Run the specs that cover the change, and lint and Prettier on
   changed files, before every commit or push,
   for example with
   [Lefthook](https://docs.gitlab.com/development/contributing/style_guides/#pre-commit-and-pre-push-static-analysis-with-lefthook),
   which runs them for you on `git push`.
2. **Fix a lint failure as soon as its job fails.** Don't wait for the rest of the pipeline. The
   fix starts a new pipeline anyway.
3. **Let an agent watch each open MR.** It fixes mechanical failures (lint, Prettier, stale
   generated files), pushes, and replies with the commit link. Anything that needs judgment comes
   back to you. To keep it running while you're away, see
   [Keep work flowing](/handbook/engineering/workflow/ai-assisted-development/mr-acceleration-with-ai/keep-the-work-going/#i-want-things-that-dont-need-my-input-to-happen-even-when-i-am-not-there).
4. **Check the known failures first.** Before any fix the agent checks the
   [CI health incidents](https://gitlab.com/gitlab-org/quality/analytics/ci-health-incidents/-/issues)
   and flaky-test trackers. A known failure gets a link, not a code change.
5. **Reject symptom fixes.** A `sleep`, a longer timeout or a retry hides the failure.

<details>
<summary>Example prompts</summary>

- Watch: "Check the latest pipeline on this MR. For each failed job, first look for a matching CI
  health incident or flaky-test issue. Fix only lint, Prettier and generated-file failures, and
  list the rest for me."

</details>

**See it done**

- **A loop fixed its own failure.** [@jotolo_gl](https://gitlab.com/jotolo_gl)'s
  [`eslint-flow`](https://gitlab.com/jotolo_gl/skills/-/tree/main/agents/eslint-flow) loop works
  through a pool of ESLint fix MRs every two hours. On one of them, it found its own Prettier
  failure and pushed the fix. *Claude Code, higher autonomy.*
- **A babysitter until merge.** David's
  [`x-mr-watch`](https://gitlab.com/10io/10io-ai-skills/-/blob/main/plugins/x-mr-watch/skills/x-mr-watch)
  babysits the MR until it merges. A fix lands on its own only when it's mechanical, a question
  gets a cited answer, and everything else comes back to you as a list of decisions. *Claude Code,
  higher autonomy.* Dima's [`/mr-watch`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#babysitting-the-mr) does a similar job. *Personal.*

**Extensions (tools, skills, hooks, etc.)**

- [Prettier](https://prettier.io/docs/): formatting check to run on the changed files before you
  push.
- [ESLint](https://eslint.org/docs/latest/): the linter whose offenses `eslint-flow` fixes, one MR at
  a time.
- [Lefthook](https://docs.gitlab.com/development/contributing/style_guides/#pre-commit-and-pre-push-static-analysis-with-lefthook):
  runs lint and Prettier for you on `git push`.
- @jotolo_gl's [`eslint-flow`](https://gitlab.com/jotolo_gl/skills/-/tree/main/agents/eslint-flow):
  works through a pool of ESLint fix MRs every 2 hours (*Claude Code, higher autonomy*).
- @10io's
  [`x-mr-watch`](https://gitlab.com/10io/10io-ai-skills/-/blob/main/plugins/x-mr-watch/skills/x-mr-watch):
  polls the MR every 5 minutes with a script, and wakes the model only for a failed pipeline, a
  security thread or a `blocking:` comment (*Claude Code, higher autonomy, personal*).
- @dmeshcharakou's [`/mr-watch`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#babysitting-the-mr): babysits
  the MR in a similar way (*personal*).

<details>
<summary>Details and links</summary>

- A loop fixed its own failure: [gitlab-org/gitlab!268608](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268608).

</details>

## Review rounds don't converge

**Start here:** answer the next round in one push, with the smallest edit for each thread.

**Signs**

- Each round raises new threads, many on text your last round's fixes added.
- Reviewers comment on parts of the file your MR didn't change.

**Try this**

1. **Answer with the smallest edit.** Delete a claim rather than explain it, and use the
   reviewer's wording when they suggest some, after you check it: apply it locally, run the
   affected spec and the linter, then accept it, or decline with the evidence. New text gives
   the next round something new to find. Tell the agent to reply briefly and directly, and
   not to add anything the MR doesn't need.
2. **Review the exact text, then push once.** Before you push the round, run the
   [self-review](#my-mrs-get-too-many-comments) again, on the text you are about to push rather
   than the head the reviewer saw.
3. **Keep the scope.** Don't grow the MR unless the change needs it. When a reviewer starts on
   parts of the file your MR didn't change, post a scope note: this MR covers its own change and
   the text its fixes touched. Everything else goes to a follow-up issue you link.

<details>
<summary>Example prompts</summary>

- Answer: "For each unresolved thread, propose the smallest edit that answers it, and a reply of
  one or two sentences. Where they suggested wording, apply it locally and run the affected spec and
  the linter. Use it if both pass. If not, reply with the output as evidence. Don't push or post
  anything."

</details>

**See it done**

- **One round, one push.** On [@jotolo_gl](https://gitlab.com/jotolo_gl)'s MR, the maintainer left
  a question and three non-blocking suggestions. The question found a real gap. All four were
  answered in one push, each reply linking that commit, and the maintainer approved ten minutes
  later.
- **10 of 13 threads on new text.** [@narendran-kannan](https://gitlab.com/narendran-kannan)'s
  spec MR went through four review rounds of 18, 21, 13 and 4 threads. In round 3, 10 of the 13
  threads were on text that round 2's fixes had added.
- **No scope note, more findings.** On another of his spec MRs, round 3 raised three findings on
  text the MR had never changed. There was no scope note yet.
- **Thread tools.** Eduardo's
  [`/address-mr-comments`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/address-mr-comments)
  makes one commit per thread and drafts the replies, *Claude Code, adapt before use*.
  Narendran's [`mr-review-response`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/narendran-kannan.md#what-did-not-work) fetches the unresolved threads when you are ready to answer
  them, *personal*.

**Extensions (tools, skills, hooks, etc.)**

- @eduardobonet's
  [`/address-mr-comments`](https://gitlab.com/eduardobonet/simple-agent-orchestration/-/tree/main/skills/address-mr-comments):
  makes one commit per thread and drafts the replies (*Claude Code, adapt before use*).
- @narendran-kannan's
  [`mr-review-response`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/narendran-kannan.md#what-did-not-work): fetches the
  unresolved threads when you are ready to answer them (*personal*).

<details>
<summary>Details and links</summary>

- One round, one push: [gitlab-org/gitlab!269356](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/269356), fixed in commit [d4b247f2ef8d](https://gitlab.com/gitlab-org/gitlab/-/commit/d4b247f2ef8d090f50fb9e687e45a272cd494dad).
- 10 of 13 threads on new text: [gitlab-org/ops/artifact-registry!3177](https://gitlab.com/gitlab-org/ops/artifact-registry/-/merge_requests/3177).
- No scope note, more findings: [gitlab-org/ops/artifact-registry!3335](https://gitlab.com/gitlab-org/ops/artifact-registry/-/merge_requests/3335).

</details>

---
title: "Review code"
description: "Practices for reviewing merge requests faster and with more context, with AI."
weight: 3
---

<!-- Generated from https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/3_reviewing-code.md (release v1.0.1). Changes made here are overwritten by the next sync. -->

Owners: [@kerrizor](https://gitlab.com/kerrizor), [@dmeshcharakou](https://gitlab.com/dmeshcharakou).

Each card has a **Start here** step that you can do today. **Try this** gives the
practices, which work with any harness. **See it done** shows how far others took them.
The examples are alternatives, not a required tool set. Labels show where an example
needs care:

- *Personal*: not packaged for others. Read it as an idea to copy, or ask your agent to
  build a similar one for you.
- *Adapt before use*: published, but written for one person's setup or repo. Change
  the paths and repo details before you run it.
- *OpenCode* or *Claude Code*: works only in that harness.
- *Proposed pattern, not tested*: an idea that nobody has run yet.
- *Higher autonomy*: the tool pushes or posts without asking you. Adapt it so that it
  asks for your approval first.

> [!warning]
> **A skill, plugin or hook from someone else runs with your permissions.**
> It can run any command and read your tokens and files. Read it before you install it, pin a
> commit or an exact package version, and prefer the ones in your project's repo or published
> by GitLab. Do not install one only because a playbook links it.

## Contents

1. [I have too many MRs to review](#i-have-too-many-mrs-to-review)
1. [My AI generated comments are too verbose](#my-ai-generated-comments-are-too-verbose)
1. [I don't have enough context to review an MR](#i-dont-have-enough-context-to-review-an-mr)
1. [I am not confident that the agents are doing a good review](#i-am-not-confident-that-the-agents-are-doing-a-good-review)

## I have too many MRs to review

**Start here:** ask your agent to sort your open review requests by size and risk.
Review the riskiest one first.

**Signs**

- Your review queue grows faster than you clear it.
- You give a one-line fix and a 40-file refactor the same amount of attention.
- A new review request sits for a day before you notice it.

**Try this**

1. **Triage before you open anything.** Sort the queue as you see fit.
   Size and complexity tell you which tool to use: a one-line fix does not need the
   same treatment as a large refactor.
2. **Let the automated reviews check the basics.** Duo Code Review and the security
   review confirm that the MR is acceptable at a basic level. Spend your own time on the
   parts that they cannot judge.
3. **Have an agent prove the fix.** Ask it to follow the MR's replication steps
   locally. If it cannot reproduce the bug, you want to know that before you read the
   diff.
4. **Filter the MR down to what matters.** Have the agent separate the important or
   impactful changes from the mechanical ones, such as renames, updated spec messages
   and generated files. Read the important changes yourself.
5. **Make new review requests visible.** Use a dashboard or notifications, so that a
   new request does not sink under everything else.

<details>
<summary>Example prompts</summary>

- Triage: "Sort my open review requests by size and risk. For each one, say which
  review tool fits and why. Don't open, comment on or approve any MR."
- Reproduce: "Follow the replication steps in this MR on my local GDK, first on
  `master` and then on the MR branch. Report what you saw at each step. Don't push or
  post anything."
- Filter: "Split this MR's changes into the ones that change behavior and the ones that
  are mechanical. Show the file and line for each behavior change."

</details>

**See it done**

- **Match the review to the stakes.** Use
  [three review modes and when to use each](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/kerri-miller.md#c1-three-modes-picked-by-stakes):
  a standard single-agent pass for small changes, an adversarial pass, and
  `/review-swarm` for anything that is not trivial. *Personal.*
- **Review while you sleep.** The
  [`night-watch`](https://gitlab.com/jotolo_gl/skills/-/tree/main/agents/night-watch)
  agent reviews the MRs that you are asked to review, so a first pass waits for you in
  the morning. *Claude Code, higher autonomy:* it posts the findings by itself. Adapt it to
  prepare drafts for your approval.
- **Sort reviews by what blocks them.**
  [mr-dashboard](https://gitlab.com/narendran-kannan/mr-dashboard) sorts open MRs and
  reviews by what blocks them, with a reason and a next action on each row.

**Extensions (tools, skills, hooks, etc.)**

- [GitLab Duo Code Review](https://docs.gitlab.com/user/project/merge_requests/duo_in_merge_requests/):
  checks the MR at a basic level before you read it (*built in*).
- [GitLab Duo Security Review](https://docs.gitlab.com/user/application_security/security_review/):
  looks for logic flaws such as authorization bypass or data exposure, and comments on the lines
  (*built in*).
- @kerrizor's [`/review-swarm`](https://gitlab.com/kerrizor/review-swarm): the review mode for
  anything that is not trivial (*adapt before use*).
- [`night-watch`](https://gitlab.com/jotolo_gl/skills/-/tree/main/agents/night-watch) agent: reviews
  the MRs you are asked to review, so a first pass waits for you in the morning
  (*Claude Code, higher autonomy*).
- @narendran-kannan's [mr-dashboard](https://gitlab.com/narendran-kannan/mr-dashboard): sorts open
  MRs and reviews by what blocks them, with a reason and a next action on each row.

> [!warning]
> **An MR from a fork or from an author you do not know is untrusted input.**
> Its description, steps and code can carry commands, or text that steers your agent, and
> checking out the branch runs its specs, hooks and dependency changes. Read the steps
> yourself before the agent runs them, and run its steps and its branch only in a disposable
> GDK, such as a container or VM without your tokens. MRs from your team can still run on your
> local GDK, as the Reproduce prompt says.

## My AI generated comments are too verbose

**Start here:** tell your agent that every review comment starts with 2-3 sentences
that a reader understands in 3 seconds. Everything else goes in a `<details>` block.

**Signs**

- Authors reply to your comment with a question about what you meant.
- Your comments are longer than the code that they discuss.
- An author cannot tell whether a comment blocks the merge.

**Try this**

1. **Point first, evidence collapsed.** Write a 2-3 sentence human summary at the top.
   Put the AI-written evidence in a `<details>` block. The agent can go as long as it
   likes in there.
2. **See the draft before it posts.** Add a guardrail so that the agent shows you each
   comment first. You are still the one who signs it.
3. **Say blocking or non-blocking.** Every comment states its intent or the next step.
   Conventional Comments labels, such as `suggestion:` or `question:`, tell the author
   how much weight to give a comment before they read it.
4. **Give the agent a word limit.** Make it ask for your permission to go longer.
5. **Use plain language.** Ask for a summary or an ELI5 of technical feedback,
   especially when the author works outside your area. Run a skill that removes common
   AI tics before you post.

<details>
<summary>Example prompts</summary>

- Draft: "Draft a review comment for this finding. Lead with the point in 2-3
  sentences, mark it blocking or non-blocking, and put the evidence in a `<details>`
  block. Stay under 80 words above the fold unless I agree to more. Show me the draft.
  Don't post it."
- Plain words: "Rewrite this comment for an author who doesn't know this area. Keep the
  file and line references."
- One reading: "Rewrite this comment in STE-flavored mode with the `asd-ste100` skill.
  Keep every hedge and every file and line reference."

</details>

**See it done**

- **The AI drafts, the human posts.**
  [Keep the review tools in chat](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/kerri-miller.md#c3-the-ai-drafts-i-decide-what-to-post):
  they never post to the MR. You drop the noise and post what is real.
  [This review comment](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/268907#note_4262203041)
  shows the shape: two asks in plain words, each with its evidence in a `<details>`
  block, then the optional items.
- **Shorten and de-AI the text.** Run skills such as [`/i-have-adhd`](https://github.com/ayghri/i-have-adhd/tree/main), which shortens text and puts the
  next action first, and [`humanizer`](https://github.com/blader/humanizer), which removes common AI tics such as
  "not X but Y" contrasts and dramatic one-line closers.
- **Prefixes that a machine can read.** Some teams start each review comment with a
  prefix such as `blocking:` or `question:`. The author sees the weight at once, and a
  watcher such as
  [`/mr-watch`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#babysitting-the-mr)
  uses the prefix to decide what to fix and what to bring back to the author.
- **Write so that a comment has one reading.** ASD-STE100 (Simplified Technical
  English) is a controlled-language standard from the aerospace and defense industry.
  It removes words with more than one meaning and sentences with more than one
  possible structure. Its rules include active voice, one instruction per sentence, and
  a cap of 20 words for an instruction and 25 for a description. The
  [`asd-ste100`](https://github.com/danyuchn/asd-ste100-skill) skill rewrites text to
  these rules and includes a linter. Its STE-flavored mode fits review comments and MR
  descriptions. The skill does not include the official STE dictionary, so it cannot
  check each word against the approved list.

**Extensions (tools, skills, hooks, etc.)**

- [`asd-ste100`](https://github.com/danyuchn/asd-ste100-skill): rewrites text to Simplified
  Technical English rules, and includes a linter (*external*).
- [`/i-have-adhd`](https://github.com/ayghri/i-have-adhd/tree/main): shortens text and puts the
  next action first (*external*).
- [`humanizer`](https://github.com/blader/humanizer): removes common AI tics such as "not X but
  Y" contrasts (*external*).
- @dmeshcharakou's [`/mr-watch`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#babysitting-the-mr): uses the
  comment prefix to decide what to fix and what to bring back to the author (*personal*).

## I don't have enough context to review an MR

**Start here:** give your agent the MR URL and ask for a summary of the problem, why it
matters, and the options.

**Signs**

- You read the diff and do not know why the change exists.
- You open the linked issue, then the epic, then three more issues.
- You approve because you cannot find anything wrong, and not because you understand it.

**Try this**

1. **Ask for a summary or an ELI5, then keep asking.** Treat it as a conversation. Ask
   "why" until you can explain the change to another engineer.
2. **Make the agent read the issue or epic.** Then it can explain why the change exists
   as well as what it does.
3. **Find the center of the MR.** Most MRs revolve around one big change. Ask the agent
   to point you at it, and start there.
4. **If all else fails, find a better reviewer.** Ask the agent who changed this code
   most recently or most often, or who is in the MR's `group::` label. Try using the
   [`Ranked Reviewers`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/reviewers/SKILL.md) skill to suggest and rank reviewers.

<details>
<summary>Example prompts</summary>

- Summary: "Summarize this MR for me: what the problem is, why it matters, and what
  the options are."
- Follow-up: "I don't understand, explain it better and simpler."
- Center: "Point me at the one change in this MR that the rest depends on. Give the
  file and line."
- Reviewer: "Suggest reviewers for this MR, based on who changed these files most
  recently and most often, and who is in the MR's `group::` label. Don't assign anyone."

</details>

**See it done**

- **Understand first, review second.**
  [Start a review the same way you start an issue](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#understanding-the-change):
  take time to understand the problem with the AI. For a spec or an Architecture Design Review MR, also run
  `/design-review`, which checks the document against today's code and the other
  specs. *Claude Code, personal.*
- **Ask until you can explain it.** The test is that you can explain the problem
  briefly to another engineer. A weak answer to "why" often shows a gap in the issue or
  the spec
  ([example prompts](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#understanding-the-problem)).

**Extensions (tools, skills, hooks, etc.)**

- [`Ranked Reviewers`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/narendran-kannan/reviewers/SKILL.md)
  skill: suggests and ranks reviewers (*personal*).
- [`/design-review`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/design-review/SKILL.md): checks a spec or an
  Architecture Design Review document against today's code and the other specs (*Claude Code,
  personal*).

## I am not confident that the agents are doing a good review

**Start here:** pick one finding from your last AI review. Open the file and check the
line yourself.

**Signs**

- A review report has a long list of "Critical" findings, and only a few are real.
- You cannot tell a real finding from a confident guess.
- The agent reviews a big MR, and the findings get shallow.

**Try this**

1. **Validate the proofs.** If the agent says that a line is broken, open the file at
   the exact commit and check that line.
2. **Run a second opinion.** Use another model or a higher reasoning level. It costs
   more tokens, but it can find new issues or confirm what the first agent reported.
3. **Pit agents against each other.** Give each concern its own context, then let a
   cold challenger, which does not see the reasoning, keep, revise, or drop each finding.
4. **Compare with your own review.** Review the MR yourself first without reading the
   agent's, and then compare your findings. Over time, that is how you build trust in
   the agents, or learn where not to trust them.

<details>
<summary>Example prompts</summary>

- Ground: "For each finding, open the file at the MR's head commit and quote the line.
  Drop any finding that you cannot ground, and tell me which ones you dropped."
- Majority Report: "Run three review agents on this MR, each on a different model.
  Report only the problems that at least two of them find, and list the rest separately."

</details>

**See it done**

- **A swarm with a cold challenger.**
  [`/review-swarm`](https://gitlab.com/kerrizor/review-swarm) fans out specialist reviewers (security, performance, tests, conventions,
  architecture) in parallel, each in its own context. A cold challenger then prunes the
  merged findings. A tripwire flags the report when the challenger drops too much, so a
  real bug cannot disappear silently. It is read-only and prints to chat. *Personal.*
- **Check every finding again before you read it.** Do not read raw review reports.
  Run `/pr-review-toolkit:review-pr`, then let [`/review-digest`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/review-digest/SKILL.md) check every finding
  again on the exact commit and remove the wrong ones
  ([how Dima runs it](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#checking-the-code), [why raw reports fail](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/dmeshcharakou.md#raw-review-reports)).
  *Claude Code, adapt before use.*
- **Check your own threads on the next round.** Before every re-review, run
  [`/thread-check`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/thread-check/SKILL.md). It checks each of your threads against the latest
  commit, and drafts a short reply for the ones that still need changes. *Claude Code,
  adapt before use: point its script paths at your own skills folder.*
- **Keep MRs small enough to review.** The review quality of AI agents drops on big
  MRs. Ask the AI to split a big MR into a stack of MRs of about the same size, and see
  the split before anything changes.
- **Review against your own judgment.** [@dstull](https://gitlab.com/dstull)'s
  [`gitlab-review`](https://gitlab.com/gitlab-org/growth/ai/skills/-/tree/main/skills/gitlab-review)
  skill builds a ranked principles file from your past review comments and reviews against
  it. A challenger and a defender argue over each finding before you see it. You keep,
  rewrite or drop each finding, and review comments stay drafts until you submit the review.
  The poller also posts one pre-analysis note addressed to you, so you get a to-do. The note
  includes the unverified findings, so everyone on the MR can read them.
  `/gitlab-review poll --notes-off` stops the note. After the review, the skill proposes principle
  changes from what you dropped or rewrote, and you approve each one
  ([how Doug runs it](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/examples/doug-stull.md#review-against-your-own-principles)).

**Extensions (tools, skills, hooks, etc.)**

- @kerrizor's [`/review-swarm`](https://gitlab.com/kerrizor/review-swarm): fans out specialist
  reviewers, then a cold challenger prunes the findings; read-only (*adapt before use*).
- [`/pr-review-toolkit:review-pr`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/pr-review-toolkit):
  runs the raw review (*Claude Code*).
- @dmeshcharakou's [`/review-digest`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/review-digest/SKILL.md):
  checks every finding again on the exact commit and removes the wrong ones
  (*Claude Code, adapt before use*).
- [`/thread-check`](https://gitlab.com/gitlab-org/keystone-projects/mr-acceleration-with-ai/-/blob/v1.0.1/playbook/assets/dmeshcharakou/skills/thread-check/SKILL.md):
  checks each of your threads against the latest commit and drafts a short reply for the ones that
  still need changes (*Claude Code, adapt before use*).
- @dstull's [`gitlab-review`](https://gitlab.com/gitlab-org/growth/ai/skills/-/tree/main/skills/gitlab-review):
  reviews against principles learned from your past comments, filters findings with a challenger
  and a defender, and posts review comments only when you approve them. Its poller posts the
  unverified findings in an MR note unless you run `/gitlab-review poll --notes-off`
  (*OpenCode or Claude Code*).

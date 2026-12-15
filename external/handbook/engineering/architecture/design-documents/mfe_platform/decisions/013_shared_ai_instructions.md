---
title: "MFE Platform ADR 013: Shared AI instructions"
description: "Draft. How every toolkit package and micro-frontend gets the same AI agent instructions, for any AI tool, and how each repository skips, freezes or drops them."
creation-date: "2026-12-01"
authors: ["@fredericcaplette"]
dris: ["@fredericcaplette"]
toc_hide: true
---

*Draft:* open for comment. File names, marker syntax and rule IDs are placeholders until `@gitlab/frontend-config` ships them.

## Context

[ADR 001](001_tooling_repository_strategy.md) and [ADR 004](004_packages_group_and_shared_setup.md) split the frontend into many small repositories. Each one is worked on with AI agents: Claude Code, GitLab Duo, OpenAI Codex, Cursor and others. Most of what these agents need to know is the same in every repository: how we write tests, which components to use, what not to do, etc. Today each repository would have to write and maintain these instructions itself and we risk either highly divergent, opinionated rules or letting agent defaults take over.

ADR 004 left this open with its question 9, and asked whether `@gitlab/frontend-config` ships a `.claude` directory and how consumers pick up changes to it, and its package contents list the idea as "less certain". This record answers both.

The scope is the `gitlab-org/frontend/toolkit` group and its packages. `gitlab-org/gitlab` keeps its own `AGENTS.md` and `.ai/` setup and this ADR decision does not affect it. The same applies to any other repository that does not consume `@gitlab/frontend-config`.

While the rest of `@gitlab/frontend-config` is shared by reference, agent instructions cannot work that way. AI tools read instruction files from the repository's working tree when a session starts. They do not look inside `node_modules`, and most of them cannot follow a link to another file or another repository without asking permissions. As such, the shared instructions have to be committed in every repository and something has to keep those copies up to date.

## What each tool reads

The most widespread standard is an `AGENTS.md` at the repository root, which most tools read by default. The exceptions decide which extra files we need, as shown in the table below:

| Tool | Reads `AGENTS.md`? | What else it needs |
|---|---|---|
| Claude Code | From v2.1.277, and only when the repository has no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md`. Older versions never read it | A `CLAUDE.md` that contains only `@AGENTS.md`. With it, every version loads the shared rules, and a developer's personal `CLAUDE.local.md` cannot switch them off. The [Claude Code documentation](https://code.claude.com/docs/en/memory) recommends this, and `gitlab-org/gitlab` already does it. |
| GitLab Duo Chat and flows | Yes. The GitLab UI reads only the root file | Nothing |
| GitLab Duo Code Review | No | It only reads `.gitlab/duo/mr-review-instructions.yaml` |
| OpenAI Codex | Yes, up to 32 KiB in total | Nothing |
| Cursor | Yes | Nothing |
| Zed | Only if no `.rules`, `.cursorrules` or similar file exists | Nothing, as long as those legacy files are absent |

Two consequences:

1. Imports such as `@node_modules/@gitlab/frontend-config/agents/shared.md` are expanded by Claude Code, Gemini and Amp. These tools **load** the content of these files and paste it as raw text, which would have allowed us to load a file from a different repository, but every other tool sees it as plain text. Conclusion here, the shared rules must be written into `AGENTS.md` itself.
1. Organization-level settings do not solve this either. Some tools let an organization push rules to every user centrally, such as Claude Code managed settings and Cursor team rules. Each of these belongs to one vendor and reaches only that vendor's tool. A rule set in Claude Code managed settings never reaches Cursor, Codex or GitLab Duo, so we would have to keep one copy per tool, and tools without such a feature would get nothing. GitLab Duo is one of those tools: it has no group-level instructions today, no way to define an AGENTS.md once on a GitLab group and apply it to every project in that group. Duo only reads the AGENTS.md in the repository. These settings can still add enforcement for one tool on top, such as blocking a command for Claude Code users. They cannot be the way we share instructions.

## Where the rules live

In `gitlab-org/frontend/toolkit/config`, the project that publishes `@gitlab/frontend-config`, under a new `agents/` directory:

```plaintext
agents/
  shared.md                                  # the shared rules, written into every AGENTS.md
  skills/frontend-toolkit-<name>/SKILL.md    # shared skills, copied to .agents/skills/
  mr-review-instructions.yaml                # review-only rules for Duo Code Review
```

The project is already owned by the UI Platform team (`gitlab-org/maintainers/frontend-toolkit`) and protected by CODEOWNERS and code owner approval, see [How do we define maintainers?](004_packages_group_and_shared_setup.md#how-do-we-define-maintainers). Only that team changes the shared rules. Every other team owns the project section of its own `AGENTS.md` and can change it at any time, and can skip, freeze or drop the shared rules, see [Skipping, freezing and opting out](#skipping-freezing-and-opting-out).

People write the rules by hand and review them in merge requests. Nothing is generated by an LLM. `agents/shared.md` is its own source of truth: the toolkit owns these rules, and they are not copies of the documentation.

ADR 004 suggested moving the frontend docs distillation into this package. We drop that, because the toolkit has a different shape from the monolith:

1. The shared core is thin. Each package is different and will need its own instructions. A micro-frontend might need rules on how it must be written to have the right shape, while `frontend-utils` next to it is a pure TypeScript package. Only generic frontend practice applies to all of them.
1. Most of the development documentation does not apply to a given package. Loading it costs context in every session, and guidance that does not fit the repository can push agents the wrong way.

For a list this small, a distillation pipeline costs more than it brings. The risk left is a shared rule that contradicts the documentation, which the [docs check](#docs-check) catches. If the shared list grows a lot, we can revisit distillation.

Skills are prefixed with `frontend-toolkit-`, the name of the group, so they never collide with a repository's own skills.

## Rule, skill or local?

Every line in `AGENTS.md` costs tokens in every session, and agents follow fewer instructions well as the list grows. A skill is different: it is a folder with a `SKILL.md` file whose short description the agent sees in every session, and whose body it reads only when the task matches that description. So a skill costs almost nothing until it is needed, but the agent decides when to load it and may not.

The first question for any new instruction is whether we can avoid writing it. A lint rule, type check, test, CI job or reusable script applies to people and agents alike, and an agent cannot skip it. An instruction is the fallback for what tooling cannot cover.

Use this tree for every new instruction:

```mermaid
flowchart TD
    A[New instruction] --> T{Can a lint rule, type check, test,<br>CI job or script handle it,<br>or is it obvious from the code?}
    T -- Yes --> X[Build or reuse the tool, or leave it out.<br>No instruction needed]
    T -- No --> B{True in every repository<br>that consumes @gitlab/frontend-config?}
    B -- No --> L[That repository's project section]
    B -- Yes --> D{Matters in most sessions,<br>whatever the task?}
    D -- Yes --> R[Shared rule in agents/shared.md]
    D -- No --> S[Shared skill]
    S --> M{Must it never be missed?}
    M -- Yes --> P[Keep the skill, and add one line<br>to agents/shared.md that names it]
    M -- No --> Done[Skill only]
```

For example, let's imagine we wanted to enforce the "do not use `as` type assertions in TypeScript". We would ask ourselves:

1. Can a tool handle it? If yes, it goes in `@gitlab/frontend-config/eslint`, not in `AGENTS.md`. The agent sees the lint error when it breaks the rule and fixes it, and a person sees it in review, so there's no need to hope the instructions get picked up. The key is that this is **deterministic** and we want as much as this as possible.
1. If no tool could handle it, we would continue down the tree. Does every repository use TypeScript? If not, a shared rule confuses agents in pure JavaScript repositories and makes their context window grow for no reason. It belongs in the project section of the TypeScript repositories instead.

A rule like "explain why a type assertion is unavoidable when you need one" cannot be linted, so it goes down the tree. If every repository uses TypeScript and it matters whenever an agent writes TypeScript, it becomes a shared rule. If it only matters while migrating JavaScript to TypeScript, it becomes a `frontend-toolkit-typescript-migration` skill.

`agents/shared.md` is capped at 80 lines. The project's own CI fails above that, so growing the shared rules means removing one first. Anything more would require a larger discussion.

A good shared skill:

1. Covers one task. Two tasks are two skills.
1. Has a description that names the task and the words a developer would use for it, since the description is all the agent sees when deciding.
1. Says what to do in steps, with one short example, and links to the documentation for the rest instead of copying it.
1. Ends with how to check the result: the command to run or the test that should pass.
1. Holds no rule that must apply outside that task. Those go in `agents/shared.md`.

## How a repository gets the rules

Each repository's root `AGENTS.md` holds the shared rules between two marker comments, with its own section below:

```markdown
<!-- BEGIN agent-config
# Managed by UI Platform. Edit the Project rules section instead.
version: 1.4
sha256: 3f2a9c…
skip:
  rules:
    - FT-002
  skills:
    - frontend-toolkit-i18n
-->
## Shared rules

- [FT-001] Use `@gitlab/ui` components before writing custom ones.
<!-- END agent-config -->

## Project rules

- Run `pnpm test path/to/spec` to run one test file.
```

The begin marker is a multi-line HTML comment that holds YAML. Markdown viewers hide it, and the sync job and the drift check parse it:

1. `version` is the release the block comes from.
1. `sha256` is the hash of the text between the markers, written by the sync job. See [Drift check](#drift-check).
1. `skip.rules` and `skip.skills` list the shared rules and skills this repository leaves out. See [Skipping, freezing and opting out](#skipping-freezing-and-opting-out).
1. `frozen: true` stops syncing.

In this example the repository skips FT-002, so the agent never reads it. The project section only adds rules. It never cancels a shared one, so the agent never sees two rules that contradict each other.

The repository also carries the other files from [What each tool reads](#what-each-tool-reads):

1. `CLAUDE.md`, containing only `@AGENTS.md`.
1. The shared skills in `.agents/skills/frontend-toolkit-*`.
1. `.gitlab/duo/mr-review-instructions.yaml`. Duo Code Review reads only this file, so the sync writes the shared rules, minus `skip.rules`, into it as an entry that applies to every file, followed by the review-only rules from `agents/mr-review-instructions.yaml`. Duo then reviews against the same rules the other agents write code with.

The `@gitlab/mfe-scripts create` scaffold from [ADR 010](010_scaffolding.md) writes all of them for a new repository.

When a release of `@gitlab/frontend-config` changes something under `agents/`, a job in that release's pipeline opens a merge request in every consuming repository. A release that changes only the ESLint config or the CI templates opens nothing: those changes keep reaching repositories through the usual Renovate version bump from ADR 004.

The merge request replaces only the text between the markers, the `frontend-toolkit-` skills and the generated copies. It keeps the `skip` lists and `frozen` from the begin marker, and never touches the project section, so there is nothing to merge or resolve. That is the difference with the copy-and-diff update ADR 004 rejected, where each repository edits its copy and every update has to be merged into those edits. If a sync merge request is still open from the previous release, the job updates it instead of opening a second one.

Sync merge requests never merge automatically. The consuming repository's owners review and approve them like any other change, since the new rules change how agents work in their repository. The Merge Request template explains how to skip, freeze or opt out, see [Skipping, freezing and opting out](#skipping-freezing-and-opting-out).

## Skipping, freezing and opting out

Each repository decides, in its own `AGENTS.md`. No extra file or setting is needed.

1. **Skip a rule.** Add its ID under `skip.rules`. The sync job leaves it out of the block and the Duo review instructions, so no agent reads it. To replace it, write your own rule in the project section. We filter at sync time instead of overriding in text: an agent that reads a rule and its override has to pick one, and agents do not do that reliably. If many repositories skip the same rule, it should not be shared.
1. **Skip a skill.** Add its name under `skip.skills`. The sync job removes that skill from the repository and stops adding it.
1. **Freeze the rules.** Set `frozen: true`. The sync job skips the repository, and the rules and skills stay at the current `version`. Remove it to receive the next release.
1. **Opt out.** Delete the marked block. The sync job skips any repository without markers. Skills already copied stay until the repository deletes them.
1. **Opt back in.** Add an empty marker pair to `AGENTS.md`, `<!-- BEGIN agent-config -->` and `<!-- END agent-config -->`, then [run the sync job for that repository](#run-the-sync-job-for-one-repository). It opens a merge request that fills in the current release. A begin marker without a version means "give me the latest release": if nobody runs the job manually, the next release that changes `agents/` fills it in. Unfreezing works the same way when you do not want to wait for the next release.

An entry under `skip.rules` or `skip.skills` that the release does not contain, such as a typo or a rule that was removed, fails the sync for that repository only. The job opens no merge request for it, keeps syncing every other repository, and shows the entry and the list it is in on that repository's row in the [tracking issue](#rollout-status).

### Run the sync job for one repository

The sync job runs in `gitlab-org/frontend/toolkit/config` and targets every consuming repository unless `AGENT_SYNC_TARGET` names one. To run it for a single repository:

1. In `gitlab-org/frontend/toolkit/config`, go to **Build** > **Pipelines** and select **New pipeline**.
1. Select the `main` branch.
1. Add the variable `AGENT_SYNC_TARGET` with the repository's full path, for example `gitlab-org/frontend/toolkit/some-mfe`.
1. Select **New pipeline**. With `AGENT_SYNC_TARGET` set, the pipeline runs only the sync job, and only for that repository.

From a terminal, the same run is:

```shell
glab ci run --repo gitlab-org/frontend/toolkit/config --branch main \
  --variables AGENT_SYNC_TARGET:gitlab-org/frontend/toolkit/some-mfe
```

The job uses the bot token, which is a protected variable, so only people who can merge into `main` of `toolkit/config` can run it. That is the UI Platform team. Other teams ask the UI Platform team to run it, or wait for the next release that changes `agents/`.

## Rollout status

Each release that changes `agents/` gets a tracking issue in `toolkit/config`, opened by the sync job. Its description is a table with one row per consuming repository:

| Repository | Merge request | State | Skipped rules | Skipped skills |
|---|---|---|---|---|
| `toolkit/frontend-utils` | !12 | Merged | FT-002 | `frontend-toolkit-i18n` |
| `toolkit/frontend-tests` | !34 | Open, 5 days | none | none |
| `toolkit/some-mfe` | none | Frozen at v1.3 | FT-001, FT-003 | none |
| `toolkit/other-mfe` | none | Opted out | all | all |
| `toolkit/third-mfe` | none | Sync failed: `skip.rules` has unknown FT-009 | FT-009 | none |

A scheduled job refreshes the table every day and closes the issue when no merge request is left open. The UI Platform team can see who has the new rules, who is behind, and who left, without blocking anyone. The Skipped rules and Skipped skills columns list every entry under `skip.rules` and `skip.skills` in that repository's begin marker, so we can see exactly which rules and skills each repository rejects. A rule or skill that many repositories skip is one to rewrite or delete.

## Drift check

`ci/base.yml`, which every package already includes (ADR 004), gets a job that:

1. Hashes the text between the markers and compares it with `sha256` in the begin marker. It fails if they differ, which means a person or an agent edited the block by hand. Changes belong in `toolkit/config`, or in the project section with the shared rule skipped. The check needs no copy of the release and no skip logic, since the sync job hashed the block it wrote.
1. Fails if `.cursorrules`, `.windsurfrules` or `.rules` exist, since some tools read those instead of `AGENTS.md`.
1. Passes when there is no marked block, since that repository opted out.
1. Passes when the begin marker has no `version` or `sha256` and the block is empty, since that repository is waiting for its first sync. A marker without `sha256` around any text fails.

## Docs check

The shared rules are not derived from the [development documentation](https://docs.gitlab.com/development/), but they must not contradict it. A scheduled job in `toolkit/config`:

1. Runs an agent over `agents/shared.md`, the shared skills and the frontend development documentation.
1. Opens an issue for the UI Platform team for each contradiction it finds.
1. The team fixes the rule, or the documentation if that is the stale side.

The agent only flags problems. A person writes every fix, so there is no generated text to review.

## Considered and rejected

1. **Distilling the frontend documentation into the package.** See [Where the rules live](#where-the-rules-live).
1. **Pointing to the shared file instead of copying it,** through `@` imports, a path into `node_modules` or a URL. Most tools treat the pointer as plain text. Duo in the GitLab UI and fresh clones in CI have no `node_modules`. Claude Code needs a one-time approval for files outside the repository and cannot ask for it in a non-interactive run.
1. **A Git submodule.** A clone without `--recurse-submodules`, including most CI jobs and cloud agents, gets an empty directory and no error.
1. **Renovate bump plus a sync command.** Renovate bumps `@gitlab/frontend-config` and the drift check tells someone to run a command that rewrites the block. Every Renovate merge request would fail until a person runs it.
1. **Organization-level settings in each tool.** Each covers one tool, and Duo has no group-level `AGENTS.md`. We may still use Claude Code managed settings to enforce permissions, separately from this record.
1. **A separate `agent-config` project.** It would duplicate the ownership, release and CI setup that `toolkit/config` already has.
1. **Merging sync merge requests automatically.** Owners of each repository should see and approve rule changes that affect their work.

## Decision

1. Shared AI instructions live under `agents/` in `gitlab-org/frontend/toolkit/config`, owned by the UI Platform team and written by hand. The scope is the toolkit group, not `gitlab-org/gitlab`.
1. New instructions follow the [Rule, skill or local?](#rule-skill-or-local) tree. The shared file is capped at 80 lines, and most shared guidance is skills.
1. Every repository commits the shared rules between markers in its root `AGENTS.md`, plus a `CLAUDE.md` with `@AGENTS.md`, the `frontend-toolkit-` skills, and Duo review instructions that include the shared rules.
1. A release that changes `agents/` opens a sync merge request in every consuming repository, and a tracking issue that shows each one's state. Other releases do not. Sync merge requests are approved by the repository's owners, never merged automatically.
1. Repositories skip rules by ID, skip skills or freeze the rules from YAML in the begin marker. The sync job filters skipped rules out, so agents never read a rule and its override. Repositories opt out by deleting the block, and opt back in with an empty marker pair, which the next sync fills with the latest release.
1. A job in `ci/base.yml` catches hand edits to the block, through a hash in the begin marker, and legacy instruction files.
1. A scheduled docs check in `toolkit/config` opens an issue when a shared rule contradicts the development documentation. The shared rules are not distilled from the documentation.
1. This answers ADR 004's open question 9.

## Consequences

1. Every change to `agents/` creates one merge request per consuming repository. Keeping the shared file short and putting most guidance in skills keeps rule changes rare, and repositories can skip skills they do not want.
1. The sync job needs a bot account with Developer access on every consuming project, and its token must be rotated.
1. A rule change reaches a repository only when that repository merges the sync merge request, the same as a version bump.

## Open questions

1. Which bot account and token does the sync job use, who owns it, and how is the token rotated? The `duo-ui` project's token expires every month today, which is painful to keep up with by hand. A scheduled job could rotate the token through the API before it expires and update the CI variable.
1. GitLab documents group-level Duo Code Review instructions, but [epic 21504](https://gitlab.com/groups/gitlab-org/-/epics/21504) still lists them as a proposal. If they ship, the shared review instructions can move there instead of being copied.

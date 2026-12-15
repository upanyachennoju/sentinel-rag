---
title: "MR Risk Labeler"
description: "How the MR Risk Labeler rates merge requests as low, medium, or high risk, and how that rating changes who must review and approve them."
---

## Overview

The MR Risk Labeler rates each merge request as low, medium, or high risk. The rating decides
how much human review it needs. It is live in `gitlab-org/gitlab` and in
each project whose rules say `mode: live`, and other projects are [onboarding](#pilot-projects). It is part of the
[Non-Linear Productivity team's](/handbook/engineering/architecture/non-linear-productivity/)
[MR Bot](https://gitlab.com/groups/gitlab-org/-/work_items/24135) project.

This is the agentic approval path Compliance supports; other paths, such as GitLab Duo
approving and the author merging, are not. If your team uses another agent to approve merge
requests, ask in `#non_linear_productivity_initiatives` and we'll help you migrate.

## What the rating means for you

![Who can merge, by author and risk. Low risk: @gitlab-bot approves; an author who is a maintainer or in the merge group can self-merge, and other authors need someone with merge rights to merge without a human review. Medium risk: an author who is a maintainer or in the merge group can self-merge after GitLab Duo and then @gitlab-bot approve, in projects on the maintainer path; for other authors, a human maintainer approves. High risk: no self-merge; a human maintainer approves.](/images/handbook/engineering/architecture/non-linear-productivity/mr-self-merge-risk-matrix.svg)

| Author | Low | Medium | High |
| --- | --- | --- | --- |
| Neither a maintainer nor in the merge group | `@gitlab-bot` approves; no human review, but someone with merge rights merges | A human maintainer approves | A human maintainer approves |
| In the merge group | `@gitlab-bot` approves; you merge | `@gitlab-bot` approves after GitLab Duo does; you merge ([maintainer path](#how-approval-works) only) | A human maintainer approves |
| Maintainer | `@gitlab-bot` approves; you merge | `@gitlab-bot` approves after GitLab Duo does; you merge ([maintainer path](#how-approval-works) only) | A human maintainer approves |

A Maintainer here is anyone with Maintainer or Owner access to the project, whether as a direct
member, inherited from a parent group, or through an invited group.

The merge group is `gitlab-org/allowed-to-merge`. Its direct members can merge into `master` in
`gitlab-org/gitlab` without the Maintainer role. It applies to that project only. See
[Am I in the merge group?](#am-i-in-the-merge-group)

At every risk level:

- You can always ask a person to review.
- Resolve GitLab Duo's findings before merging.
- `@gitlab-bot`'s approval counts only on [CODEOWNERS](https://gitlab.com/gitlab-org/gitlab/-/blob/master/.gitlab/CODEOWNERS)
  entries that list `@gitlab-bot`. A path whose entries do not list it still needs a code owner.
- Only people with merge rights can press merge. In `gitlab-org/gitlab`, those are Maintainers
  and direct members of the merge group.
- A push withdraws `@gitlab-bot`'s approval, and the new commit is rated again.
- A person must approve a change subject to SOX or FedRAMP controls, whatever its rating, as the
  [Code Review Guidelines](/handbook/engineering/workflow/code-review/#maintainer) require.

## When it runs

It runs when a merge request is opened, marked ready, or pushed to, or when its target branch
changes. It skips merge requests
that are drafts, closed, community contributions, from forks (other than the dependency bot's
own), or labeled `~"automation:prevent-risk-flow"`.

## How the rating works

Each project's rules live in
[`gitlab-merge-request/instructions/<project-id>/`](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/-/tree/main/instructions),
protected by `CODEOWNERS`. They are read from that repository's default branch, never from the
merge request being rated. A merge request cannot change the rules that judge it.

1. Each changed file is matched to an **area**, such as `docs`, `specs`, `db`, or `code`.
1. A model rates each area against that area's **rubric**.
1. Some areas have a **floor**, a minimum tier. For example, `db` and `authz` are never below
   high.
1. The merge request gets the **highest** area tier. One high-risk file makes it high risk.

The rating reflects the cost of a mistake, not the size of the diff. If any file matches no
area, or the diff is too large, the merge request gets no rating and goes through normal
review.

For `gitlab-org/gitlab`, see the
[areas and floors](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/-/blob/main/instructions/278964/mr-risk-rules.yml)
and the [code rubric](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/-/blob/main/instructions/278964/code.md).

### Labels

| Label | Meaning |
| --- | --- |
| `~"gitlab-bot::risk::<tier>"` | The overall rating. Use this one. |
| `~"gitlab-bot::auto-approve"` or `::manual-approve` | Whether a person is needed |
| `~"<area>-risk::<tier>"` | Each area's rating |
| `~"gitlab-bot::category::project-rules"` | The rule set applied: the project's own rules |

These are the names in a live project. In a project that is not live, each label carries a
`test-` prefix and nothing acts on it.

The labeler also posts an internal note (visible to Reporter and above) listing each area's
rating and a feedback link.

## How approval works

[`triage-ops`](https://gitlab.com/gitlab-org/quality/triage-ops/-/blob/master/triage/processor/mr_approval_flow/reconcile_approval.rb)
approves as `@gitlab-bot`. It approves only on the latest rating of the current commit, from a
run that `triage-ops` started. Per-project settings are in
[`config/mr_approval_flow.yml`](https://gitlab.com/gitlab-org/quality/triage-ops/-/blob/master/config/mr_approval_flow.yml):
which merge requests the labeler rates (`scopes`), whether `@gitlab-bot` approves (`approve`),
and which merge requests it also sets to auto-merge (`auto_merge`).

- **Low risk:** `@gitlab-bot` approves. An author with merge rights can merge; otherwise someone
  who has them merges without reviewing. Where the project's `auto_merge` setting covers the merge
  request, `@gitlab-bot` also sets it to auto-merge; in `gitlab-org/gitlab`, that is bot dependency
  updates only.
- **Maintainer path:** for a merge request rated low or medium whose author has Maintainer or
  Owner access to the project, `@gitlab-bot` approves once GitLab Duo has approved the rated
  commit, as long as no reviewer has requested changes, no commit comes from `@gitlab-bot` or
  GitLab Duo, and it is not from a fork. The access counts however it is held:
  direct, inherited from a parent group, or through an invited group. In `gitlab-org/gitlab`, an
  author who is a direct member of the merge group qualifies as well, for a merge request into
  `master`. The author merges. The path runs only in projects that set `maintainer_path` in
  `config/mr_approval_flow.yml`, such as `gitlab-org/gitlab`, and only while the
  `MR_RISK_MAINTAINER_PATH` CI/CD variable in `triage-ops` is `1`. The FAQ lists
  [every condition](#can-i-merge-my-own-medium-risk-merge-request).

A push or a change of target branch withdraws the approval at once. So does a switch to draft, a
removed rating label, or adding `~"automation:prevent-risk-flow"` or
`~"Community contribution"`. On the maintainer path, the approval is also withdrawn when GitLab
Duo's approval no longer stands or a reviewer requests changes.

## Pilot projects

The labeler is live in `gitlab-org/gitlab` and in each project whose `mr-risk-rules.yml` says
`mode: live`. The
[table of projects in `instructions/README.md`](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/-/blob/main/instructions/README.md)
lists every project that has rules, live or not, and links to each one's rules. Other projects are
onboarding. The pilot is tracked in the [pilot issue](https://gitlab.com/gitlab-org/gitlab/-/work_items/638927) (internal).
To onboard, follow the
[onboarding steps](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/#onboarding-a-project-to-the-mr-risk-labeler).
Community contributions and merge requests from forks, other than the dependency bot's own, are
out of scope.

## FAQ

### How do I retry the risk flow?

- **To get a rating `@gitlab-bot` can approve on:** mark the merge request as draft, then ready
  again, or push a commit.
- **To see a new rating only:** comment with a mention of the labeler's service account for your
  project's top-level group, such as `@ai-mr-risk-labeler-gitlab-org` for a project under
  `gitlab-org`. The account is a member of every project the labeler runs in, and its name
  starts with `ai-mr-risk-labeler-`. The labeler replies with
  a link to the agent session. This run does not lead to an approval, and it withdraws any
  approval `@gitlab-bot` already gave.

### Why does my merge request have no rating?

It may be a draft, a community contribution, from a fork other than the dependency bot's own, or
labeled `~"automation:prevent-risk-flow"`, or it may touch a file no area covers. It goes through
normal review.

### The rating looks wrong. What do I do?

Use the feedback link in the labeler's note, and request a human review if needed. To change
your project's rules, open a merge request against its
[`instructions/` folder](https://gitlab.com/components/agents-and-flows/gitlab-merge-request/-/tree/main/instructions).

### Can I merge my own medium-risk merge request?

Only on the maintainer path, when all of these are true:

- Your project has the maintainer path turned on, as `gitlab-org/gitlab` does. Check for
  `maintainer_path` in
  [`config/mr_approval_flow.yml`](https://gitlab.com/gitlab-org/quality/triage-ops/-/blob/master/config/mr_approval_flow.yml).
- The `MR_RISK_MAINTAINER_PATH` CI/CD variable in `triage-ops` is `1`.
- You have Maintainer or Owner access to the project. It counts however you hold it: as a direct
  member, inherited from a parent group, or through an invited group. In `gitlab-org/gitlab`,
  being a direct member of the merge group counts as well, for a merge request into `master`.
- GitLab lets you merge into the target branch.
- GitLab Duo approved the rated commit.
- Nobody has requested changes.
- No commit comes from `@gitlab-bot` or GitLab Duo, or carries a `Duo-Session:` trailer.
- It isn't from a fork, and it isn't labeled `~"automation:prevent-risk-flow"`.

To know for sure, look for `@gitlab-bot`'s approval and its internal note saying it approved
**on the maintainer path**. If they're there, you can merge. If not, a human maintainer
approves.

### `@gitlab-bot` approved, so why can't I merge?

- A path you changed may have a CODEOWNERS entry that doesn't list `@gitlab-bot`, so a code
  owner still has to approve.
- You may not have merge rights. Ask someone who has them to merge; they don't need to review.
- Check GitLab Duo's findings, unresolved threads, and the pipeline.

### Am I in the merge group?

You are if you are a direct member of
[`gitlab-org/allowed-to-merge`](https://gitlab.com/groups/gitlab-org/allowed-to-merge/-/group_members)
(internal). The group's Members page also lists everyone it inherits from `gitlab-org`. They are
not in it. GitLab emails you when you are added.

Membership is managed centrally, and the group takes no access requests. If you think you should
be in it, ask in `#non_linear_productivity_initiatives` on Slack.

### Can I still ask a person to review?

Yes. Request a reviewer as usual. That doesn't withdraw `@gitlab-bot`'s approval, on either
path, and you don't need to remove it. If auto-merge is set and you want to wait for the review,
cancel it. On the maintainer path, `@gitlab-bot` withdraws its approval if a reviewer requests
changes.

### Who do I contact?

Ask in `#non_linear_productivity_initiatives` on Slack. Link the merge request when you report a
problem.

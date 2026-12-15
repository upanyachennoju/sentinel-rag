---
title: "Non-Linear Productivity"
description: "The Non-Linear Productivity (NLP) team: our vision for an agentic software development lifecycle, where we start, what we measure, and how to work with us."
---

## Vision

Non-Linear Productivity (NLP) is an engineering team in the Scale & Architecture
organization. Our vision is to make GitLab's developer productivity scale
non-linearly: we find the bottlenecks throughout the software development
lifecycle, from an idea to a change customers are using, and address them with
agentic, AI-enabled solutions, with agents doing the routine work and people
deciding where their judgment matters. The team uses a data-driven approach to
identify those bottlenecks and to measure the impact of its work on productivity
and quality.

We are internal facing: GitLab is our customer, and we build on GitLab for
GitLab. The team tries the AI features that Development ships on its own work
first, before proposing them more widely. Where a Duo feature does the job, we
adopt it, measure it, and feed requirements back; where none does, we build the
fix into GitLab's own development process. What we learn about running an
agentic lifecycle at GitLab's scale goes back to the groups that build those
features.

### Where we start: review

We start with the step where GitLab waits longest. Most of a merge request's
life is spent waiting for a person. The direction for this stage is a shorter
wait between ready and merged, with humans in the loop only where their judgment
is needed. Progress toward it is judged together with the safety guardrails, not
instead of them. Review is the first stage of the vision, not the whole of it.

### Where we go next

Once review stops being the wait, the bottleneck moves. We follow it along the
lifecycle, one stage at a time, and only widen what agents do once the
evidence shows the previous step is safe.

![Diagram of the Non-Linear Productivity vision: five lifecycle stages from idea to customer, with agents doing the routine work and people applying judgment where it matters, resting on two foundations, trusted engineering productivity data and controls auditors can test.](/images/handbook/engineering/architecture/non-linear-productivity/nlp-vision-lifecycle.svg)

| Stage | Where we want to get to |
| --- | --- |
| Idea to code | A developer works with an agent that understands intent across codebases and drafts the plan; well-scoped issues can go from issue to merge request with a person reviewing the result rather than writing every line. |
| Code to merge request | Changes are reviewed and fixed before a merge request opens, so the first version is already close to mergeable. |
| Merge request to merge | Review follows risk, not role. A low-risk change merges once GitLab Duo's findings are addressed and the required checks are green, with no human review. A medium-risk change needs one human reviewer, who may be the engineer who steered the agent. A high-risk change, such as a database schema change or a material change to authentication, billing, secrets, customer data or a public API contract, needs a second independent reviewer. Every engineer is eligible to be listed in CODEOWNERS, and the team that owns an area writes its risk rules. Agents keep pipelines green and carry approved work to merge, under controls auditors can test. Code in scope for SOX keeps its own rules. |
| Merge to production | The pipeline repairs its own failures, and every revert or incident is traced back to the path that let it through. |
| Production to customer | Incidents are run by their DRI while agents handle the updates, and usage of what we ship tells us whether it delivered value. |

Two foundations sit under every stage: one trusted source for engineering
productivity data, and controls that compliance and auditors can test. Neither
is optional; they are what let autonomy grow safely.

## Why "Non-Linear" Productivity

Generating code is becoming trivial. The difficult part is getting that code into
customers' hands in a production-ready manner: A/B tests, rollout plans, rollback
plans, and everything else that surrounds a change once it exists. Those steps,
not authoring, are where the bottleneck now sits, and today at GitLab that
includes the time it takes to review code.

A related premise is that review effort should move. Conventions, style and
structure can be enforced by tooling and agents before a person sees a change;
maintainability stays a requirement, checked earlier and more consistently.
Human review then goes where judgment matters: correctness, security, risk and
intent.

This project is the engineering-practice counterpart to the argument Bill Staples
makes in [When code is abundant](https://about.gitlab.com/blog/when-code-is-abundant/):
code production is becoming abundant while good software is not, so the constraint
moves from producing code to *trusting* it. That post also names the economic unit
this project optimizes for - **cost per accepted change**, which includes
generation, environment setup, context, verification, review, remediation, and
governance. Collapsing only the generation term moves the queue rather than
shortening it.

If productivity is going to scale non-linearly, the constraint has
to move away from human throughput at each step of the delivery path.

## Principles

1. **Measure before we ask.** We find the bottleneck in the data before we propose
   a change, and we measure our own merge requests before we ask anyone else to
   change theirs.
1. **Experiments, not rollouts.** Each change states the metric it is meant to
   move before it ships, runs where it can be compared against a control, and
   has a stop condition.
1. **One human owns the outcome.** Agents can route, verify, approve low-risk
   changes and keep approved work moving; a person remains accountable for what
   merges. Review follows risk in projects where the
   [MR Risk Labeler](/handbook/engineering/architecture/non-linear-productivity/mr-risk-labeler/)
   is live: none for low, one person for medium, two for high. The team does
   not set approval rules; the
   [code review guidelines](/handbook/engineering/workflow/code-review/#risk-based-review)
   do. Risk rules are written per project. The team writes them for each
   onboarded project today, and the direction is for the team that owns an area
   to write its own.
1. **Safety is measured, not assumed.** Any path that removes a human from review
   is judged on reverts, incidents and review depth before it widens.
1. **Data as code.** Metric definitions and queries live in one place, are
   reviewed like code, and every report uses the same cut.
1. **The handbook is the source of truth.** If the handbook and an automation
   disagree, the automation is wrong.

## Team

The team reports to the Senior Engineering Manager, Non-Linear Productivity, and
is sponsored by the VP of Engineering for Scale & Architecture. The Senior
Engineering Manager is the DRI for this page. Members are listed from the
company directory:

{{< team-by-manager-slug "mattkorich" >}}

Open roles are listed on the [GitLab jobs board](https://about.gitlab.com/jobs/).

NLP is not a product team: it does not ship features to customers. It builds
automation into how GitLab develops GitLab, adopts Duo features where they fit,
measures the effect, and feeds back what it learns to the groups that own code
review, approvals and agent features.

## Measurement

Data is a compass to optimize with. The team's speed measure is median cycle
time: the time from a merge request being marked ready to being merged. It
measures team capacity, not individual output, and no single metric decides
performance. Alongside it the team tracks the guardrails that keep speed honest:
revert rate within 30 days, human review comments per 100 lines changed, and
incidents linked to merged MRs. Speed is not allowed to improve at the expense
of the guardrails.

What matters most is that the numbers are right and consistent. Definitions,
exclusions and queries are kept in one place
([scope definitions](https://gitlab.com/gitlab-org/gitlab/-/work_items/634299))
so every report uses the same cut; current figures live in the
[NLP program epic](https://gitlab.com/groups/gitlab-org/-/work_items/24133).
Community contributions and time in Draft are excluded. No per-person figures
are published.

## What we have learned

Most of a merge request's life is a person waiting on a person, not on CI or on
AI review. Each additional human in the review loop is associated with a much
longer wait to merge, at every MR size, and a second review that starts after
the first approval is the most expensive wait of all. Review also tends to stall
while a pipeline is red. These are observations to take to the maintainers and
teams that own each area, not norms the team sets. This is why our
work targets human waits and pipeline recovery first, and widens agent approvals
only behind controls that Security Assurance has approved and auditors can test.
Current figures are in the program epic.

## Where we focus

This is the current stage of the [Vision](#vision): getting a ready merge request
merged. The work falls into four themes. Projects, owners, status and estimates
live in the [NLP program epic](https://gitlab.com/groups/gitlab-org/-/work_items/24133)
and change there, not here.

1. **Fewer human waits.** Review matched to risk where the MR Risk Labeler is
   live (none for low, one person for medium, two for high), and proposals the
   team brings to guideline owners and groups with data: a first look and an
   author response within working hours, and one complete review instead of
   several rounds.
1. **Agents carry the merge request.** Reviewer routing, pipeline recovery,
   low-risk approvals and the walk to merge, behind controls that auditors can
   test. What merges without a person is set per project. In
   `gitlab-org/gitlab`, that is low-risk bot dependency updates only, and a
   person merges every change a person writes. Low-risk approvals run through
   the
   [MR Risk Labeler](/handbook/engineering/architecture/non-linear-productivity/mr-risk-labeler/).
1. **Pipeline reliability**, owned outside the team and supported by it: fewer
   failures the change did not cause, and a merge train that keeps moving.
1. **Measurement as a compass.** Consistent, trustworthy numbers so each theme
   can be shown to work. The team measures its own effect; it does not build
   data platforms.

## How we decide what to work on

Every proposal, from this team or anyone else, is triaged on five fields:

1. Which phase of the MR it shortens: pickup, review, CI, or merge.
1. Its expected effect on the waits in the merge request path, from the data.
1. Whether it needs a Compliance decision before it can run.
1. Effort: days, weeks, or a quarter.
1. Who owns it.

Changes that touch how engineers work follow the same path every time:

1. A work item under the program epic, with the five fields above.
1. Dry run: the automation records what it would have done, long enough to count
   the results.
1. Pilot on a small set of repositories, label-only first, with the owning teams
   opted in. The
   [code review guidelines](/handbook/engineering/workflow/code-review/#maintainer)
   require risk criteria that a maintainer has approved, and the maintainer
   stays accountable for what is delegated to an agent. The team writes the
   rules for each onboarded project today; the direction is for the team that
   owns an area to write its own.
1. Announcement in `#development` before anything reaches people's MRs, with time
   for feedback.
1. Widen one category at a time while the guardrails hold for a full observation
   window.
1. The handbook is updated to match.

Widening what merges with no person involved is gated by the conditions in the
[agentic approval compliance work](https://gitlab.com/groups/gitlab-org/-/work_items/24136),
such as a post-merge validation review of every change merged that way.
Community contributions are out of scope for any change to approval rules or
merge permissions.

## Working with us

`#non_linear_productivity_initiatives` is the public channel for this work. Use it to:

- Propose an idea or a bottleneck you see in the merge request path. We turn it
  into a backlog item you can follow.
- See the regular readout: what moved, what did not, and what the data says next.
- Hear about changes before they reach your MRs (auto-approvals, new labels, pilot
  repositories) and push back while there is still time.
- Report a problem with any NLP automation. Link the MR; we answer and track it.

Email reaches the whole team at [nlp@gitlab.com](mailto:nlp@gitlab.com).

Discussion happens in the channel; decisions are recorded in the work items.

## Long-Term Initiatives

These are the larger bets behind the stages in the [Vision](#vision). Each one
starts as a spike and earns its place in [Where we focus](#where-we-focus) when the
data shows it is the next bottleneck.

### Shift work left of the merge request

It is already the [author's and their agents' responsibility](https://docs.gitlab.com/development/code_review/#the-responsibility-of-the-merge-request-author)
to produce code that would be acceptable to others, humans and agents alike.
This initiative makes that easier by helping authors get to a good first version
from the start. When the first iteration of a merge request is already good,
reviewers spend less time going back and forth, and authors spend less calendar
time getting their change in.

The foundation for this is `/review` in GitLab Duo, which allows a change to be
reviewed and fixed locally before a merge request is even created. Beyond that,
a developer sidekick that works across codebases shortens the path from idea to
code, and, further out, an autonomous developer takes a well-scoped issue all the
way to a merge request. We expect to adopt these from GitLab Duo as they mature
rather than build our own. Early iterations will not be perfect; the intent is
to improve them continuously.

### Reduce the pipeline bottleneck

Once better code can be generated more quickly, it also needs to reach
production quickly. The goal is to use agents at every step of the pipeline to
automate work and remediate failures, for example:

1. Flaky merge pipelines, which can be handled automatically.
1. Merge requests sitting idle and waiting on something, where an agent can take
   action: reviewing, fixing, or finding another reviewer when the first one is
   unavailable.

This is the same shift described in *When code is abundant*: the pipeline stops
being a gate at the end of development and becomes the system that runs the
development loop itself - generate, build, test, validate, review, remediate,
repeat - close to the code, the context, and the controls.

### Guard production and close the loop to customers

Faster merging only helps if what merges is safe and useful. A regression guard
would tie every revert and incident back to the merge path that let it through,
and nothing on the automated path widens until the last widening has a clean
observation window. An incident assistant would handle communications and
status so the DRI can run the incident, and link what happened back to the
issues and merge requests involved. Usage data on what we ship would close the
lifecycle at customer adoption rather than at deploy.

### Architectural modularization (long term)

For agents to carry a change to production without a person at each step, while
a named person still owns the outcome, the architecture has to make it safe to
roll out a change in minutes to a defined corpus of customers without affecting
any other customer. This is not only feature flags and not only cellularization,
but broader than both. It requires tooling investments as well as architectural
change, and it will not happen overnight.

Removing the handoffs that do not need human judgment, with one accountable
owner kept, is a governance problem as much as an architectural one. *When code
is abundant* frames this as autonomy being governed rather than granted: the
agent can be creative, and the system decides where creativity stops.
Deterministic gates, isolation, verification, policy, and evidence are what let
autonomy expand safely.

## Expected Trade-Offs

Most MR time is people waiting on people, so the near-term work removes waits
rather than adding review. Two trade-offs are accepted on purpose:

1. Someone is accountable for every change. For a low-risk change that merges
   with no human review, that is the engineer who wrote or steered it. For a
   change a bot wrote, it is the accountable maintainer, who reviews it after it
   merges, as the code review guidelines require. Where the MR Risk Labeler is
   live, a medium-risk change has one human reviewer, and a high-risk change a
   second, independent one. The agent-approval path grows as controls are
   proven, not as fast as the technology allows.
1. Fast-tracking simple MRs means the MRs that reach a human reviewer are, on
   average, the harder ones.

## Further Reading

- [When code is abundant](https://about.gitlab.com/blog/when-code-is-abundant/) -
  Bill Staples on why the constraint moves from producing code to trusting it, the
  three modes of agentic development, and the durable layer of context,
  verification, and governance an enterprise needs around agents.
- [Code review guidelines](https://docs.gitlab.com/development/code_review/) - the
  review and approval rules this work operates within.
- [Low-risk approval automation index](https://gitlab.com/gitlab-org/gitlab/-/work_items/622605) -
  the running list of agentic approval flows and their status.

---
title: Design truths
description: >-
  Three beliefs about how GitLab should treat its users, each paired with a test question for judging real design work.
---

> The product does the work. A user makes the call.

The truths aim for focus and a clear next step, so work never stalls because the user had to go figure out what to do. They hold for any design, and matter most where the product acts on a user's behalf: automation, defaults and AI. Accessibility is the floor under all three.

People and agents ask the same test questions in review: agents flag, people decide. The truths cover the experience, not how it looks, feels, moves or sounds, and they aren't principles. [What design truths are not](#what-design-truths-are-not) explains how they relate to other guidance.

## The truths

Each truth is a belief. Under it sit a test question you can ask of real work and the heuristics reviewers check. The truths are the most stable thing on this page. The heuristics are review checks, and some are more specific than the principle they echo, which is what makes them usable in a review.

Review the truths in this order. A moment that isn't earned has nothing to protect and nothing to carry.

### Earn the moment

Don't interrupt just because you can. Show up when it matters, with the right information, at the right time. Worth it, or don't do it.

> Test: Would they miss this if it disappeared?

- Make what matters to the user louder, not everything louder.
- Make dismissal effortless. Anything that can't be dismissed is an interruption.
- Help users decide faster, not give them more to read.
- Bring signals to the work. If attention had to leave the work to receive one, the signal was in the wrong place.
- Give each task one entry point, and one place the result lands.

A signal earned its moment if users acted on it and the work moved forward. That's how the signal layer measures itself. It's a measurement, not a review check.

### Protect the call

Let the product do the busywork and let users make the decision. It should still feel like their decision.

> Test: Did they decide this, or did we decide it for them?

- Design every output that needs a decision as a choice, not a verdict.
- Make reject, edit and override as easy to reach as accept.
- Lead with what was checked: what changed, what it was before and what triggered it, whether it held, and anything touched outside the request.
- Scale autonomy down as the consequence goes up.
- Name the outcome, with the action and one alternative.
- Claim only what the product can show. Label estimates as estimates, and say how sure it is.
- Never leave an empty answer. When something is off or missing, give the reason and a path forward.
- When work runs on its own, show that it's running, what it did, and why it was allowed, so the call can still be made afterward.

### Carry the context

Nobody should dig through old threads to understand what happened. Whatever someone knew, the next person knows too. No one starts from zero.

> Test: Can the next person pick this up without asking someone else first?

- Put information where the decision is made.
- Carry decisions, history and open questions into the next step.
- When the product can't give the whole picture, point to the person or source who can.

## What design truths are not

The truths judge whether an experience is good. Other guidance does other jobs, and the truths don't replace it:

- They aren't operating principles. Those govern behavior: how we work, not what we make. They come from the [E-group](/handbook/company/structure/#e-group), and the truths can't contradict them.
- They aren't the intelligent signal layer. That's a shared scale for how much attention the product asks for in a given moment, from a quiet cue to a panel that opens. The truths decide which level a moment earns.
- They aren't the design language. That's what work is made from and how it's expressed. The truths judge the experience, and the design language shapes how it's communicated.
- They aren't design principles. [Pajamas principles](https://design.gitlab.com/about/principles/) define what the product's output must do, and [product principles](/handbook/product/product-principles/) guide how we build it. Both answer to the truths: a principle can't contradict one, and the principles page should say which truth each extends. The [AI-human interaction guidelines](https://design.gitlab.com/patterns/ai-human-interaction/) hold the Duo-specific patterns in Pajamas' extended layer and work within the truths the same way.
- They aren't a product's own principles. Each product brings its own, and they set targets for the experience half of the truths. They still answer to the truths.

## Ownership and changes

Owners: [Design Expression](/handbook/upstream-studios/design-expression/) is the DRI, shared with [Design Strategy](/handbook/upstream-studios/design-strategy/).

Propose changes in a merge request to this page. Treat a change as a two-way door: ship it, use it in review, and revert it if it doesn't hold up.

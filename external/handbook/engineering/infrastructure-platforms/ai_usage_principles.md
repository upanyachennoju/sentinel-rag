---
title: "AI Usage Principles"
description: "How Infrastructure Platforms uses AI tools responsibly and effectively."
---

We build with AI agents. Under GitLab's Act 2 R&D principles, as teams adopt Software Factory, every engineer uses agents to write, test, and improve software instead of manually writing or editing code. These principles exist to make sure that the speed we gain doesn't come at someone else's expense, and instead raises the bar for everyone.

## Delegate complete tasks

Use agents for whole pieces of work, not only for suggestions while you type. Define the outcome, the constraints, and the acceptance criteria, then let the agent execute independently between checkpoints. Longer-running tasks need better inputs: the clearer the outcome and the checks, the less rework at each checkpoint.

Delegating the work does not delegate the accountability. You remain accountable for the design, quality, security, and reliability of everything you ship.

## Keep empathy in the loop

People are affected by our work. Be respectful of the time it takes someone to respond to your comment, review your code, and the stress that being on-call creates when there are incidents. If AI helps you work faster, use some of that additional free time to make your communication with others more thoughtful and impactful.

## Communicate as yourself

Using AI to help frame or structure a response is fine. The end result should still be yours. When you're talking to another person, whether in an MR comment, a Slack thread, or (for some reason) an email, they deserve a response that reflects your actual understanding in your own voice. Using AI to summarise a long thread or large amounts of text is okay, but let people know that's what you've done so they can give it the appropriate level of scrutiny.

## Good input, good output

AI is only as useful as the context it has to work with. Our documentation and code are that context. Keeping them accurate, well-structured, and up to date isn't just good practice, it directly improves the quality of what AI can help us produce.

## Own what you ship

Whether hand-written or generated, the work you produce should be something you're proud to put your name against. That doesn't only mean code quality. A largely generated internal tool that solves a pain point for the team is something to be proud of, even if the code itself is throwaway.

## Match scrutiny to impact

Not all code carries the same risk. Infrastructure configuration, our observability stack, anything with SLAs or on-call implications: these need the same rigorous review regardless of how they were produced. Plausible is not the same as correct, and if you haven't verified it, don't merge it.

On the other hand, internal tooling with a minor or non-existent failure mode doesn't need the same level of rigour. If it's something you wouldn't have had time to build by hand anyway and worst case of it not working is a small inconvenience, treat it accordingly.

For code that is not in scope for SOX controls, we apply GitLab's risk-based review model:

- **Low-risk** changes merge automatically once GitLab Duo review findings are addressed and the required checks pass, with no human review.
- **Medium-risk** changes need one human reviewer, who may be the engineer who steered the agent.
- **High-risk** changes need a second, independent human reviewer. These include database schema changes and material changes to authentication, billing, secrets, customer data, or public API contracts.

Every change must pass the applicable automated checks: a green pipeline, clean security scans, close to 100% test coverage of the changed lines, and functional tests for new behavior.

Each project defines risk rules for each area of its code, and a change takes the highest rating of any area it touches. Some areas, such as database migrations or authentication, are always high-risk. When a project writes its rules, infrastructure configuration, our observability stack, and anything with SLA or on-call implications should not be rated low-risk. Internal tooling with a minor or non-existent failure mode usually can be.

## Know what you spend

We manage AI spend through visibility and outcomes, not arbitrary rationing. Know what you and your team are spending on AI tools, understand material changes, and look into unusual increases. Extra inference spend is a good trade when it meaningfully reduces human effort, cycle time, or rework. Judge that trade by the total cost of producing a high-quality accepted change.

---
title: Engaging Staff+ Engineers in Growth
description: "When and how to involve Staff+ engineers in Growth initiatives, and how their role relates to the Engineering DRI"
---

## Overview

Growth has Staff+ engineers whose scope extends beyond a single team. This page explains when to involve them, which role they take on a given initiative, and how that role relates to the [Engineering DRI for Large-Scale Initiatives](engineering_dri).

It builds on [Engineering IC Leadership](/handbook/engineering/careers/ic-leadership/), which describes four Staff+ archetypes (Tech Lead, Architect, Solver, and Right Hand) and expects Staff+ engineers to exhibit behavior from all of them. The role a Staff+ engineer plays changes from initiative to initiative, so this page helps the team choose it deliberately.

## When to involve a Staff+ engineer

Involve a Staff+ engineer when an initiative enters [Problem Validation](initiative_refinement_estimation#problem-validation), before the Engineering <abbr title="Directly Responsible Individual">DRI</abbr> is appointed and before the work is broken down, when any of the following apply:

1. The initiative spans multiple teams, groups, or codebases, or depends on work owned outside Growth.
1. The initiative establishes a foundation, pattern, or standard that later work will build on.
1. Ownership boundaries with other teams are unclear or contested.
1. The technical approach is uncertain and needs a spike or a [design document](/handbook/engineering/architecture/design-documents/).
1. The initiative has a fixed external deadline or high business visibility.
1. The initiative carries significant technical risk, such as security, data integrity, performance, or reliability.
1. The initiative changes how Growth engineers work, such as shared processes or AI tooling.

A Staff+ engineer is usually not needed for single-team feature work with clear requirements or for routine delivery.

## Choosing the role

Use the situation to choose the archetype, then decide who is the Engineering <abbr title="Directly Responsible Individual">DRI</abbr>.

| Situation | Staff+ role | Engineering DRI |
|-----------|-------------|-----------------|
| The hardest, least-specified, or most uncertain problem | **Solver**: handles the first iterations until the complexity is manageable, then hands off | Staff+ engineer at first, then handed to another engineer |
| Multi-team or foundational work | **Architect**: owns technical direction, scope boundaries, and design review | Staff+ engineer or another engineer |
| Large work that stays mostly within Growth | **Tech Lead sponsor**: reviews the breakdown, checks in regularly, and supports escalations | Another engineer, as a growth opportunity |
| A leadership decision that needs technical input | **Right Hand**: advises the EM, PM, or Director on staffing, investment, and ownership | Not applicable |

In Growth, the Engineering <abbr title="Directly Responsible Individual">DRI</abbr> holds the [Tech Lead role](/handbook/engineering/careers/ic-leadership/tech-lead/) for the initiative, and a Staff+ engineer acting as Tech Lead sponsor supports them without taking the role.

By default, prefer another engineer as the Engineering <abbr title="Directly Responsible Individual">DRI</abbr>, with the Staff+ engineer as sponsor. The Engineering counterpart is the engineer named on the epic at Problem Validation, who usually becomes the Engineering <abbr title="Directly Responsible Individual">DRI</abbr>. The Product Manager, Product Designer, and Engineering counterpart decide this with the Staff+ engineer at Problem Validation. If it isn't settled, the Engineering Manager decides, based on the team's capacity and the initiative's needs, and can change the choice later. When they decide or change it, they note the reason on the epic. The Tech Lead role can be assigned to any engineer regardless of seniority, and [technical leverage](/handbook/engineering/careers/ic-leadership/#technical-leverage) grows when Staff+ engineers help others lead instead of doing the work themselves.

A Staff+ engineer takes the Engineering <abbr title="Directly Responsible Individual">DRI</abbr> role when no engineer with enough experience is available, or when the main challenge is technical uncertainty across teams rather than delivery coordination.

## Responsibilities

| Area | Owner |
|------|-------|
| What to build and why, priority, and timeline | Product Manager |
| Staffing and capacity | Engineering Manager |
| Delivery: breakdown, status updates, and health | Engineering DRI |
| Technical direction, scope boundaries, and cross-team technical risk | Staff+ engineer acting as Architect or Solver, otherwise the Engineering DRI |
| First contact and ownership agreements with other teams | Staff+ engineer acting as Architect or Solver, otherwise the Engineering DRI |

The Product Manager aligns priorities and timelines with the other team's Product Manager, and the Engineering <abbr title="Directly Responsible Individual">DRI</abbr> coordinates dependencies after that first contact.

As a Tech Lead sponsor or Right Hand, the Staff+ engineer advises on technical direction and reviews. In every role, they don't replace capacity planning by the Engineering Manager or prioritization by the Product Manager.

## How to engage

1. Mention the Staff+ engineer on the epic, issue, or design document at Problem Validation, and say which role you are asking for. Staff+ engineers are listed in [Growth Leadership & Teams](/handbook/engineering/development/growth/#growth-leadership--teams).
1. Ask quick questions in [#sd_growth_engineering](https://gitlab.slack.com/channels/sd_growth_engineering) so the answers are visible to the team.
1. When the Engineering counterpart is chosen, record the Staff+ role on the epic.

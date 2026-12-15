---
title: "GitLab Navigation"
description: "Navigation refers to elements that aid users in moving around GitLab, which includes organization and wayfinding clues."
---

## Ownership

Navigation at GitLab is owned in four parts.

**Content and information architecture: [Design Strategy](/handbook/upstream-studios/design-strategy/).** Design Strategy owns what appears in the navigation, how it is organized, and how users move between areas of the product. This includes promotional placements in navigation chrome, such as trial prompts, upgrade calls to action, and AI entry points. Design Strategy reviews navigation proposals, determines which validation path a proposal follows, and works with proposal authors to evaluate alternatives. Examples: adding a new top-level menu item, moving a feature between sections, or repositioning the trial widget.

**Patterns and components: [Design System](/handbook/upstream-studios/design-expression/design-system/).** The Design System team owns the structure navigation is built on, including layout templates, panels, regions, navigation components, and responsive behavior. Changes that introduce a new pattern or modify a region require Design System review. When a navigation need calls for a new pattern, Design Strategy proposes it and Design System reviews it for inclusion in [Pajamas](https://design.gitlab.com/). Examples: adding a bottom toolbar, changing the number of panels, or supporting right-to-left layouts.

**Maintenance: Growth.** Growth maintains the navigation framework, including bugs, performance, accessibility fixes, and refactors, through the same process as today. Structural changes approved through this process are staffed per project.

**Decisions: Valerie Karnes and Emily Sybrant.** Final approval of navigation changes is shared between Valerie Karnes and Emily Sybrant. Both review proposals on the [full validation path](#full-validation-path). Either can approve proposals on the [limited validation path](#limited-validation-path). If they do not agree, the decision goes to the Chief Design Officer.

## Requesting a navigation change

> Note: Navigation changes need approval through the process below before implementation begins.

### What is navigation?

Navigation refers to elements that aid users in moving around GitLab, which includes their organization and wayfinding clues. The navigation experience directly impacts the usability and discoverability of our features. This document describes how we can collectively evolve the navigation while still [meeting our goals](https://about.gitlab.com/direction/foundations/personal_productivity/#navigation).

### Why do we need to be careful when changing the navigation?

In the past, teams added items to highlight new features. However, this created an overwhelming navigation structure that makes it challenging for users to find what they need. Our [quarterly GitLab SUS survey](https://gitlab.com/groups/gitlab-org/-/epics/1455) continues to highlight these recurring themes:

- The navigation is complex or confusing
- The navigation is difficult to learn
- The navigation is not intuitive

### What kind of navigation changes require approval?

While GitLab's UX allows users to navigate across the product in different ways, the focus of the approval process is on the left-side navigation. This area serves both as navigation and as a feature discovery point for users. As the navigation evolves, it's crucial that we maintain a balance between a focus on core workflows and feature visibility.

To help maintain this balance, we ask for everyone to use this process when proposing changes to the left-side navigation:

- Top-level and sub-level navigation additions
- Renaming a navigation item
- Removing a navigation item
- Changing the sort order of navigation items
- Changing navigation functionality or features
- Launching an [Experiment](https://docs.gitlab.com/policy/development_stages_support/#experiment) or [Beta](https://docs.gitlab.com/policy/development_stages_support/) feature
- Changing the viewership of a navigation item (e.g. moving from disabled by default to enabled by default)
- Adding or changing a promotional treatment on a navigation item, such as a badge or hotspot

### When to change the navigation

We only change the GitLab navigation structure through a deliberate process intended to optimize user workflows. This [NN/g video on the number of items in a navigation menu](https://www.nngroup.com/videos/number-items-navigation-menu/) summarizes the main factors that are important to consider as we iterate on our navigation. In the past, teams added items to highlight new features. However, it becomes impossible to accommodate every new feature, as this creates an overwhelming navigation structure that makes it too difficult for users to find what they need to complete their tasks.

Therefore, we **do not change the navigation** to:

- Drive adoption of a feature. Navigation should place features where users expect to find them in their workflow, which Pajamas defines as [implicit discovery](https://design.gitlab.com/patterns/feature-discovery#implicit-discovery). Moving an item higher in the sort order or enabling it by default to increase usage is not a valid reason for a change. Any promotional treatment on a navigation item, such as a badge or hotspot, must follow the Pajamas [promo element guidance](https://design.gitlab.com/patterns/feature-discovery#promo-button-and-promo-badge) and go through this process.
- Optimize for the potential future. We should be forward thinking without over optimizing. As features are developed and added, we can look into what changes may need to occur to support a growing feature.

### How do I evaluate navigation changes?

There are two main questions we need to answer for navigation changes:

1. Does this navigation proposal facilitate one of our [primary JTBDs](https://gitlab.com/gitlab-com/www-gitlab-com/-/blob/master/data/jtbd.yml?ref_type=heads)? Which job?
1. How does this change improve the workflow for users attempting to complete that job?

There are many different types of [Problem Validation research](/handbook/upstream-studios/experience-research/problem-validation-and-methods/) that could be done to learn about areas of opportunity for our navigation. The specific type of research performed should be based on the research questions and goals of the study. The following research methods and frameworks are some examples of ways research can be used to justify a new addition to the existing GitLab navigation:

1. [Contextual inquiry](https://www.nngroup.com/articles/contextual-inquiry/): This method involves observing and interviewing users as they perform tasks related to their role to understand the "why" and the "how" behind them.
   - **Example**: Users may demonstrate how they navigate through multiple menus and pages in GitLab to find their dashboards. This insight would reveal the need for a single page in GitLab to find all dashboards.
1. [Jobs to be Done (JTBD)](/handbook/product/ux/jobs-to-be-done/): This framework is a type of [foundational research](/handbook/upstream-studios/experience-research/foundational-research/) meant to learn the job(s) that customers want to accomplish within their roles. Jobs allow us to define the circumstances, goals, and outcomes of customers' work.
   - **Example**: By interviewing users, we learn that have a main job of tracking metrics to show the health of their application, so they can identify when the application is failing. This insight would suggest a gap we could fill in GitLab by adding a page for displaying application metrics.
1. [Diary study](/handbook/upstream-studios/experience-research/diary-studies/): This method is used to gain feedback from users over a period of time, so we can uncover changes that occur over days, weeks, or months.
   - **Example**: When gathering feedback about how users engage with a major change to GitLab's navigation bar, we observe that GitLab admins continuously struggle from one month to the next with locating the admin area to adjust settings. This insight would suggest we need to surface the admin area in the user interface since it is not easy to find over time.

Questions to ask to learn whether a change to the navigation is needed:

1. What are the main tasks associated with your current role?
1. Why are those tasks important? What would happen if you could not complete those tasks?
1. Show me how you perform a specific task using your existing tools.
1. What, if anything, would you improve about the process of completing that task?

After there is insight into a problem with the navigation, the proposal author works with Product Design and UX Research to evaluate the ideal solution through a subsequent [solution validation](/handbook/upstream-studios/experience-research/evaluating-navigation/#our-approach-to-evaluating-navigation-changes) study.

### How to propose a navigation change

> If your primary goal is to improve discoverability of your feature, please start by looking for other opportunities to [highlight the functionality](https://design.gitlab.com/patterns/feature-discovery/) throughout the product.

1. Before opening an issue, review the [elements and patterns for navigation in Pajamas](https://design.gitlab.com/patterns/navigation-sidebar/).
1. Review the [list of navigation changes that require approval](#what-kind-of-navigation-changes-require-approval) to make sure your change qualifies.
1. Create an issue using the [Navigation Proposal](https://gitlab.com/gitlab-org/gitlab/-/issues/new?issuable_template=Navigation%20Proposals) issue template, and add your own `group::` label. The proposal is your team's work. Design Strategy reviews it.
1. [Design Strategy](/handbook/upstream-studios/design-strategy/) reviews all navigation proposals, confirms the [request type](#request-types), and determines whether a proposal needs [full validation](#full-validation-path) or [limited validation](#limited-validation-path). Design Strategy shares feedback within two weeks and keeps the review moving so it doesn't delay shipping. If the review is delaying shipping, raise it with Design Strategy so the process can be improved rather than worked around. Proposals missing the problem or an alternative stay in `Nav request::Start` until they are complete. If the proposal introduces a new pattern or modifies a region, Design Strategy brings in [Design System](/handbook/upstream-studios/design-expression/design-system/) for review before approval.
1. After feedback, the proposal author is responsible for moving the proposal forward and seeking approval from the [navigation decision makers](#ownership).
1. The decision makers record the request type, decision, and rationale in the decision record on the proposal issue, and set `Nav request::Approved` or `Nav request::Rejected`. Recorded decisions serve as precedent for future proposals.
1. When you have approval and are ready to start implementation, follow the [navigation sidebar development guidelines](https://docs.gitlab.com/development/navigation_sidebar/).

#### Request types

Every proposal is one of three types. The type sets the validation path.

| Type | What it covers | Validation path |
| --- | --- | --- |
| Placement | A destination users return to, placed at sub-level next to related items, or a rename, removal, or reorder that brings consistency. | [Limited](#limited-validation-path) |
| Prominence | A top-level addition, an item enabled by default, an item moved up the sort order, or a promotional treatment such as a badge or hotspot. | [Full](#full-validation-path), plus [prominence evidence](#prominence-evidence) |
| Structural | A change to how the navigation works, a new pattern, or a change to a region of the sidebar. | [Full](#full-validation-path), with Design System review |

Experiment and Beta launches follow the type of change they request. An Experiment behind a feature flag at sub-level is a placement request. Experiments can't make prominence requests, including top-level additions, because prominence depends on usage evidence an Experiment doesn't have yet. If an Experiment has no related items to sit next to, it does not get its own top-level item. Where it lives is decided as a structural request on the full path.

##### Prominence evidence

Prominence is earned. Before a prominence request can be approved, the feature must already have in-context entry points in the product, and the proposal must show evidence that users look for it in the navigation. Examples of evidence include search queries, direct URL visits, documentation traffic, and support questions about where to find the feature. Usage of an in-context entry point shows that people found the feature there, not that it needs a place in the navigation.

#### Full validation path

This path applies to prominence and structural requests. Some examples of changes that need full validation are:

- Adding a top-level navigation item
- Enabling a navigation item by default
- Moving an item higher in the sort order
- Adding a promotional treatment to a navigation item
- Changes to navigation structure or functionality
- Introducing a new navigation pattern

[Design Strategy](/handbook/upstream-studios/design-strategy/) determines if your proposal should follow the full validation path. On this path, we require the following steps be completed and documented as part of the navigation proposal issue.

| Step | Requirement |
| --- | --- |
| Business case | All proposals must include a business case that identifies the underlying problem and goals of changing the navigation. Adoption or usage goals on their own do not qualify as a business case. |
| Prominence evidence | For prominence requests, in-context entry points have shipped and the proposal shows [evidence](#prominence-evidence) that users look for the item in the navigation. |
| Problem validation | Problem validation research is required to discover and verify the areas of opportunity for our navigation. |
| UX review | A UX review has been conducted with the design DRIs for the related stage group. |
| Counterpart support | The proposal is supported by product, design, and research counterparts for the related stage group. |
| Solution validation | Solution validation research is conducted to evaluate a navigation change against other potential solutions. |

#### Limited validation path

This path applies to placement requests that follow existing design patterns. Some examples of changes that may need limited validation are:

- Adding a sub-level item next to related items
- Experimental features available behind a feature flag
- New 3rd party integrations that follow the pattern of existing integrations
- Renaming, removing, or reordering items to bring consistency where there is already inconsistency

[Design Strategy](/handbook/upstream-studios/design-strategy/) determines if your proposal can follow the limited validation path. On this path, we require the following steps be completed and documented as part of the navigation proposal issue. Keep these steps lightweight so they don't delay shipping.

| Step | Requirement |
| --- | --- |
| Business case | All proposals must include a business case that identifies the underlying problem and goals of changing the navigation. Adoption or usage goals on their own do not qualify as a business case. |
| Problem validation | User research is not required to identify the area of opportunity for our navigation. |
| UX review | A UX review has been conducted with the design DRIs for the related stage group. |
| Counterpart support | The proposal is supported by product and design counterparts for the related stage group. |
| Solution validation | Proposals need to describe or visualize alternative solution(s) that surface changes at other points of the user journey. Then critically assess how well the proposed and alternative solutions address the problems and goals outlined in the business case. |

### Reconciliation process

The navigation proposal process attempts to balance a focus on core workflows and feature visibility, which means sometimes proposal authors may disagree with a navigation decision. If you feel like we've struck the wrong balance, add a comment to the proposal and:

1. Summarize why the proposal was rejected and your perspective on why this decision is incorrect
1. Mention your manager, Valerie Karnes, and Emily Sybrant
1. Request their input on the decision

---
title: "Authorization Group"
---

The Authorization group is part of the
[Security Platform stage](/handbook/engineering/development/sec/security-platform/).
Work is tracked with the `group::authorization` label.

## Planning

Our [Planning issues](https://gitlab.com/gitlab-org/software-supply-chain-security/authorization/team-tasks/-/issues?sort=created_date&state=opened&label_name%5B%5D=Planning%20Issue&first_page_size=50) are the SSOT of what we're working on now, and what we're working on next. We also have an [issue board](https://gitlab.com/gitlab-org/gitlab/-/boards/9750781?milestone_title=Started&label_name[]=group%3A%3Aauthorization) to view these from a `workflow` perspective. The engineering manager owns delivery planning and keeps the lists triaged, working with the product manager on what to build and why.

### Workflow

| Label | Definition |
| ---   | ---        |
| `~workflow::ready for development` | Ready to be picked up by an engineer. `~priority::1` being the highest priority. |
| `~workflow::scheduling` or lacking a `~workflow` label |  Shouldn't be picked up by an engineer and needs to be triaged by the engineering manager. If there is no intention of this work being done anytime soon, they should assign the ~Backlog milestone. |
| `~workflow::refinement` | Needs further investigation by engineering. After refininement, an issue should have a weight assigned and the workflow label should be updated to `~workflow::scheduling` |
| `~workflow::solution validation` | Needs Product input before work can begin |
| `~workflow::design` | Needs design input to proceed and/or is actively being worked on by UX |

## Weekly async issue updates

At the end of every week, each engineer is expected to provide a quick async update on the epic/issue they are working on by commenting on their assigned issues using the following template:

```markdown

### Async issue update

* Current status:
<!--- Please provide a quick summary of the current status (one sentence) -->

* Shipping this milestone: <!-- Not confident | Slightly confident | Very confident -->

* Scope reduction opportunities: <!-- No | Yes, ... -->

/health_status <!-- on_track | needs_attention | at_risk -->
/label <!-- ~"workflow::In dev" | ~"workflow::In review" | ~"workflow::verification" |~"workflow::blocked" -->

<!-- Please apply a :triangular_flag_on_post: emoji to this comment. Fore more information see https://gitlab.com/jayswain/automated-reporting -->
```

We do this to encourage our team to be more async in collaboration and to allow the community and other team members to know the progress of issues that we are actively working on.

## Group Members

[Authorization group](https://gitlab.com/gitlab-org/software-supply-chain-security/authorization) can be `@` mentioned on GitLab with `@gitlab-org/software-supply-chain-security/authorization`.

The following people are permanent members of the group:

{{< engineering/stable-counterparts role="Software Supply Chain Security:Authorization" >}}

## Team Google Drive

Documents are saved [here](https://drive.google.com/drive/folders/1XGKbOM46ujoZbv9HMWPtx1x2Mp4Ku3bg) for the authorization group.

## Team Meetings

We work synchronously within the team and asynchronously with other teams. The engineering manager, engineers, and partner product manager and designer work within about three hours of each other's time zones, so the team can plan, pair, and decide together in real time. New team members join within that band, and the team is moving toward it.

Until the whole team is within one band, we keep a weekly team sync with rotating AMER/APAC and EMEA/AMER friendly time slots: Tues 20:00 UTC and Weds 14:30 UTC. We [record](/handbook/tools-and-tips/zoom/) these meetings so people who can't attend can catch up.
Relevant [recordings](https://drive.google.com/drive/folders/1_QjpV0TCELapJW2sXzTOViUUWXQyVj3r) and [doc](https://docs.google.com/document/d/1NGfuCaCNtyaN1qQwARhSh9cCNZkCVG-VisdK5GyP_N4/edit?usp=sharing)

## Planning for PTO

We follow the [Engineering process for taking time off](/handbook/engineering/#taking-time-off) and [GitLab team members Guide to Time Off](/handbook/people-group/time-off-and-absence/time-off-types/).

## Group Shared Calendar

The [Authorization Group Shared Calendar](https://calendar.google.com/calendar/embed?src=c_97507fb9234d07c2561c1b1ccc98cab1462bf0364214f2cc4917eee8a86b7cdd%40group.calendar.google.com&ctz=America%2FDetroit) is used to make sure PTO events are visible to everyone on the team. Subscribe to this calendar to see events (OOO and others) associated with AuthZ engineers.

### Syncing your Time Off by Deel entries to the Shared Calendar

Below are the steps to add the calendar to Time Off by Deel:

1. Open Slack
1. Open app in slack "Time Off by Deel"
1. Go to tab "Home",
1. Click on the dropdown "Your Events", and select "Calendar Sync".
1. Under "Additional calendars to include?", click on "Add calendar".
1. Add the following calendar ID: `c_97507fb9234d07c2561c1b1ccc98cab1462bf0364214f2cc4917eee8a86b7cdd@group.calendar.google.com`

Great job! 🎉 Your PTO events will be synced to Authorization Group Shared Calendar from now on. 🚀

## Collaboration

### Code Review

We follow the engineering-wide risk-based code review process. Because this group works on components of the application that have a [far-reaching impact](/handbook/engineering/devops/#reducing-the-impact-of-far-reaching-work), many of our changes are high risk:

1. Changes to permissions, custom roles, policies, or any other authorization decision are high risk. They need a second, independent reviewer in addition to the first reviewer. The engineer who steered the agent that wrote the change can be the first reviewer but not the second. Prefer a second reviewer with authorization domain knowledge.
1. Lower-risk changes follow the standard tiers: low-risk changes merge once Duo review findings are addressed and checks are green, and medium-risk changes need one reviewer.
1. Every change needs a green pipeline, clean security scans, close to 100% test coverage of changed lines, and functional tests for new behavior.
1. Authorization-related paths, such as custom roles and policies code, are listed in `CODEOWNERS` so changes are routed to engineers with authorization context. Every engineer is eligible to be a code owner.

### Engineering Refinement

#### Overview

Engineering refinement is about creating alignment among all team members. To ensure an issue is ready to move into development and that the issue will match everyone’s expectations when the work is delivered.

The goal of the refinement process is to:

- Collaborate with stakeholders and domain experts, since often times `~group::authorization` is making changes in parts of the product owned by other teams.
- Raise any questions or concerns.
- Outline an implementation plan. This is especially important when backend changes need to unblock frontend work.
- Ensure issue is ready to be worked on.
- Breakdown a big issues into smaller tasks, so they can be picked up by different engineers or delegated to agents.
- Assign a weight to the issue or the individual tasks.

#### Agentic development

We use agents to write, test, and improve code, and delegate complete, longer-running tasks to them. Manual editing is the exception. Refinement aims to produce issues and tasks that are clear enough to hand to an agent from start to finish: a stated goal, acceptance criteria, and the tests that prove it works. Product and design counterparts also build, prototyping in working code and contributing production changes.

#### How will refinement be conducted?

- We will have a weekly meeting with rotating AMER/APAC and EMEA/AMER friendly time slots. Attendance is optional. The calendar will act as a reminder for team members to work on refinement weekly. These meetings can also promote candid discussion for other ongoing issues that engineers are facing.
- The purpose of these meetings will be to refine the issues that have been assigned the [workflow::refinement](https://gitlab.com/groups/gitlab-org/-/issues/?sort=updated_desc&state=opened&label_name%5B%5D=group%3A%3Aauthorization&label_name%5B%5D=workflow%3A%3Arefinement&first_page_size=20) label.
- If an issue requires further research, an engineer can conduct more research outside of the meeting. In a later meeting, the more refined issues can then be estimated.
- If an engineer is conducting refinement async, they can follow the steps listed below, summarize findings (and proposals if you have any) and mention other team members and involved counterparts.
- If it seems unlikely to reach an agreement during the opened discussion or there is a clear misunderstanding, it can be added as an agenda to the sync meeting. Engineers can optionally also those who might be able to help because of their expertise.

#### Steps

- Ensure the issue is fully understood.
- Check the issue description for completeness.
  - Does it have the necessary designs?
  - Is the expected functionality clearly articulated?
  - Are there dependencies? On other teams or on other issues?
- If the issue is not complete:
  - Tag `@NellyVahab` (PM) or `@jpr0c` (EM), so they know that the item can not be fully groomed. They can help complete the issue and outline what is needed.
- Break down the issue into tasks.
  - If the issue requires both frontend and backend work, then we can create different tasks to divide that work. This will allow different engineers to collaborate on the issue together.
  - If it’s a new or complicated feature, specify what can be delivered in the first iteration, and what can be delivered in future iterations.
- Outline an implementation plan
  - If the issue requires both frontend and backend work, define the request/response structure of API endpoints to ensure there is minimal computation in the Vue components.
  - Use agents to explore the code and draft the implementation plan.
  - If further research is needed to figure out the implementation plan, a spike issue can be created. We can circle back to the issue once we have the findings from the spike.
- Assign a weight using [t-shirt sizing approach](/handbook/enterprise-data/how-we-work/planning/#t-shirt-sizing-approach), set the label `~workflow::scheduling` and tag `@jpr0c` and `@NellyVahab`. If the issue has been broken down into tasks, weights can be assigned to each of the tasks.
- Once the next steps are clear, update the description of the issue(s) and unassign yourself.

## Links and resources {#links}

- Our Slack channels
  - SSCS:Authorization [#g_sscs_authorization](https://gitlab.slack.com/archives/C0610LVCSAY)

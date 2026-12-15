---
title: Operating Model for Growth Stage
description: "The operating rhythm for the Growth team: one team, one roadmap, and a weekly reporting cadence."
---

## Operating Rhythm

Growth is one team with one roadmap, focused on Self-Serve (Web Direct) First Orders across GitLab.com and self-managed. The roadmap ranks customer problems by how directly each one drives a first order. Instead of maintaining traditional group boundaries, Product Management, UX, and Engineering resources are flexibly assigned to the highest-ranked work using an agile kanban approach. Each initiative still has named Product, UX, and Engineering [counterparts](initiative_refinement_estimation.md#initiative-counterparts) from Problem Validation until it ships.

## Weekly Cadence

**Wednesday 06:00 UTC**

The triage bot automatically creates status update threads in issues marked with `~"workflow::in dev"`, `~"workflow::in review"`, and `~"workflow::verification"`.

Assignees are expected to provide updates using the bot's comment template and  include demo links if available. All demos should be recorded and uploaded to the [Growth weekly demo playlist](https://www.youtube.com/playlist?list=PL05JrBw4t0KrwPNlpnpqeXIlIjOy_ifFl) as unlisted videos for team reference with a prefix of `[Date]: Theme/title`

**Thursday 20:00 UTC (EOD)**

DRI: Product Manager (gathers input), Engineering Manager, UX, and Engineering DRIs (contribute updates and demos)

1. Post in `#s_growth` with key wins for the week, demos and successive priorities
2. The status of the Growth 12-month roadmap is updated in the designated internal doc.

**Friday 20:00 UTC (EOD)**

EMs publish the Growth Weekly Report with key themes and priorities, including team-level throughput (MR rate), MR cycle time, reverts and incidents. We read these as team signals alongside quality, not as individual targets.

**Friday 18:00 UTC (CXO Meeting)**

1. Executive summary is prepared with Web Direct first-order pacing, PLG metrics, and operational priorities
2. Once the CXO meeting is concluded, CXO feedback and action items are posted in `#s_growth`

**Every other Wednesday (Growth Team Sync)**

Counterparts take a few minutes to share initiatives in Problem Validation and In-Design, including rough ideas and open questions, so the whole team sees what's coming before it's ready to build. Between syncs, the [Growth Epic board](https://gitlab.com/groups/gitlab-org/-/epic_boards/2079888) shows the same work. Follow up on the epic.

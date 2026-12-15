---
title: On-Call Processes and Policies - Tier 1
---

Tier 1 Rotations refer to on-call rotations that respond to pages from automated systems.

Under GitLab's Act 2 R&D principles, feature teams own their services from first commit through healthy production, including on-call. The default is that the team that owns a service is on a Tier 1 rotation for that service's alerts, as a [Service Team Engineer On Call (STEOC)](#tier-1-for-service-teams-steoc). Site Reliability Engineering (SRE) focuses on infrastructure, automation, reliability engineering, and the practices that help product teams become effective service owners: the SRE EOC is the first responder for shared infrastructure and platform services, the fallback for missed pages and gaps in coverage, and an escalation point for service teams.

Teams move to Tier 1 service by service through the [Tier 2 path to Tier 1](./tier-2-path-to-tier-1.md). Until a team has taken over the pager for a service, the SRE EOC remains the first responder for that service's alerts.

## Active Tier 1 Rotations

### SRE EOC GitLab.com

- Rotation Leader: Sarah Walker
- Coverage: 24x7
- Schedule: [schedule](https://app.incident.io/gitlab/on-call/schedules/01K5YWAGZ7YCQGAG7ATQ9XQWHW)
- Slack: [#eoc-general](https://gitlab.enterprise.slack.com/archives/C07G9CP5XRR)

#### Responsibilities

The SRE EOC is paged for alerts on shared infrastructure and platform services, for services whose owning team is not yet on a Tier 1 rotation, and as the fallback when a service team misses a page or has a gap in coverage.

In addition to incident management responsibilities, the EOC also is responsible for time sensitive interrupt work required to support the production environment that is not owned by another team. This includes:

1. Reviewing and handling certain change requests (CRs). This includes:
    1. Reviewing CRs to ensure they do not conflict with any ongoing incidents or investigations
    1. Executing the CR directly if the author does not have the required permissions to make the change themselves (such as admin-level changes)
    1. Support during C1 CRs, such as database upgrades, that may occur on weekends
1. Handling incident related teleport access requests
1. Approving an exception for running ChatOps commands when they fail their safety checks
1. Investigating and fixing buggy/flapping alerts
1. Removing alerts that are no longer relevant
1. Collecting production information when requested
1. Responding to `@sre-oncall` Slack mentions
1. Assisting Release Managers with deployment problems

### GitLab Dedicated Platform

- Rotation Leader: Florbela Viegas
- Coverage: 24x7
- Schedule: [schedule](https://gitlab.pagerduty.com/schedules#PE57MNA)

### GitLab Dedicated PubSec

- Rotation Leader: Florbela Viegas
- Coverage: 24x7
- Schedule: [schedule](https://gitlab.pagerduty.com/schedules#PRP4EC1)

### Incident Managers (aka IMOC)

- Rotation Leader: Devin Sylva
- Coverage: 24x7
- Schedule: [schedule](https://app.incident.io/gitlab/on-call/schedules/01K77XZFD7X7E3W8T6GDVMKAFF)

## Tier-1 for Service teams (STEOC)

Service teams are paged for alerts for their owned service reducing MTTR and ensuring code ownership. This is the default on-call model for feature teams: every team that owns a service is expected to be the first responder for it, or to be on a path to becoming the first responder. Teams with a [Tier 2](./tier-2.md) rotation move to Tier 1 through the [Tier 2 path to Tier 1](./tier-2-path-to-tier-1.md) and are added to the list below once they have taken over the pager.

The teams are paged for alerts explicitly configured to page and carry the `Service` label that the team owns. EOC is part of the escalation chain as the first fallback for missed pages.
 
### Responsibilities 

Service teams on Tier-1 rotations are responsible for:

1. Responding to pages for alerts configured to page their owned service
2. Investigating and resolving incidents related to their owned services
3. Escalating to EOC or other Tier 2 and Tier 1 teams when the issue is outside the scope of their service or requires additional support
4. Updating alert configurations to reduce noise and improve signal quality
5. Documenting findings and resolutions in the post incident review
6. Participating in [post-incident reviews](/handbook/engineering/infrastructure-platforms/incident-review/) & creating corrective actions to improve processes and prevent recurrence

Service teams on an active Tier-1 rotation: 

#### Runners Platform

- Rotation Leader: Kam Kyrala
- Coverage: 24x5
- Schedule: [Runners Platform on-call schedule](https://app.incident.io/gitlab/on-call/schedules/01K7HNBCW9EN2MMS4SHAJ5B2WF)

#### Further details

- Incident manager rotation is staffed by certain [team members in the Engineering Group](/handbook/engineering/infrastructure-platforms/incident-management/incident-manager-onboarding/).
- More information regarding the Incident Manager role, including shift schedules, responsibilities can be found in the [Incident Manager on-boarding page](/handbook/engineering/infrastructure-platforms/incident-management/incident-manager-onboarding/).

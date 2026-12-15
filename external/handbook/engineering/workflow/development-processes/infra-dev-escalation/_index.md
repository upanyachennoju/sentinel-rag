---
title: General Information of Development Escalation Process (Retired)
description: "Background on the retired Development Escalation process and the feature-team on-call ownership that replaced it"
---

{{% alert title="Process retired" color="warning" %}}
The Development Escalation process described on this page has been discontinued. Feature teams now own on-call for their own services. See [What replaces it](#what-replaces-it).
{{% /alert %}}

## About This Page

This page records why the Development Escalation process existed and what has replaced it. It is kept so that links to the old process continue to resolve. The step-by-step process is documented as [discontinued](/handbook/engineering/workflow/development-processes/infra-dev-escalation/process/).

## Background

The Development Escalation process was introduced in 2020, when GitLab.com was growing quickly and incidents showed that deeper product knowledge was needed to find root causes and develop sound fixes. Development engineers joined a single on-call rotation that the Infrastructure team could escalate to. In that model, the Infrastructure team remained the first line of defense, and the development rotation was consulted only when Infrastructure decided that an escalation was needed.

The process was discontinued because the application had become too broad for a single on-call engineer to have expertise in every area that might need attention. A rotation that only shadows Infrastructure also separates the people who build a service from the responsibility for running it.

## What replaces it

Teams own building, deploying, and operating reliable services. Under GitLab's Act 2 R&D principles, feature teams own their services from first commit through healthy production, including on-call. Staffing and ownership give teams the context, capacity, and authority to restore service when something breaks, and Site Reliability Engineering (SRE) focuses on infrastructure, automation, reliability engineering, and the practices that help product teams become effective service owners.

In practice:

1. **Tier 1 service ownership is the default.** The team that owns a service is paged first for that service's alerts. See [Tier 1 for service teams](/handbook/engineering/infrastructure-platforms/incident-management/on-call/tier-1/#tier-1-for-service-teams-steoc).
1. **Tier 2 is the step towards it.** Teams that are not yet paged directly provide subject matter experts through the [Tier 2 On-Call Program](/handbook/engineering/infrastructure-platforms/incident-management/on-call/tier-2/), and move to Tier 1 through the [Tier 2 path to Tier 1](/handbook/engineering/infrastructure-platforms/incident-management/on-call/tier-2-path-to-tier-1/).
1. **SRE is the fallback and escalation point.** The SRE Engineer On Call covers shared infrastructure, missed pages, and gaps in coverage, and supports service teams when they need help.

For how rotations are set up, including coverage, expectations, and time off after on-call, see [On-Call Processes and Policies](/handbook/engineering/infrastructure-platforms/incident-management/on-call/). For how incidents are run, see [Incident Management](/handbook/engineering/infrastructure-platforms/incident-management/).

## Non-urgent issues

For GitLab.com issues that do not need an immediate response, use the options listed under [What to Use Instead](/handbook/engineering/workflow/development-processes/infra-dev-escalation/process/#what-to-use-instead) on the process page.

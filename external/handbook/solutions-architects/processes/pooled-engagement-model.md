---
title: Pooled SA Engagement Model and SA Request Process
description: "How pooled Solutions Architect coverage works: requesting an SA from Salesforce, how SAs triage and close requests, and the settings specific to SMB, New Business, EMEA and AMER Mid-Market"
---

## Overview

In the pooled engagement model, a team of Solutions Architects (SAs) covers a group of Account Executives (AEs) together instead of each SA being permanently aligned to specific AEs. An AE who needs SA help opens an **SA Request** on the opportunity in Salesforce. The request lands in the team's Slack channel, and an SA from the pool picks it up.

This page describes the model and the request process, which are the same for every pooled team. The settings that differ by team, such as the Slack channel, the response target and the default assignment, are listed in [Team-specific settings](#team-specific-settings).

The pooled model fits teams where the number of AEs is large compared with the number of SAs, where deals are short, or where specific skills such as a spoken language need to be matched to a request. It gives SAs shared visibility of all demand, lets the team assign work by workload, availability and skills, and makes volume and response time measurable. Teams where SAs are aligned directly to AEs do not use it.

An SA Request is a request for support on the opportunity, not only for a single customer meeting. SAs can join customer calls, help think through the account approach, and provide asynchronous help. AEs are encouraged to ask early, and not only when a call is already booked.

## Before you request an SA

The opportunity must meet the [Rules of Engagement](/handbook/solutions-architects/rules-of-engagement/), including a qualified opportunity with MEDDPPICC. SAs engage on opportunities with an active Command Plan, specifically with Why Now and Identify Pain written in full sentences. If the situation does not fit the Rules of Engagement, the AE can ask the SA Manager for an exception before engaging.

## Who can request an SA

AEs and Renewal Managers can request an SA with the **Request Support** button on the Opportunity record. A request can be created when both of the following are true:

- The Stamped Opportunity Owner User Geo is EMEA, AMER, SMB or FO.
- No Primary Solutions Architect is already assigned to the opportunity.

All segments are eligible (SMB, Mid-Market and Enterprise), so a team can choose to apply pooled coverage to Enterprise opportunities as well.

## Requesting an SA

On the opportunity, the requester clicks **Request Support**, selects **SA Request** from the dropdown list and clicks Next. The form is pre-filled with Customer, Opportunity, LAM Dev Count, Region, Area, Segment and Role Type. The requester completes:

- **Why Now**, **Identify Pain** and **Help Needed**. These are written back to the Command Plan, so the SA starts with the same context the AE has. Starting Help Needed with "Need by: [date]" lets SAs prioritize.
- **Perceived Net ARR**, which defaults to the opportunity Net ARR and is a first estimate to be validated in discovery.
- **Preferred Spoken Language**, so the request can be matched to an SA who speaks it.

On submission, a Case with the record type SA Request is created in the SA Request Queue with the status New. The request is posted to the team's Slack channel right away, and the channel also receives a daily digest of requests that are still open.

## Triage

Triage is a pull model and a shared responsibility of the team. There is no single person who owns the queue. Any SA in the pool can pick up a request.

1. An SA reviews the request in the team's Slack channel or on the Case in Salesforce, including the linked opportunity and the Command Plan.
2. The SA checks whether the request can move forward. The [four triage questions](/handbook/solutions-architects/processes/commercial/#the-4-questions) are a useful guide: is the Command Plan complete, does the SA understand the stack, competitors, attendees and use cases, is there enough lead time, and does the SA have relevant experience. Missing information is a reason to ask the requester, not to reject the request.
3. The SA, or the team in the channel, decides who takes it. Typical factors are workload, availability, skills, preferred language, seniority needed and existing knowledge of the account. Where possible, a second SA reviews the Command Plan after assignment, without delaying it.
4. The assigned SA sets themselves as Case Owner and closes the Case with the status that matches the engagement (see [Closing a request](#closing-a-request)).
5. The SA contacts the AE to confirm the details, the timeline and the next step, then logs the engagement according to [SA Activity Capture](/handbook/solutions-architects/processes/activity-capture/).

Use the emoji reactions or thread replies in the channel to show that a request is being looked at, or that you cannot pick it up, so the rest of the team can see it.

Each team defines its own response target. See the [team table](#team-specific-settings). Triage guidelines such as ["triage within one business day"](/handbook/solutions-architects/processes/commercial/#1-triage-within-one-business-day) apply as a default where a team has not set a different target.

## Closing a request

The closing status controls which Salesforce fields are updated.

| Status | Opportunity Primary SA | Account SA | Use it when |
| --- | --- | --- | --- |
| Closed | Updated | Updated | The SA becomes the ongoing contact for the account |
| Closed: Only Opportunity | Updated | Unchanged | The SA engages on this opportunity only |
| Rejected | Unchanged | Unchanged | The request is a duplicate, a test, or was created in error |

Do not use Rejected for a valid request that is hard to staff. Raise it in the team channel or with the SA Manager so that the AE is not left without an answer.

### Account or opportunity assignment

When closing, the SA chooses whether to be assigned to the opportunity only, or to the account and the opportunity. The default depends on the team. Teams that support growth and expansion default to account and opportunity, so the SA becomes the ongoing account contact, and the SA can switch to opportunity only when the engagement is specific to one deal. First Order teams default to opportunity only, because First Order SAs do not stay with the account after the initial deal.

## Quick questions

A request is not needed for a quick question. AEs can post an asynchronous question in the team's Slack channel with a link to the opportunity, and an SA answers when available. If the question needs technical discovery or solutioning, open an SA Request instead. Teams that keep a separate support channel for this are listed in the [team table](#team-specific-settings).

## Monitoring

Every request creates data that managers can use. The daily Slack digest shows each open request with the case number, requester, opportunity, preferred language, perceived Net ARR, date opened and region. Salesforce reports show volume, time from creation to assignment and the open backlog per team. Each team's managers decide how they follow up, for example with a weekly review of open requests and response times.

## Known limitations

- **An existing Primary SA blocks a new request**, even if that SA is on leave or no longer supports the account. The SA or the SA Manager clears the Primary Solutions Architect field before the AE can request again.
- **The eligibility check uses the opportunity owner's geo, not the account's**, so a request can be created for an opportunity outside the intended scope, for example APJ or Channel. Flag these to the SA Manager.
- **Cases closed directly in Salesforce without an SA** are not assigned work. Use Rejected, or set the Case Owner to the SA taking the work.
- **Notifications depend on the alerting tool** that posts to Slack. If that tool changes, the channels and the triage steps stay the same, only the button used to triage may change.

## Team-specific settings

The process above is the same for all pooled teams. These are the settings that differ.

| Team | Triage channel | Quick questions | Response target | Default assignment |
| --- | --- | --- | --- | --- |
| SMB | `#smb-sa-support` | Same channel | 24 hours | Account and opportunity |
| New Business (First Order) | `#first-order-sa-triage` | `#first-order-sa-support` | 24 hours | Opportunity only |
| EMEA CEUR | `#ceur-sa-pool-coverage` | Same channel | TBD | Account and opportunity |
| EMEA SEMA | `#sema-sa-pool-coverage` | Same channel | TBD | Account and opportunity |
| AMER Mid-Market | `#sa-comm-amer-requests` | `#cs-commercial-amer-support` | 24 hours | Account and opportunity |

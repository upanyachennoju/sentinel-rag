---
title: Traction Lead Complete
description: Traction Lead Complete Overview
twitter_image: /images/tweets/handbook-marketing.png
twitter_site: '@gitlab'
twitter_creator: '@gitlab'
---

- Overview
- Lead Routing Workflow
- Partner lead management
- Contact routing workflow
- Account routing workflow
- Lead routing request or question?
- How to Reassign a lead
- Traction Lead Flow update process

## Overview

Traction Lead Complete is an application within Salesforce to process and assign lead records, L2A matching and contact routing.

Traction assigns each MQL (Marketing Qualified Lead) to the member of the Sales Development organization who is responsible for engagement and qualification of that individual dependant on the workflow.

## Lead Routing Workflow

To read in more detail how our lead routing logic is set up, please visit the internal handbook page on [Traction](https://internal.gitlab.com/handbook/marketing/marketing-ops-and-analytics/marketing-operations/traction/).

## Partner Lead Assignment

In the first stage of the main lead assignment flow, Traction runs through its assignment rules to filter for Channel Partner and Distributor leads. They are assigned using campaign member based routing and primarily fields on the campaign member object. Most Channel related records are assigned to `Partner Queue` and passed to Channel Partners via [Impartner](/handbook/marketing/marketing-operations/impartner/), where they can accept, assign and qualify the leads.

Note: Alliance partner leads will be assigned to members of the Sales Development team for qualification.

GitLab collaborates with Channel Partners to develop co-marketing campaigns including Partner sponsored, MDF funded, free trial and joint partner campaigns.

### Partner Sponsored Event

GitLab allows Channel Partners to sponsor our owned events. Traction completes the following steps when it recognizes a new campaign member is associated with a [partner sponsored event](/handbook/marketing/growth-marketing/partner-and-industry-marketing/#partner-sponsored-events):

1. Reviews the lead fields for  `Lead Acquisition Source` = `Partner Sponsored Event` and `Impartner Partner Account` is not empty
1. Checks the lead fields for  `Partner Recalled Date` is empty and `Partner Recalled` equals `False`
1. Updates `Partner Share Status` = `Pending` and `Partner Lead Status` = `Qualifying` which enables the lead to be synced into the Impartner Prospects (Lead Sharing).
1. Assigns the lead to `Partner Queue`.

### MDF and Free Trial Campaign

Traction completes the following steps when it recognizes a new campaign member is associated with a [MDF campaign](/handbook/marketing/growth-marketing/partner-and-industry-marketing/#mdf-campaigns) and trial campaign:

1. Reviews the campaign field for `Will there be MDF funding` = `Yes`, campaign name if it starts with  `Partner - Trial`and lead field for `Impartner Partner Account` is not empty.
1. Checks the lead fields for  `Partner Recalled Date` is empty and `Partner Recalled` equals `False`
1. Updates `Prospect Share Status` = `Sending to Partner` and `Partner Prospect Status` = `Qualifying` which enables the lead to be synced into Impartner.
1. Assigns the lead to `Partner Queue`.

### Joint Partner Campaign

Traction completes the following steps when it recognizes a new campaign member is associated with a [joint partner campaign](/handbook/marketing/growth-marketing/partner-and-industry-marketing/#joint-gitlab-and-partner-campaigns):

1. Reviews the campaign fields for `Is a Channel Partner Involved?` = `Yes` and  `Campaign Member Status` with regards to partner engagement, and the lead field for `Impartner Partner Account` is not empty.
1. Verifies the campaign member is not actively worked by GitLab, thus `Person Status` is not `Accepted`, `Qualifying` nor `Qualified`, or `Actively Being Sequenced` = `False`. <br>
If all above is
   1. True, then Traction updates the `Partner Prospect Status` to `Qualifying`, `Prospect Share Status` = `Sending to Partner`, then assigns the lead to `Partner Queue`
   1. False, then Traction assigns to appropriate SDR.

### Exceptions to This Rule

When a lead/contact engages with GitLab in any shape or form, for example, via an inbound marketing request, the lead/contact owner is responsible for following up with the partner lead, regardless of their stage within the partner lead lifecycle.

## Contact Routing

To read in more detail how our contact routing logic is set up, please visit the internal handbook page on [Traction](https://internal.gitlab.com/handbook/marketing/marketing-ops-and-analytics/marketing-operations/traction/)

Traction works to ensure all regional SMB Sales owned accounts and their associated contacts are owned by AMER/EMEA/APJ SMB Sales. When leads are converted, contact ownership consistently update to the appropriate regional SMB Sales owner. We implemented a change in October of 2025 to fix contact ownership reassignment; If there's an open opportunity, Traction will now update all contacts associated to the Account (not just Primary Owner) to the SMB account owner (rather than the opportunity owner).

All other [SFDC contact ownership rules](/handbook/sales/field-operations/gtm-resources/#changing-contact-ownership-in-salesforce) are maintained through [Traction](/handbook/marketing/marketing-operations/traction-lead-complete/#contact-routing). If you have questions or concerns about contact routing outside of partner record management processes, please reach out to [Sales Systems](/handbook/sales/field-operations/sales-systems/).

## Account Routing

All account routing is handled by Enterprise Territory Management (ETM). If you wish to learn more about this, please visit the sales operation handbook.

## Traction Complete view on the account object

We have custoized the lead section of the Traction Complete view on the account object. To navigate to this section in Salesforce Lightning, click `Traction Complete` on the top of the account page (same row you find `Details`). This will open the view where you can see all leads matched to the account with useful information like Full Name, Title, Email, Last Activity, Last Flow Name, and Active Flows Count. This information can be valuable to Sales Development and Sales to collaborate on reaching out to high value leads associated with their accounts.

### How to reassign a lead step by step

1. Update `[Admin] Company Address Country`. You will need to update the `[Admin] Company Address Source` field before the country field will save.
2. Check the box for Re-run Traction Complete. Save the lead.
3. Refresh - the lead should now be reassigned.

Notes:

- The lead will be assigned based on round robins for that region.
- This will only work for MQL reassignment- it will not work for HP leads.
- This will not work if the lead is matched to an account where there is a BDR assigned (in APJ) and marked as Actively Working (EMEA & AMER).
- Remember that the `[Admin] Company Address Country` also affects account and opportunity routing so don't update the country unless you are sure of where it is.

## Schedule Routing Jobs

Traction Complete runs a set of scheduled jobs on Lead and Contact records. They keep records with the right owner, keep account matching up to date, and move leads nobody is working into the right queue.

### How these jobs work

- **BDRs keep leads they're working.** A lead owned by a BDR/SDR is never moved to a queue unless the BDR sets it to **Recycle**. Leads in **Accepted, Qualifying or Qualified** status, leads in an active sequence, and High Priority leads are never taken by a clean-up job.
- **Each lead is processed once.** A job's criteria exclude any lead it has already handled, such as leads already in the target queue or already with the right owner, so the same lead isn't picked up every night.
- **One job for every region.** There are no separate APJ and non-APJ versions. Region-specific routing is handled inside the flow.
- **Jobs use the Lean Data Matched Account.** That's the account our L2A matching flow chose for the lead, and it's the account each job uses for its decisions.
- **Jobs run in order.** Data refresh runs overnight, queue clean-up early in the morning, and MQL retry routing in the evening, so each job works from current data.

### Schedule at a glance

| Time | Job | Frequency |
|---|---|---|
| 12:00 AM | GEO/Sales Segment Tagging | Daily |
| 1:15 AM | Recycle – No Action | Daily |
| 1:30 AM | BDR Status Change Reassignment | Daily |
| 2:00 AM | Continuous Matching – Rematch (Lead changes) | Daily |
| 2:30 AM | Continuous Matching – Rematch (Account changes) | Daily |
| ~3:00 AM Sat | Inactive User Lead Reassignment | Weekly |
| 6:00 AM | Global Queue Clean Up | Daily |
| 6:15 AM | Global Queue Clean Up – 6sense RAW to BDR | Daily |
| 4:15 PM | Rejected Startup Program Leads | Daily |
| 7:00 PM | L2A Matching – MQL Retry | Daily |
| — | Account Owner/BDR Assigned Change Contacts Assignment | When the account changes |

---

### 1. GEO/Sales Segment Tagging

- **When:** daily, 12:00 AM
- **What it does:** tags every lead created the previous day with **Geo, Region, Area and Sales Segment**, based on its company and person address.
- **Why we have it:** later routing and clean-up jobs use these values to decide where a lead goes.

### 2. Recycle – No Action

- **When:** daily, 1:15 AM
- **What it does:** moves leads that have been in **MQL** status for more than **30 days**, and aren't in an active sequence, to **Recycle** with the reason **No Action**.
- **Why we have it:** MQLs nobody follows up on are moved back to nurture.

### 3. BDR Status Change Reassignment

*(formerly "BDR Actively Working Reassignment")*

- **When:** daily, 1:30 AM
- **Leads it picks up:** leads on accounts whose **BDR Prospecting Status changed the previous day**. Only **Raw, Inquiry and Recycle** leads that aren't converted and aren't in an active sequence.
- **What it does:**

  | Account status changes to | What happens to the lead |
  |---|---|
  | Actively Working | Assigned to the account's BDR (if a BDR is assigned) |
  | Actively Working – ABM | Assigned to the account's BDR (if a BDR is assigned) |
  | Worked in FY / Restricted | Follows the Global Queue Clean Up rules. BDR-owned leads stay with the BDR unless recycled. |
  | Any other value | No change |

- **Why we have it:** when a BDR starts working an account, that account's leads are moved to them.
- **What it resolves:**
  - **It wasn't running at all.** A broken criteria line made the job invalid.
  - **ABM accounts never routed.** The ABM case was looking for the wrong status.
  - **It could check the wrong account.** It now uses the Lean Data Matched Account.
  - **Leads were sent to accounts with no BDR.** It now only assigns when the account has a BDR.
- **Reporting:** leads it moves get Assignment Type **"BDR Status Change"**.

### 4. Continuous Matching – Rematch

- **When:** two runs each day.
  - **2:00 AM:** leads whose **own** Company, Domain, Country or State changed the previous day.
  - **2:30 AM:** leads whose **account's** Name, Domain or Billing Address changed the previous day.
- **What it does:** runs the leads through our current L2A matching logic again, so each lead is matched to the best account in its family. That includes country-specific accounts in APJ and India. It then refreshes the lead's account fields (Geo, Region, Territory, UPA address, Segment).
- **What it doesn't do:** it **never changes the lead owner**. It only updates matching and account data.
- **Why we have it:** a lead's real-time match can go out of date when the lead or its account changes later.
- **What it resolves:**
  - **The nightly runs used an older copy of the matching logic** and could overwrite correct matches overnight.
  - **Most of each day's changes were missed.** The runs started just after midnight and only looked at "today". They now look at the whole previous day.
  - **Non-India leads could be left on India accounts.** The flow now looks for an account in the lead's own country first.
- **Replaces:** the two "FY27 Continuous Matching: Supplemental L2A Matching" runs.

### 5. Inactive User Lead Reassignment

- **When:** weekly, Saturday ~3:00 AM
- **Leads it picks up:** leads owned by a **deactivated user** that aren't converted.
- **What it does:**
  - **Partner leads** go to the Partner Queue.
  - **Actively Working accounts with a valid, active BDR:** the lead goes to the account's BDR.
  - **Other leads** go to their status queue. Qualifying or Qualified leads go to the Inactive User Queue.
  - **MQLs** go to the account's BDR when the account is actively worked, or otherwise to a regional round robin (AMER US & CAN, LATAM, APAC, EMEA).
  - **Anything left over** goes to the Inactive User Queue, so no lead stays with an inactive owner.
- **Why we have it:** a lead shouldn't stay with someone who's left or changed roles.
- **What it resolves:**
  - **The job failed with a validation error** when it tried to assign leads to an account's listed BDR who had moved into a role that can't own leads. It now checks that the BDR is active and has the right profile before assigning.
  - **Leads stayed with inactive owners and came back every week** when they didn't match any branch. Those now go to the Inactive User Queue.

### 6. Global Queue Clean Up

- **When:** daily, 6:00 AM
- **What it does:**

  | Lead | What happens |
  |---|---|
  | **Inquiry, Ineligible or Disqualified**, still owned by the Marketo integration, with activity (Last Interesting Moment) since Jan 1, 2026, on an account that isn't Actively Working | Moved to the matching status queue |
  | **Raw**, still owned by the Marketo integration, created 7–90 days ago, on an account that isn't Actively Working | Moved to the Raw Queue |
  | **Recycle**, owned by a BDR, no activity for 30+ days, on an account that isn't Actively Working | Moved to the Recycle Queue |
  | **Recycle**, on an **Actively Working** account that has a BDR, not owned by that BDR | Assigned to the account's BDR |

  All of these leads must also be **not converted**, **not High Priority**, **not in an active sequence** and **not mid-AI-email**.

- **Why we have it:** leads nobody is working end up in the right queue, and recycled leads go back to a BDR when someone is actively working their account.
- **What it resolves:**
  - **BDRs lost leads they had just taken.** Leads were moved back to the queue before the Outreach sequence had synced. This happened most often in APJ, where the job ran during their workday.
  - **The same leads were processed hundreds of times.** Leads already in a queue qualified again on every run.
  - **There were five overlapping jobs:** APJ and non-APJ daily and weekly clean-ups, plus a weekly Recycle clean-up. They're now one job.
  - **The old Recycle clean-up missed most BDRs.** It looked for "SDR" in the owner's role. It now uses the Sales Development Rep profile.
- **Reporting:** leads it moves get Assignment Type **"Queue Cleanup – Daily"**.
- **Replaces:** Scheduled Queue Clean Up (Non-APJ) daily and weekly, Scheduled Queue Clean Up APJ daily and weekly, and Recycle Lead Queue Cleanup.

### 7. Global Queue Clean Up – 6sense RAW to BDR

- **When:** daily, 6:15 AM
- **Leads it picks up:** **6sense-created** leads sitting in the **RAW queue** in the last 30 days, on an account that's **Actively Working** and has a BDR.
- **What it does:** assigns the lead to the account's BDR.
- **Why we have it:** 6sense leads on accounts a BDR is actively working should go to that BDR, not wait in the RAW queue.
- **What it resolves:** the previous job, "6QA Scheduled Queue Cleanup", had a setup error and **never matched any leads**, so these leads stayed in the RAW queue unworked.
- **Volume:** about 20 leads a month.

### 8. Rejected Startup Program Leads

- **When:** daily, 4:15 PM
- **Leads it picks up:** leads with Startups Program Status **"Rejected Startup Lead Re-engage"** that aren't converted and aren't already owned by the designated Startups reps.
- **What it does:** assigns **SMB** leads by region (AMER/EMEA or APJ) to the designated Startups rep and emails them **once**.
- **What it resolves:**
  - **The same leads were reassigned and re-emailed every night.**
  - **Non-SMB leads emailed their current owner without being assigned.** Non-SMB leads now end without an email until a routing rule is agreed.

### 9. L2A Matching – MQL Retry

- **When:** daily, 7:00 PM
- **Leads it picks up:** **MQLs from the last 30 days** still unassigned, in a holding queue or with the Marketo integration.
- **What it does:** runs the leads through the full L2A matching and routing flow again.
- **Why we have it:** some MQLs can't be routed straight away, for example when there's no account match yet or the account has no BDR. This gives them another attempt each night.
- **What it resolves:**
  - **Two matching jobs were running on the same leads**, and the older one decided ownership before the current logic ran. There is now one job.
  - **The leads it re-checked kept growing,** because it used a fixed start date and leads that could never be routed were picked up again for months. A rolling 30-day window means each MQL gets a limited number of retries.
- **Replaces:** "FY27 L2A Matching – MFM Removal / Lookup Fields Change – LIVE".

### 10. Account Owner/BDR Assigned Change Contacts Assignment

- **When:** whenever the Owner or BDR Assigned changes on an account.
- **What it does:** contacts on that account are reassigned using our contact assignment rules.

---

### Retired jobs

| Retired job | Replaced by |
|---|---|
| Scheduled Queue Clean Up (Non-APJ) – Daily and Weekly | Global Queue Clean Up |
| Scheduled Queue Clean Up APJ – Daily and Weekly | Global Queue Clean Up |
| Recycle Lead Queue Cleanup | Global Queue Clean Up |
| 6QA Scheduled Queue Cleanup | Global Queue Clean Up – 6sense RAW to BDR |
| FY27 Continuous Matching: Supplemental L2A Matching (two runs) | Continuous Matching – Rematch |
| FY27 Supplemental L2A Matching 2.0 – Previous | Not needed: 6sense leads are routed in real time |
| FY27 L2A Matching – MFM Removal / Lookup Fields Change – LIVE | L2A Matching – MQL Retry |

### Before running a bulk update

Owner and status changes on leads sync to Marketo and can set off triggered campaigns. Before a bulk data load, or the first run of a new or changed job, coordinate with Marketing Operations so owner-change campaigns can be paused or filtered, and run very large updates in smaller chunks.

## Lead routing request or question?

### Request an update to Routing

 If requesting a proactive update to the lead routing workflow, open an issue using the [Routing change request issue template](https://gitlab.com/gitlab-com/marketing/marketing-operations/-/blob/mktgops-template-updates-nov2025/.gitlab/issue_templates/Routing_Change_Request.md).

### Experiencing a lead routing problem?

Lead volume low? Receiving leads from an account or territory you're not assigned to? If you think you've found a bug :bug: in existing lead routing logic, open an issue using the [bug request issue template](https://gitlab.com/gitlab-com/marketing/marketing-operations/-/issues/new?issuable_template=bug_request).

### General questions

Open a [Marketing Operations issue](https://gitlab.com/gitlab-com/marketing/marketing-operations/-/issues/new) following the format in the issue template.

## Traction Update Governance Process

### Process Workflow

#### 1. Request Submission

Who: Any stakeholder requesting a change

- [Action: Open a GitLab issue with the following template](https://gitlab.com/gitlab-com/marketing/marketing-operations/-/blob/master/.gitlab/issue_templates/lead_routing_approvals.md)

Required Issue Template Fields:

- Change Title: Brief, descriptive title
- Requester: Name and team
- Change Type:
  - Permanent routing change
  - One-off campaign routing
- Business Justification: Why is this change needed?
- Detailed Description: What specifically needs to change?
- Campaign Duration (if one-off): Start and end dates for temporary routing
- Affected Teams/Users: Who will be impacted by this change?
- Priority Level: Critical / High / Medium / Low
- Target Timeline: When is this needed by?
- Success Criteria: How will we know this change is successful?
- Issue Labels: Traction, MktgOps::00: Triage, and appropriate priority label

#### 2. Team Notification

Who: Issue creator

- Action: Tag all related teams in the GitLab issue comments with the following details
  - Provide a brief summary of the change and why they're being notified
  - Request feedback or concerns by a specific date (suggest 3-5 business days)
  - Issue Labels: Add Traction::Stakeholder-Review

#### 3. Development & Testing

Who: Bryce Weatherford & Gill Murphy

Development Phase:

- MKTGOPs will assign the issue to a team member
- Develop the change in the Traction Sandbox Environment
- Document the technical changes made
- Add implementation notes to the GitLab issue

Testing Phase:

- Conduct thorough testing in sandbox:
- Functional testing
- Integration testing with dependent systems
- User acceptance testing (if applicable)
- Document test results in the issue
  - Capture screenshots/videos of the change if helpful
- Confirm all success criteria are met

Issue Labels: Update to MktgOps::04: In Progress then Traction::Testing

#### 4. Approval Process

Who: Gill Murphy or Amy Waller if Gill on leave

- Action: Review the GitLab issue for approval

Approval Checklist:

- All required fields completed
- Change type clearly identified (permanent vs. one-off)
- For one-off campaigns: Duration and reversion plan documented
- Related teams have been informed
- Development completed in sandbox
- Testing completed with documented results
- No major concerns raised by stakeholders
- Business justification is sound
- Change aligns with Traction roadmap/strategy

How to Approve:

- Comment "Approved"
- Tag the builder to proceed

Issue Labels: Update to MktgOps::05: Business Owner Review

#### 5. Production Implementation

Who: Bryce Weatherford or Gill Murphy

- Actions: Build the requested logic

Pre-Deployment Requirements:

- Deployment Window: Schedule for Early to Mid Week. No Friday Deployments
- Build Monitoring Report: Create a report to track the change impact
- Define key metrics to monitor (e.g., routing accuracy, volume changes, error rates)
- Set up dashboards or queries to track these metrics
- Document baseline metrics before deployment
- Attach report specifications to the GitLab issue

Update Handbook Documentation:

- Document the change in the Traction handbook/documentation
- Include what changed, why it changed, and how it works now
- Update any relevant workflow diagrams or process maps
- Update user guides or training materials if applicable
- Add screenshots or examples if helpful
- Link the handbook update to the GitLab issue

Deployment Process:

1. Download from Sandbox:

   - Export/download the configuration file from the Traction sandbox environment
   - Verify file integrity and completeness
   - Document the file version/timestamp

2. Pre-Deployment Checklist:

   - Deployment scheduled for Tuesday or Wednesday
   - Monitoring report built and tested
   - Configuration file downloaded from sandbox
   - Affected teams notified of deployment time
   - Rollback plan documented
   - Backup of current production configuration taken

3. Upload to Production:

   - Upload the configuration file to Traction production environment
   - Verify successful upload
   - Perform smoke testing (basic functionality check)

4. Post-Deployment Monitoring:

   - Run the monitoring report immediately after deployment
   - Monitor for 24-48 hours using the created report
   - Check for unexpected behaviors or errors
   - Document any issues in the GitLab issue

5. Update GitLab Issue:

   - Timestamp of deployment
   - Initial monitoring report results
   - Link to handbook documentation updates
   - Any immediate observations or concerns

Issue Labels: Update to MktgOps::06: Ready to Deploy then Traction::Monitoring after deployment

#### 6. Closure

Who: Mktgops team

Actions:

1. Review monitoring report results after 24-48 hours
2. Confirm change is working as expected in production
3. Compare post-deployment metrics to baseline
4. Verify handbook documentation is complete and accurate
5. For one-off campaign routing: Schedule and document the reversion plan
6. Gather feedback from affected teams
7. Document lessons learned and any adjustments made
8. Archive the sandbox configuration file and monitoring report
9. Close the GitLab issue with a summary including:
   - Deployment success confirmation
   - Monitoring report summary
   - Handbook documentation confirmation
   - Reversion schedule (if one-off campaign)
   - Any unexpected findings
   - Recommendations for future changes

Issue Labels: Update to MktgOps::08: Completed and close issue.

#### 7. One-Off Campaign Reversion (When Applicable)

Who: Bryce Weatherford or Gill Murphy

When: After the campaign end date specified in the original request

Actions:

1. Schedule Reversion:

   - Set calendar reminder for campaign end date
   - Assign team member to perform reversion
   - Notify affected teams of upcoming reversion

2. Perform Reversion:

   - Download original (pre-campaign) configuration from backup
   - Upload to production mid week only.
   - Follow same deployment process as initial change

3. Verify Reversion:

   - Confirm routing has returned to normal
   - Run monitoring report to ensure expected behavior
   - Update original GitLab issue with reversion details

4. Document:

   - Update handbook if temporary routing had been documented
   - Note reversion completion in GitLab issue
   - Archive campaign routing configuration

Note: One-off campaign routing changes should be clearly marked in the monitoring report and handbook updates as temporary changes with documented end dates.

## Recommended Label Workflow for Traction Changes

| Stage | Labels to Use |
|-------|---------------|
| 1. Request Submitted | Traction + MktgOps::00: Triage + Priority label + Traction::One-Off-Campaign (if applicable) |
| 2. Stakeholder Notification | Traction + Traction::Stakeholder-Review + Priority label + Traction::One-Off-Campaign (if applicable) |
| 3. Development | Traction + MktgOps::04: In Progress + Priority label + Traction::One-Off-Campaign (if applicable) |
| 4. Testing in Sandbox | Traction + Traction::Testing + Priority label + Traction::One-Off-Campaign (if applicable) |
| 5. Business Owner Review | Traction + MktgOps::05: Business Owner Review + Priority label + Traction::One-Off-Campaign (if applicable) |
| 6. Approved, Ready to Deploy | Traction + MktgOps::06: Ready to Deploy + Priority label + Traction::One-Off-Campaign (if applicable) |
| 7. Deployed to Production | Traction + Traction::Monitoring + Priority label + Traction::One-Off-Campaign (if applicable) |
| 8. Complete | Traction + MktgOps::08: Completed + Priority label + Traction::One-Off-Campaign (if applicable) |
| 9. One-Off Reversion Complete | Traction + MktgOps::08: Completed + Priority label + Traction::One-Off-Campaign + Close issue |

**If Blocked at Any Stage:** Add `~MktgOps::07: Blocked`

**If More Info Needed:** Use `~MktgOps::01: Needs More Information`

**Note:** Keep the Traction::One-Off-Campaign label throughout the entire lifecycle if the change is temporary. This makes it easy to filter and track all campaign routing that needs reversion.

## SLA Guidelines

| Stage | Target Timeline |
|-------|-----------------|
| Stakeholder Notification | Within 1 business day of submission |
| Stakeholder Feedback Period | 3-5 business days |
| Development (varies by complexity) | To be estimated per request |
| Testing (varies by complexity) | 2-5 business days |
| Approval Review | 2 business days |
| Monitoring Report Creation | 1-2 business days before deployment |
| Production Deployment | Early or Mid Week - No Friday deployments. |
| Post-Deployment Monitoring | 24-48 hours |

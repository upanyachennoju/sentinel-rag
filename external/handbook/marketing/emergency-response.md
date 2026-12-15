---
title: "Customer or User Communications and Emergency Email Sends"
description: "GitLab's process for customer or user email communications, including emergency email sends"
---

## Customer or user communications and emergency email sends

Use this process for customer or user communications, including breaking changes, incidents, SIRTs, and emergency notices. Note that this page only focuses on the external email communications. Typically these emails are not Marketing driven.

[Security Patch Emails](/handbook/marketing/marketing-operations/email-management/operational-email-sends/#security-patch-emails) and [Subprocessor Updates](/handbook/marketing/marketing-operations/email-management/operational-email-sends/#sub-processor-updates) retain their existing processes and lists; they are not changed by this page.

### Is your request an emergency?

Emergency notification means the email will be sent within the next 48 hours OR will be sent on a weekend and is not pre-planned. All copy, lists, and approvals will be obtained in order for the email to be sent within 48 hours.

**Not an emergency?** Use [the customer update/announcement process](/handbook/marketing/marketing-operations/email-management/operational-email-sends/#customer-or-user-comms-email-including-breaking-changes). For planned sends, allow 5 business days from final assets to send; complexity may require more time.

### Request an email

**As soon as an emergency communication is recognized, the Requesting team MUST:**

1. Create an **[incident communication request](https://gitlab.com/gitlab-com/marketing/marketing-operations/-/issues/new?issuable_template=incident_communications)**
   1. In order to begin scoping the send, we require:
      1. A link to the copy document with proposed email copy (it’s okay if this is not final yet). Use the [email copy document template](https://docs.google.com/document/d/1UjH4JNuSV-W96Ho5U-SDT0duGodS10rPM45hu4Ai3L0/edit?tab=t.0#)
      1. Estimated list size, by user type (free or paid)
      1. Target send date / time
   2. Copy doc must have an approval matrix and requested variable fields
   3. Please take note of the required technical details for the copy.
1. Review the coverage matrix below and assign the issue and tag the coverage owner closest available per their timezone in the `#mktgops` Slack channel.
     1. If there is not a timely response in Slack, please review the coverage owners' Slack profile and send them a quick call or text. If no timely response, tag `@mktg-ops` within the #mktgops Slack channel or use escalation path below.
1. Create a [list request issue](https://gitlab.com/gitlab-data/enterprise-analytics/-/issues/new) for the Enterprise data team. Marketing Ops will only accept lists that have been produced or approved by this team. Link this issue to the email request in step 1.
1. If security (SIRT), make sure to follow [instructions](/handbook/security/security-operations/sirt/security-incident-communication-plan/#purpose).

### Coverage Matrix

Review the coverage owner closest available per their timezone when deciding who to reach out to. Coverage is Monday–Friday. For weekend emergencies, follow the escalation path below.

| MOPs Team Coverage         | PT / ET Time Available                 | Coverage Owner: Monday - Friday | Backup: Monday - Friday | Coverage Owner GEO Time |
|---------------------------------------------|-------------------------------|---------------------------|----------------------|-------------------|
| UTC (EMEA Working)         | 11pm - 3am PT / 2am - 6am ET          | Rob Rosu                        | Gillian Murphy          | 9am - 1pm EET           |
| UTC (EMEA Working)         | 3am - 7am PT / 6am - 10am ET          | Gillian Murphy                  | Rob Rosu                | 11am - 3pm UK           |
| UTC (AMER-Morning)         | 7am - 1pm PT / 10am - 4pm ET         | Esmira Khalilova                | Bryce Weatherford       | 10am - 4pm ET           |
| UTC (AMER-Afternoon)       | 1pm - 4pm PT / 4pm - 7pm ET          | Bryce Weatherford                | Jenny Tiemann           | 2pm - 5pm MT            |
| UTC (AMER-Evening)         | 4pm - 6pm PT / 7pm - 9pm ET           | Jenny Tiemann               | Bryce Weatherford           | 4pm - 6pm PT            |

**Typical Team Timezones:**

* Esmira: EST Eastern Standard Time UTC:-5:00
* Jenny: PST Pacific Standard Time UTC:-8:00
* Bryce: MST Mountain Time UTC:-7:00
* Gillian: GMT Greenwich Mean Time UTC: +1:00
* Rob: EET Eastern European Time UTC: +2:00

[Timezone Converter](https://dateful.com/time-zone-converter)

**Escalation Path:**

Outside of normal working hours, we do not have an "on call" procedure, so please follow this escalation path if you cannot reach anyone in the matrix above.

* Post in `#mktgops` and tag `@mktg-ops`
* Contact the manager, Gillian Murphy. If there is still no response, use text or WhatsApp via the number in her Slack profile.
* If you cannot reach her, try to reach out to a timezone appropriate member in the matrix above.

## Roles and responsibilities

### Requestor responsibilities

* **Alerting email team as soon as possible that there may be a send (even if it does not move forward)**
* Follow all instructions above.
* Identify the communication DRI, usually Product or Security.
* The DRI owns the communications copy and list criteria, including recipients, exclusions, segmentation, and variable field requirements.
* Identify and document the approvers in the copy document’s approval matrix. Marketing Operations and other delivery teams do not determine who approves.
  * See [Approvals](#approvals) for the required approvers.
* Provide final copy, sender/reply-to details, and send date/time. Approve test emails and any related assets. Additional assets may increase scope and delay the send.
  * NOTE: Additional emails will increase scope and potentially delay announcement
  * If replies are going to an unmonitored inbox, does the email say so? Who monitors replies?
* [Notifying affected field teams](/handbook/security/security-operations/sirt/security-incident-communication-plan/#communicating-internally) (Customer Success, CSM, SAE/AE, SA, Professional Services) and alert `#sales` and `#customer-success` before deployment.
* Approving test email
* Providing any edits to the test email
* Providing send time and date
* Approving all other materials and workflows (landing pages, forms, completion actions)
* Give final email deployment go-ahead.
* Monitor the reply-to inbox unless another owner is documented.

### Email team responsibilities

* Provide a timeline and confirm the delivery system or systems based on audience, list size, timing, and complexity. This cannot be provided until all information is available.
* Enterprise Data owns pulling the list using criteria supplied by the DRI.
  * Any revisions to the recipient list need to be completed by the data team. Do not revise the list, this is to avoid sorting errors and transposed data due to custom filters in the spreadsheets. Some examples of errors in the list could include embargoed country emails or GitLab employees.
* Marketing Operations owns building and sending from Marketo.
* Customer Success owns building and/or sending from Gainsight.
* Infrastructure owns sending from Mailgun. Marketing Operations can create the HTML and provide it to Infrastructure.
* Uploading target list
* Sending test emails to requestors to approve
* Make changes to the email
* Verify approvals have been received before deployment
* Deploying emails
* Providing email performance report, email link click reports, and form/landing page reports
* Creating SFDC campaign if needed (if needed, not common)

### Requirements for email copy

* [Copy doc template](https://docs.google.com/document/d/1UjH4JNuSV-W96Ho5U-SDT0duGodS10rPM45hu4Ai3L0/edit?tab=t.0#)
* You cannot request to include [RED data](https://internal.gitlab.com/handbook/security/policies_and_standards/standards/data_classification/) in these emails.
* In an effort to limit risk with mail merge issues, list sorting, or data exposure, it is best to limit variable fields in the emails only to what is absolutely necessary. This means no “Hello {{name}}”, or any additional data that isn’t absolutely required in the communication.
* Every variable field must have a default indicated in the copy doc. The default value will appear if there is no value in the field. This is required in case of a data glitch, or when the field is truly blank. For example {{IDnumber:default=Contact support for more details}}

## Standard process

To begin the process, follow the instructions to request an emergency email. That must be completed before the following steps can proceed.

### Email platform to use

Once enough email details are gathered, Marketing Operations coordinates platform selection with Customer Success and the DRI. One communication may use multiple systems and have multiple send owners. Note that due to the changing and fast moving nature of these communications, the email platform can change.

* [Marketo](/handbook/marketing/marketing-operations/marketo/)
* [Gainsight](/handbook/sales/field-operations/customer-success-operations/gainsight/gainsight-gtm/#gainsight)
* Mailgun

[Details In progress]

### Lists

1. The DRI provides the criteria.
2. Enterprise Data pulls the list and supplies the final list through an approved sharing location and links the final list and recipient count in the email issue. Marketing Operations will not accept lists that the Data team did not pull or approve.
3. The Enterprise Data team has their own processes in place for list pulls and Marketing Ops does not own this process.
4. Marketo & Salesforce **do not** contain all records within the user table.
5. The list must be scrubbed for sanctioned countries and GitLab email addresses. For non-SIRT/incident comms, the opt-out value must be honored.

#### List considerations

* List loads greater than 20k take time; 100k+ may take several hours. Each platform has CSV size limits.
* Lists greater than 100k may require verification to protect sending reputation.
* Review copy and merge fields for [RED Data](/handbook/support/workflows/sending_notices) in `mail-merge` fields
* Share recipient lists through the approved data-sharing location, not Slack.
* The list should be 1 row per email, with the columns representing each field.
* For variable fields where there are multiple values, concatenate the data into a single cell per person, separated by a comma. For example: (1234567, 9876543, 4567890).

### Approvals

#### Copy Approvals

For SIRT sends, follow the established SIRT approval process. Approvals are documented in the SIRT copy document; this page does not change those requirements.

For non-SIRT sends, the DRI must establish the appropriate approval group and add the matrix to the copy document. Legal and Corporate Communications must always be included. Other common reviewers include:

* (required) Legal (copy review).
* (required) Corporate Communications / PR.
* Customer Support
* Vice President of Customer Success.
* Vice President of the function initiating the communication.
* Appropriate field teams driven by the scope of customers receiving the communication (SAE/AE, SA, CSM, Professional Services)
* Any other approvers the DRI designates

The DRI records each required role, named approver, and approval status in the copy document’s approval matrix and links it from the issue. Every designated approver must approve the copy before sending. Delivery teams verify that the applicable approval process is complete; they do not select the approvers.

Approvals must be recorded in the request issue or linked approval matrix. Slack agreement alone is not sufficient.

#### Final email approvals and process

* One or two email approvers must be selected and listed on the email issue. This is typically the DRI and possibly one backup. This is not the entire list of copy approvers because the copy has already been approved at this point.
* Email builder will send a sample to the DRI and designated approvers.
* Email builder: If variable fields are included, the email builder will send a couple of different samples with real data in the email.
* Email builder: When sending from Marketo, select a couple of real people from the list and send the test as those people. This will allow the approver to see real data populated and confirm there were no issues with the list load causing variables to be incorrect.
* DRI/Approver must confirm that the merge fields match the primary list for those individual users.
* DRI/Approver will check final copy against the approved email copy document.
* DRI/Approver will check all links in the email.
* DRI/Approver will check sender / reply-to email and subject line.
* DRI/Approver will confirm the recipient count.
* DRI/Approver will confirm approval of the final version in the incident issue. If approved copy or audience changes, obtain updated approval under this process.
* Email builder will verify approval completion for each system’s final build and audience before deployment.
* It is always possible to have a quick Zoom to review together and address any issues or changes

### Email send

* Email builder will confirm the email has been scheduled to send, along with list counts.
* Requestor sends alert to `#sales` and `#customer-success`, and any other required channels on slack
* Email builder will provide initial send results after launch and further reporting at the cadence agreed with the requesting team. Full email stats mature at 48 hours.
* DRI monitors the inbox unless otherwise documented.

## Marketing Operations Set-Up

* Detailed instructions and additional guidelines for Marketing Operations sends through Marketo can be found in the [Marketo emergency send instructions](https://docs.google.com/document/d/126B9YwW_AbonM4ZsX0wVZ9-JddDBZ94qIdqsV9RPqcc/edit?tab=t.0). Please refer to this when sending emergency communications.

### Common Troubleshooting

1. Email won't send
   * Check smart campaign limits, is the send over the limit amount?
   * If email isn't marked operational, you may have to update email comm limits, or mark the email as operational (if this is the case, make sure to double check your filters)

---
title: "VAT ID and Legal Entity Name Validation"
description: "How GitLab captures and validates the sold-to customer's VAT ID and legal entity name on net-new international prospect accounts before an opportunity can be booked."
---

## Overview

As of **7 October 2026**, opportunities on net-new international prospect accounts carry a requirement to validate the account's VAT ID and legal entity name.

**This requirement does not block your deal.** It does not affect quoting, order form generation, or your ability to close. If validation has not been completed, or has not passed, you can still submit the opportunity for approval by selecting an exception reason at the point of submission. There is no separate approval for the exception, and nobody needs to review it first.

**Recent changes.** Three enhancements were deployed in late 2026: smarter legal entity name matching and a clearer message for a VAT ID issued by another country on **25 November 2026**, and support for VAT groups on **2 December 2026**. Validation log entries created before those dates reflect the behaviour as it stood at the time.

### What this does and does not block

| Action | Blocked? |
| --- | --- |
| Quoting | Not blocked |
| Order form generation | Not blocked |
| Submitting for approval | Not blocked. If validation is incomplete, you select an exception reason at submission. |
| Closing the deal | Not blocked |
| Send to Zuora and booking | Not blocked |

**What we mean by "VAT ID".** Throughout this page, "VAT ID" and "VAT ID validation" refer to any tax identification number used to identify a business for indirect tax purposes. This includes:

- VAT numbers (for example, in the EU and UK)
- GST numbers (for example, in Australia, India, and Singapore)
- Other Tax Identification Numbers (TINs) used in the customer's country

A validation is performed via an API call from Salesforce to Fonoa, a third-party tax identification service. Fonoa checks the VAT ID against the official government database for that country and returns the registered company name and the registered address. Fonoa also returns a validation result based on the accuracy of the data sent to Fonoa in the API call. Salesforce stores the Fonoa results on the Account and compares the registered name Fonoa returns against the Salesforce Account Name.

The Salesforce Account is the system of record for the customer's legal entity. The validated Account Name and VAT ID appears on the order form and flows into the Zuora billing account when the deal is booked.

### Why this exists

GitLab validates the customer's VAT ID and registered legal entity name at the point of capture, so that the invoice applies the correct VAT. As a result, both GitLab as well as our customers are not confronted with incorrect (non-recoverable) VAT.

**Why is a valid VAT ID number of the Sold To legal entity important?**

- For GitLab: an invalid or mismatched VAT ID means VAT should have been charged but wasn't. That becomes GitLab's liability, with interest and penalties, and is rarely recoverable from the customer afterwards.
- For the customer: an invoice with an incorrect VAT ID or address is not a valid tax invoice in most jurisdictions, so they cannot reclaim the input VAT; the invoiced VAT becomes an additional cost.

Validating at the point of capture — while the Account Executive (AE) is still in conversation with the customer — prevents incorrect data reaching booking and invoicing, and removes the manual post-invoice correction cycle.

## Phase 1: criteria for when VAT validation applies

In this early roll-out of a larger implementation plan, the requirement applies to an opportunity when **both** of the following are true of its Account:

| Condition | Value |
| --- | --- |
| Account Type | Prospect |
| Account billing country | Anything other than the United States or Canada |

If either condition is not met, no banner appears and no validation is required.

Two consequences worth understanding:

- This requirement is not driven by the opportunity's Subscription Type, but rather by Account status (Prospect vs. Customer). In the future, we intend to expand this requirement to existing customers.
- **Domestic deals are unaffected.** US and Canada accounts are excluded outright.

### Out of scope for the early implementation phase ("Phase 1")

- Web direct and self-service purchases (later phase TBD)
- Renewals, amendments and add-on business (planned for Phase 2)
- Partner and reseller accounts (later phase TBD)
- US and Canada address validation
- Translation of registered names returned in a non-Latin script. Names are not translated or transliterated. Where the registered name and the Account Name are in different writing systems, the AE confirms the match instead. See Step 3.

## The VAT validation banner process

### Step 1 — The prompt appears at Stage 3

Nothing appears at Stages 1 or 2, so early-stage qualification stays frictionless.

From **Stage 3 – Technical Evaluation** onward, a persistent banner appears on the Opportunity for as long as validation is outstanding:

> Please validate the VAT ID and Legal Entity Name. You cannot book the deal until this validation is complete.

The banner wording is stronger than what the system actually does. In Phase 1 you can submit the opportunity for approval without a completed validation by selecting an exception reason, and no one approves that exception. Phase 1 is deliberately permissive so that we can understand where and why validation is not completing. The banner carries a **Validate VAT ID | Legal Entity Name** button and remains visible through Stages 4, 5 and 6 until validation succeeds. It disappears once the account reaches a validated state. Where the account never reaches a validated state, for example where we decide not to change the Account Name, the banner stays indefinitely. See Step 4.

![Validation banner on a Stage 3 opportunity](/images/sales/field-operations/vat-id-validation/stage-3-banner.png)

### Step 2 — Run the validation

Selecting the button opens the **VAT ID Validator**. It shows the account name, the ISO country code, the address on file and the current VAT/Tax ID, and has three tabs.

![The VAT ID Validator on its TIN Validation tab](/images/sales/field-operations/vat-id-validation/validator-tin-validation.png)

#### TIN Validation tab

The default tab, and the one used in most cases.

1. Enter or confirm the **VAT / Tax ID** using information provided by the Prospect.
1. Select the **TIN Type** — Business or Individual. This determines which format and checksum rules Fonoa applies.
1. Answer **Is this VAT ID part of a VAT Group?** This Yes/No toggle defaults to No each time the dialog opens. Answer Yes only where the customer has confirmed it. See [Where the customer is part of a VAT group](#where-the-customer-is-part-of-a-vat-group).
1. Select **Validate VAT ID**.

Fonoa runs a country-specific format pre-check first. If the format fails, the request never reaches the database and the status is set to Invalid - Format immediately.

If the format passes, Salesforce stamps the status "Pending", calls Fonoa with the ISO country code and the VAT ID, and updates the record automatically when the response arrives. There is no need to refresh the page.

#### Country-specific requirements

Certain countries have additional requirements, such as Registered Business Name, UIN, Registered Address Zip Code, etc. Please request this information from the Prospect. Such countries include:

- China
- Croatia
- Egypt
- India
- Indonesia
- Lithuania
- Malaysia
- Mexico
- Philippines
- Poland
- Spain
- Turkey

#### Response time

Depending on the country, the time required to validate varies. For the majority of countries, validation occurs within seconds. For some countries, the validation may take up to 3 minutes. In such scenarios, the user is advised to close the validation pop up and return to the opportunity after a few minutes. The validation continues to run in the background and updates the VAT ID or legal entity name validation status fields with the response received from Fonoa.

#### TIN Search tab, or "Reverse Lookup"

An alternative approach is to search for a company by **name and address** to find its tax ID. This feature should be used when the customer cannot supply the VAT ID.

TIN Search is not available in every country. Fonoa supports format validation in around 120 countries but reverse search in roughly 40. In an unsupported country the search returns an explicit error naming the country, and the AE should obtain the VAT ID from the customer instead.

![The TIN Search tab](/images/sales/field-operations/vat-id-validation/tin-search.png)

The TIN Search passes the Salesforce Account Name and Address as search filters to Fonoa, which queries the relevant government database and returns one or more results. Each result displays fuzzy match percentages for the Name and Address alongside other key attributes. The user reviews these results, selects the best match, and clicks Use this TIN.

The **Is this VAT ID part of a VAT Group?** toggle appears on this tab as well, and behaves the same way.

![TIN Search results showing fuzzy match percentages](/images/sales/field-operations/vat-id-validation/tin-search-results.png)

#### Request Support tab

Opens a case with Sales Operations. See Step 4.

### Step 3 — Read the result

Two statuses are written to the Account, and both must be satisfied before the deal can be booked.

#### VAT Validation Status

| Status | Meaning | Effect at submission |
| --- | --- | --- |
| Valid | Format is valid, the ID was found in the official database, the business is not inactive, and it is tax-registered. | Submits normally |
| Pending | Stamped immediately before the Fonoa call. A temporary state. | Exception reason required |
| Invalid - Format | Failed the country-specific format check. Evaluated before any other rule, so the call never reaches Fonoa. | Exception reason required |
| Invalid - Not Found | The VAT ID is presented in the correct format, but the VAT ID is not present in the official database. | Exception reason required |
| Invalid - Not Tax Registered | Found in the database, but not registered for tax. | Exception reason required |
| Invalid - Inactive | The business status is inactive. | Exception reason required |
| Inconclusive | Fonoa responded but the result did not match any of the above — for example, tax-registered or business status returned as unknown. | Exception reason required |
| Validation Error | The call itself failed, or returned no validation detail. | Exception reason required |

An invalid or inconclusive result is not a dead end. Correct the VAT ID and validate again — each attempt is logged separately and the previous result is not overwritten in the audit history.

**If the VAT ID is from another country.** A VAT ID issued by a country other than the account's address country will not validate. Fonoa looks a number up only in the country Salesforce sends it, which is the account's address country, so a VAT ID from elsewhere is never found and no registered name is returned for it. Where the result is Invalid - Format or Invalid - Not Found, the validator and the opportunity page show:

> VAT ID could not be validated for [the account's address country]. If the VAT ID entered is from another country, it cannot be validated here. Next steps:
>
> - Confirm that the account's address country is correct.
> - If the account's address country is correct, ask the customer for their VAT ID issued by that country.
> - If the entered VAT ID is correct and an update is required to the Salesforce account, select the Request Support tab, enter the reason and create a case.

Valid result:

![A valid result, with the legal entity status set to Tool Verified](/images/sales/field-operations/vat-id-validation/result-valid.png)

Invalid result:

![An invalid result](/images/sales/field-operations/vat-id-validation/result-invalid.png)

#### Legal Entity Validation Status

Once a VAT ID is successfully validated, a legal entity validation status is generated by comparing the registered name returned by Fonoa with the Salesforce Account Name.

| Status | How it is set | Effect at submission |
| --- | --- | --- |
| Tool-Verified | Automatic. Fonoa's registered name matches the Account Name, either exactly or after normalisation. | Submits normally |
| Sales Rep-Verified | Manual. The AE selects **Mark as Verified** after confirming the name directly with the customer. | Submits normally |
| Sales Ops-Verified | Set when Sales Operations closes the Account Name Change/M&A case **having updated the Account Name**. Closing the case without a name change leaves the status at Pending Sales Ops Update. | Submits normally |
| Part of VAT Group | Automatic. The AE answered Yes to the VAT group question, so the name was not compared. | Submits normally |
| Pending Review | Automatic. Fonoa returned no registered name, or the two names are in different writing systems, so there is nothing to compare automatically. | Exception reason required |
| Pending Sales Ops Update | Automatic. Fonoa returned a registered name associated with the VAT ID, and the name does not match the Account Name. | Exception reason required |

#### How the name comparison works

Both names are normalised before they are compared. The comparison ignores casing, accents, punctuation, spacing and word order, and it recognises legal forms abbreviated per country, so `Generali Finance sp. z o.o.` matches `"GENERALI FINANCE" SPÓŁKA Z OGRANICZONĄ ODPOWIEDZIALNOŚCIĄ`. The rules are held as configuration rather than code, including a per-country legal form dictionary, so a category can be added without a release.

**You do not need to spell the full legal form into the Account Name to pass validation.**

There are four outcomes:

| Outcome | Legal Entity Validation Status | What happens next |
| --- | --- | --- |
| The names match exactly, or match after normalisation | Tool-Verified | Nothing to do. |
| The two names are in different writing systems, for example Japanese and Latin | Pending Review | Confirm the legal entity name with the customer, then select **Mark as Verified**, which sets Sales Rep-Verified. |
| The names do not match after normalisation | Pending Sales Ops Update | Request Support. See Step 4. |
| Fonoa returned no registered name | Pending Review | The validator displays: *"Fonoa did not return a Registered Business Name for this validation. Click the button 'Mark as Verified' to confirm the Registered Business Name has been verified with the Customer."* Confirm the name with the customer, then select **Mark as Verified**. |

Use **Mark as Verified** only after **confirming the legal entity name with the customer**. This is an assertion on the record, and it is what permits the deal to be booked.

![Pending Review, with the Mark as Verified button](/images/sales/field-operations/vat-id-validation/pending-review.png)

#### What still goes to Sales Ops

Four categories are deliberately held for review rather than passed automatically:

- **A legal form missing on our side.** Fonoa returns `StorkJet GmbH` and the Account Name is `StorkJet`. The legal form is part of the legal entity name, so the Account Name genuinely does need correcting.
- **Near-identical spelling.** Close but not equal after normalisation. Similarly named entities are frequently different companies.
- **Insolvency or liquidation wording,** for example `i.I.` or `in Abwicklung`. The status of the entity matters for tax.
- **A legal form inside the registered name** rather than at either end.

The banner tells you the names did not match, but it does not say which rule decided it. The reasons are written to the validation log for reporting rather than for reps. This is a known gap, and it will be revisited once there is live data to work from.

#### Where the customer is part of a VAT group

A VAT group has a single VAT ID, which the tax authority registers to the group representative. Fonoa returns the representative's name rather than the name of the subsidiary being invoiced, so the name comparison failed every time, even where the customer's data was entirely correct. This is a limitation of what the tax authorities publish, not something Fonoa can resolve.

The VAT ID Validator asks **Is this VAT ID part of a VAT Group?** as a Yes/No toggle on both the TIN Validation and TIN Search tabs. It defaults to No each time the dialog opens, so it is never answered on the AE's behalf. Answer Yes only where the customer has confirmed it.

Answering **Yes** changes three things:

- The VAT ID is still validated as normal, against the account's country. A VAT ID failure still leads to Request Support and a Sales Ops case.
- The legal entity name is not compared. No mismatch message is shown, and no Sales Ops case is prompted for the name.
- Legal Entity Validation Status is set to **Part of VAT Group**, which counts as complete. An exception reason is needed only where the VAT ID itself fails.

Answering **No** changes nothing. The validation behaves exactly as it does for any other account.

The AE's answer is stored on the validation log, and Fonoa's registered name is kept alongside it.

### Step 4 — Name mismatch: raise a Sales Operations case

Most name differences now resolve without a case. This step covers what is left: a name that does not match after normalisation, where the account is not part of a VAT group and the two names are not in different writing systems.

Where Fonoa's registered name does not match the Account Name, the validator shows the two names side by side:

> Legal Entity Name Validation: Fonoa's registered company name [registered name] does not match the Account name [account name]. Please click Request Support to open a case with Sales Ops to change the name of this account.

Selecting **Request Support** within the VAT ID Validator creates an **Account Name Change/M&A** case in a single step. The team, request type and details are pre-filled; the mandatory reason/notes field is pre-populated with the detail of the mismatch:

> Fonoa's database lookup returned legal entity name "[legal entity name returned by Fonoa]" which does not match the Salesforce Account name "[Salesforce account name]". Please, update the Salesforce account name to match the legal entity name.

The text above is generated automatically. Please review it, edit as needed, and submit. The case is owned by the **Sales Ops Team** queue — no manual routing is required.

Mismatch banner:

![The legal entity name mismatch](/images/sales/field-operations/vat-id-validation/name-mismatch.png)

Account Name Change/M&A case:

![The pre-filled Account Name Change and M&A case](/images/sales/field-operations/vat-id-validation/sales-ops-case.png)

**Do not wait for the case.** You do not need the case resolved before you move the deal forward. Quoting and order form generation continue as normal, and you can submit for approval straight away using an exception reason.

Where a mismatch does reach this step, it is more likely than it used to be that the Account Name genuinely needs changing, most often because a legal form is missing on our side. Raising the case is how we get the underlying data corrected over time, it is not a gate on your deal.

#### The banner will not go away, and that is expected

The banner clears only when the Legal Entity Validation Status passes, and in a name mismatch that means the Account Name has actually been changed to match the registered name Fonoa returned. If we do not change the name, the status stays at Pending Sales Ops Update and **the banner stays on the opportunity indefinitely**.

To be specific about what does and does not clear it:

- **Raising the case does not clear the banner.**
- **Sales Operations closing the case does not clear it either**, where the case was closed without changing the Account Name. There are legitimate reasons not to change a name, and closing the case that way is a normal outcome, not a mistake.
- **The banner stays on every opportunity on that account**, not just the one you are working, for as long as the two names do not match.
- **None of this stops you.** Submit for approval, select an exception reason, and the deal proceeds. You will keep seeing the banner afterwards, on this deal and on the next one.

Do not treat the banner disappearing as the signal that you are clear to submit. In these scenarios it will not disappear, and you do not need it to.

When the case is created, the Legal Entity Validation Status is set to Pending Sales Ops Update, so the account does not sit on Pending Review while the case is in flight. This happens even if the popup is dismissed early.

#### Tasks performed by the Sales Operations team

Sales Operations reviews the case and corrects whichever of the Account Name, VAT ID or sold-to country is shown by Fonoa to be in conflict. Where they update the Account Name to match the registered name, the Legal Entity Validation Status is set to Sales Ops Verified and the banner clears. Where they close the case without changing the Account Name, the status stays at Pending Sales Ops Update and the banner remains. Both are valid outcomes, and neither one holds up your deal.

### Step 5 — Sold-to country mismatch on the quote

Tax is determined from the Account's country. Where the Sold-To Contact's **country** differs from the Sold-To Account's country, a warning appears on the quote:

> WARNING: Sold To Country Mismatch: The Sold To Contact's country [contact country] is different from the Account's country [account country]. VAT will be calculated incorrectly. Please escalate to the Sales Ops/Deal Desk team.

This warning does not block the quote, but ignoring it produces incorrect tax on the invoice. Please escalate this to the Sales Ops/Deal Desk team for support.

![The sold-to country mismatch warning on a quote](/images/sales/field-operations/vat-id-validation/quote-country-mismatch.png)

### Step 6 — Submitting for approval

The submission is ready for **Submit for Approval**. The submission passes when:

- VAT Validation Status is Valid, **and**
- Legal Entity Validation Status is Tool-Verified, Sales Rep-Verified, Sales Ops-Verified or Part of VAT Group

With both satisfied, the submission proceeds with no additional prompt.

![The account fields once validation is complete](/images/sales/field-operations/vat-id-validation/account-fields-complete.png)

### Step 7 — Exceptions

Where validation is incomplete, the Account Executive can still submit for approval but is now asked whether to proceed with an exception:

> Would you like to submit this Opportunity with an exception reason?

Selecting **No** aborts the submission and the opportunity stays where it is. Selecting **Yes** requires an exception reason:

| Exception reason | Use when |
| --- | --- |
| Customer acknowledged that they don't have a valid VAT ID | The customer has confirmed they are not VAT-registered. |
| Customer has provided VAT exemption certificate | An exemption certificate has been received. Attach it to the opportunity. |
| Case Pending with Sales Ops | An Account Name Change/M&A case is open and unresolved. |
| Validation Tool Issue | The validator or Fonoa is not returning a usable result. |
| Other | Anything else. Additional detail is mandatory. |

**No one approves the exception.** There is no approval queue, no reviewer, and no waiting. You select the reason, the submission proceeds, and the reason is logged. Deal Desk is not an approver here, and there is no override request for anyone to process.

![Submitting for approval with an exception reason](/images/sales/field-operations/vat-id-validation/submit-with-exception.png)

Where the account is part of a VAT group, an exception reason is required only if the VAT ID itself fails. The legal entity name is not a reason to submit with an exception on these accounts, because it was not compared.

The reason is written to the validation log against the account and opportunity, which will become part of the record for the opportunity and customer information. Every exception is visible to Tax, Finance and Sales Operations, so choose the reason that is actually true.

An exception does not mark the account as validated. The account continues to report as pending validation until the underlying VAT ID and legal entity name are resolved.

### Step 8 — Order form and downstream systems

The order form displays the sold-to legal entity name and the VAT ID from the Account.

On "Closed Won" and "Send to Zuora" attributes in Salesforce, the Account Name populates the Zuora billing account name. The validated VAT ID flows to the Zuora VAT ID field. Tax rules read the VAT ID at billing-account level, which is why the Account must be correct before the quote is sent.

The billing account is created within Zuora at the end of the Salesforce validation sequence, illustrated as follows:

Account → Opportunity → Quote → Quote Approval → Opportunity Approval → Closed Won → Quote Sent to Zuora → Billing Account

## Field reference

The following fields are retained in the Account, under **Other Account Info**, beside the existing VAT/Tax ID field.

| Field | Populated by | Notes |
| --- | --- | --- |
| VAT/Tax ID | You | The customer's VAT or tax identification number. |
| VAT Validation Status | System | Result of the Fonoa check. See Step 3. |
| VAT Last Validated Date | System | Timestamp of the most recent validation attempt. |
| Legal Entity Validation Status | System, or the AE via Mark as Verified | Result of the name comparison. See Step 3. |
| Legal Entity Validation Date | System | Timestamp of the most recent legal entity determination. |

Both status fields are **read-only for Sales**. Edit access is limited to Sales Operations, Finance User and System Administrator. Reps change these values through the validator, not by editing the field.

Every validation attempt also writes an append-only log record capturing the VAT ID submitted, the Fonoa response, the registered name and address, the resulting status, and any exception reason. Attempts are never overwritten. The log record also holds:

| Field | Populated by | Notes |
| --- | --- | --- |
| Legal Entity Match Method | System | How the name was matched: Exact, Normalised, Cross-script or Not matched. |
| Legal Entity Match Rules | System | Which normalisation rules were applied, and the reason where the names did not match. |
| Part of VAT Group | The AE, via the validator | Whether the AE answered Yes to the VAT group question. |

## Who does what

| Role | Responsibility |
| --- | --- |
| Account Executive (AE) / opportunity owner | Obtains the VAT ID and legal entity name from the customer. Runs validation from Stage 3. Answers the VAT group question. Raises a Sales Ops case on mismatches. Selects an exception reason where validation cannot be completed. |
| Sales Operations | Owns the Account Name Change/M&A queue. Corrects the Account Name, VAT ID or sold-to country and closes the case. |
| Deal Desk | Supports AEs on quote-level sold-to country mismatches. Deal Desk does not approve exceptions and there is nothing for Deal Desk to release. |
| Tax and Finance | Monitors exception volumes and reasons; owns the VAT compliance and reporting. |

## Things to watch

- **Validation never blocks a deal.** Quoting, order form generation, closing and booking all continue. Where validation is incomplete you submit with an exception reason, which nobody has to approve.
- **A persistent banner is not a problem to solve.** Where we have decided not to change an Account Name, the banner stays on that account permanently. Submit with an exception reason and carry on.
- **Validate before you quote.** Tax determination and the Zuora billing account both read from the Account. Creating a quote before validation completes can leave the VAT ID off the billing account.
- **Most name differences now pass on their own.** Abbreviated legal forms, accents, punctuation and casing are handled automatically. Where a name still fails, the Account Name most likely does need changing, usually because a legal form is missing on our side.
- **Part of VAT Group is a passing status, not an error.** Where you see it, the name check was skipped on purpose and there is nothing to chase.
- **The Account Name is the Sold-To legal entity name.** The Account Name is not the trading name, the brand name, or the ultimate parent name.
- **Mark as Verified is an assertion.** Only use it after you have actually confirmed the name with the customer.
- **Exceptions are visible.** Every exception reason is reported on. It is a documented path, not a workaround.

## Getting help

For a validation result you believe is wrong, or a deal held up by validation, post in `#sales-support`.

For an Account Name, VAT ID or sold-to country correction, **use Request Support inside the VAT ID Validator, not the Request Support button on the Opportunity page.** The Opportunity has its own Request Support button that routes elsewhere and will not carry any of the mismatch detail. The validator's Request Support tab creates the Account Name Change/M&A case with both names already filled in, routed straight to the Sales Ops Team queue. The underlying case type and queue are the same ones documented under [Requesting Internal Support](/handbook/sales/field-operations/requesting-internal-support/).

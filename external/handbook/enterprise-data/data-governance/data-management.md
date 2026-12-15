---
title: "Data Team Data Management Page"
description: "The Data Management Page covers the content around managing, securing, and governing the Enterprise Data Platform and related activities."
---

## Purpose

Data Management covers practices and policies around managing, securing, and governing the [Enterprise Data Platform](/handbook/enterprise-data/platform/) and activities related to it. The technical components of the Enterprise Data Platform are listed in the [GitLab Tech Stack](/handbook/business-technology/tech-stack-applications/).

## Scope

### Data Security Practices

The Enterprise Data Platform captures, processes, and stores [data collected from many systems](/handbook/enterprise-data/platform/). Not all of this data is of the same importance and we use the [Critical System Tier](/handbook/security/security-assurance/security-risk/storm-program/critical-systems/) framework and [Data Classification Standard](/handbook/security/policies_and_standards/data-classification-standard/) to help us determine what data is most important and how to best secure it.

## Roles & Responsibilities

| Role  | Responsibility |
| :-- | :-- |
| GitLab Team Members | Responsible for following the requirements in this procedure |
| Data Management Team | Responsible for implementing and executing this procedure |
| Data Management (Code Owners) | Responsible for approving significant changes and exceptions to this procedure |

## Standard

### Snowflake

We deploy a Role-Based Data Access Scheme in Snowflake:

* User Access is managed with Okta and [Access Requests are managed with GitLab](/handbook/enterprise-data/platform/#warehouse-access)
* Each user is assigned one more [Roles based on their job function](/handbook/enterprise-data/platform/#snowflake-permissions-paradigm) and this configuration is managed with [Permifrost](/handbook/enterprise-data/platform/permifrost/)

Additional controls include:

* Based on the Data Classification standard, [data is managed with Databases and Schemas](/handbook/enterprise-data/platform/#data-storage)
* Every query/user/process is assigned a [pre-defined Warehouse, or Compute Resource](/handbook/enterprise-data/platform/#compute-resources)
* [Passwords are rotated](/handbook/enterprise-data/platform/#passwords)

### Data Categorization

In the Data Platform at GitLab we have multiple categories. Its good to highlight that each category applies to all the data. This means that every Data Product (extracted source, table, row, field, dashboard, pump, etc..) is applicable to **each** of the data categories.

| Data category | Description | Possible values | How to handle | Access controls |
| ------------- | ----------- | --------------- | ------------- | --------------- |
| Data Classification | The type and level of data. | Red, Orange, Yellow, Green. | Red data is not allowed to be stored in the Data Platform. Follow the [general data security controls](/handbook/enterprise-data/data-governance/data-management/#general-data-security-controls). | No particular controls in place. |
| MNPI | This is material non public information. | MNPI or not MNPI. | Follow the [SAFE Data guide](/handbook/enterprise-data/platform/safe-data/). | Access is granted by Permifrost. GitLab Team Members will become a designated insider. |
| Sensitive data | Data that is considered to be kept sensitive and not be shared with all GitLab Team members by default. | Sensitive or not Sensitive. | Sensitive data is [masked](/handbook/enterprise-data/platform/dbt-guide/#sensitive-data) via DBT | Access is granted by Permifrost. |
| Personal data | Sometimes also referenced as PII. Any data that describes or is reasonably capable of being associated with or linked to an identifiable natural person. Full description on the [security handbook page](/handbook/security/policies_and_standards/data-classification-standard/#data-classification-definitions). | Personal data or not personal data | Work with our Legal Privacy team to obtain approval for processing personal data | See [Personal Data Handling Section](/handbook/enterprise-data/data-governance/data-management/#personal-data-handling) |
| Sensitive Personal data | Data related to race/ethnicity, health or medical details, biometric or genetic data, religion, political affiliation or philosophy, sexual orientation, criminal offenses, citizenship/immigraion, or trade unions. | Sensitive personal data or not sensitive personal data | Privacy legislation prohibits the processing of these types of data elements, except in limited circumstances. Work with our Legal Privacy team to obtain approval for processing personal data and include People Operations, if sensitive Personal Data is related to GitLab Team Members |  Depends on legal guidance.  [Masking](/handbook/enterprise-data/platform/dbt-guide/#sensitive-data) could be used (static or dynamic) if needed.  |

### Personal Data Handling

Personal data (PII) requires special handling across the Enterprise Data Platform. The following principles guide how we manage personal data:

* **Data Minimization**: Do not include personal data in data products unless it is necessary for a specific business purpose.
* **Dynamic Masking**: Always apply [dynamic masking policies](/handbook/enterprise-data/platform/dbt-guide/#sensitive-data) to personal data fields in the `PREP` and `PROD` layers of Snowflake.
* **Unified Approach**: Handle all personal data (both GitLab Team Member data and external user/customer data) with the same highest sensitivity standards. Do not create distinctions between employee and external user PII, as this complicates compliance and implementation.
* **Public Data Exception**: The following Team Member data elements don't require masking in isolation since they are effectively public: Team Member name, work email address, and GitLab username. However, when these elements are paired with other data (for example, Team Member name + location for event attendnace or username + MR response time), they become personal data and must be masked.
* **Permission Alignment**: Access permissions for dynamically masked personal data should loosely mirror the permissions of the underlying data sources to the best extent possible. This means we will have masking roles per business function (for example, Marketing Personal Data, Sales Personal Data, PeopleTeam Personal Data) which team members can request access to via the regular Access Request process.

### General Data Security Controls

* For the purpose of defining Data Controls, the Enterprise Data Platform is a [Tier 1 system](/handbook/security/security-assurance/security-risk/storm-program/critical-systems/).
* `IMPORTANT`: [Customer Private RED data](/handbook/security/policies_and_standards/data-classification-standard/#red) is prohibited from permanent storage in the Enterprise Data Platform.

| Control | RED | ORANGE | YELLOW |
| :-- | :-- | :-- | :-- |
| **General Data Controls** | | | |
| Data Registry Listing  | Required | Required | Recommended |
| Encryption At Rest | Required | Required | Required |
| Encryption In Transit | Required | Required | Required |
| Privacy Review | Required | Recommended | Not Required |
| Data Retention Procedures | Required | Recommended | Not Required |
| **Data Infrastructure Controls** | | | |
| Multi-Factor Authentication | Required | Required | Required |
| Role Based Access | Required | Required | Required |
| Access Logging | Required | Required | Recommended |
| **Data Warehouse Controls** | | | |
| Quarterly Snowflake User Audits | Required | Required | Required |
| Quarterly SiSense User Audits | Required  | Required | Required |
| Quarterly Change Management Review | Required  | Recommended | Not Required |
| Quarterly RED Data Scanner | Required | N/A | N/A |
| **Endpoint Devices** | | | |
| Anti-Malware | Required | Required | Required |
| Full-Disk Encryption | Required | Required | Required |
| Quarterly Data Purge | Required | Required | Required |

* **Data Infrastructure**: includes any systems with interact access or process data as part of a Data Warehouse and makes data available to end users.
* **Data Warehouse Controls**: The Enterprise Data Warehouse is a Tier 1 System.
* **Endpoint Devices**: All Endpoints Which Have Access To The Data Warehouse are Classified as Tier 1

### Quarterly Data Health and Security Audit

A **Quarterly Audit** is performed to validate system security, such as ensuring the right people have correct data access configuration and data pipelines are running correctly. It feeds Security Assurance's user access review.

The audit used to be a largely manual process. It is now automated in the public [gitlab-data/extract](https://gitlab.com/gitlab-data/extract) project, which is the source of truth for the checks. The DAG runs automatically every quarter and creates the issues, so the audit no longer depends on someone remembering to start it. A team member then starts the quarterly-audit skill by hand on those issues, and a human makes the final call on every check. The checks change over time, so they are not listed here; review the checks folder linked below to see what is currently checked.

1. Every quarter, the [`quarterly_audit` DAG](https://gitlab.com/gitlab-data/extract/-/blob/main/dags/general/quarterly_audit.py) runs the [quarterly audit script](https://gitlab.com/gitlab-data/extract/-/blob/main/extract/audit/quarterly/scripts/quarterly_audit.py), which creates a confidential parent issue and one child issue per check.
1. A team member starts the [quarterly-audit skill](https://gitlab.com/gitlab-data/extract/-/tree/main/agents/skills/quarterly-audit) by hand on the created issues. It works through the child issues with a human, who makes the final call. The automation never revokes access, disables an account, or drops a table.

Where to look:

* [Audit README](https://gitlab.com/gitlab-data/extract/-/blob/main/extract/audit/quarterly/README.md): how to run the audit.
* [Checks folder](https://gitlab.com/gitlab-data/extract/-/tree/main/extract/audit/quarterly/checks): all queries and steps for each check.

The private runbook holds only sensitive information, such as who to tag and sensitive queries. Everything else lives in the public extract project. The label `~"Quarterly Data Health and Security Audit"` is used for all issues and merge requests related to the Quarterly audit.

## Exceptions

Exceptions to this procedure will be tracked as per the [Information Security Policy Exception Management Process](/handbook/security/controlled-document-procedure/#exceptions).

## References

* [Controlled Document Procedure](/handbook/security/controlled-document-procedure/)

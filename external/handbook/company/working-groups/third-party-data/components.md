---
title: "Third-Party Data Working Group: Components and decisions"
description: "Each component and decision of the third-party data platform, with its DRI."
---

Each component has a DRI, who makes the call when the work is blocked. The first five groups block Customer Zero, so each of their components has a Customer Zero bar and a GA bar. The beta uses the Customer Zero bars too. Customers bring their own data, so the beta also needs the API terms and the user docs. The last group only blocks GA, because Customer Zero and the beta run on GitLab.com alone.

## Platform

| Component | DRI | Team | Customer Zero bar | GA bar |
|-----------|-----|------|-------------------|--------|
| Runtime and write contract | Ankit Bhatnagar, Abhinaba Ghosh | Data Foundations, Intelligence Integrations, Orbit | Connectors write raw data through one contract. | Documented for any connector author |
| Connectors | Ankit Bhatnagar, Michael Usachenko | Data Foundations, Orbit | Jira, Confluence, Slack and incident.io | The sources in the Orbit integration priorities report |
| Credential storage | Ankit Bhatnagar | Data Foundations | An encrypted store on GitLab.com for OAuth tokens and API keys. Tokens refresh on their own. Disconnecting a source deletes its credentials. | Every deployment type, plus rotation |
| Key management | Ankit Bhatnagar | Data Foundations | One key service on GitLab.com, with one data key per customer | Cloud KMS, AWS KMS, OpenBao and a secret file |
| Landing zone | Ankit Bhatnagar | Data Foundations | Raw data, encrypted at rest. Every record carries its customer and source instance. | Every source |
| Silver layer | Ankit Bhatnagar | Data Foundations | A fixed schema, enriched so joins to GitLab IDs work | Versioned and documented for other products. Identity mapping. |
| Rate limits and backfill | Ankit Bhatnagar | Data Foundations | We respect source limits. Frequent backfills are OK. | Large backfills are limited. |
| Schema evolution | Ankit Bhatnagar | Data Foundations, Orbit | A full re-index is OK. | No full re-index |
| Deletions | Ankit Bhatnagar | Data Foundations, Orbit | Disconnecting a source deletes all its data. | Same |
| Entities | Bohdan Parkhomchuk | Orbit | Orbit defines only the entities it needs. | Same |

Intelligence Integrations also moves the Integration Factory connectors to the write contract, starting in 19.8. No milestone of the group waits for this work, so it can take the time it needs.

## Orbit

| Component | DRI | Team | Customer Zero bar | GA bar |
|-----------|-----|------|-------------------|--------|
| Indexing | Jean-Gabriel Doyon | Orbit | Sources are indexed from Silver with no Orbit code change. | Every new source too. Freshness targets are met. |
| Query | Jean-Gabriel Doyon | Orbit | One query returns GitLab data, indexed sources and live Slack data. | Performance targets are met. |
| Authorization | Jean-Gabriel Doyon | Orbit | Live queries use the user's token. We only index what the whole org can read. | Source permissions map to Orbit redaction. |
| Enablement | Jean-Gabriel Doyon | Orbit | A feature flag on our group | A gradual rollout |
| UI | Jean-Gabriel Doyon | Orbit | Results show in the Orbit UI and Duo Chat. An admin connects a source through the API. | An admin UI to connect, watch and disconnect a source |

## Deployment and operations

| Component | DRI | Team | Customer Zero bar | GA bar |
|-----------|-----|------|-------------------|--------|
| GitLab.com deployment | Jean-Gabriel Doyon | Orbit, Data Foundations | A CI pipeline, a Helm chart and an Argo CD app | Same |
| Operations | Ankit Bhatnagar | Data Foundations, Orbit | Alerts, a runbook and on-call in business hours | SLOs and full on-call |
| Telemetry | Ashwin Bilgi | Analytics Instrumentation | Queries per group, and how many touch third-party data. Events for live reads and sync failures. | Same |
| Cost and capacity | Jean-Gabriel Doyon | Data Foundations, Orbit | A rough cost per source | A cost model |

## Security, legal and access

| Component | DRI | Team | Customer Zero bar | GA bar |
|-----------|-----|------|-------------------|--------|
| Security review and threat model | Jean-Gabriel Doyon | AppSec | Required | Same |
| Production Readiness Review | Jean-Gabriel Doyon, Ankit Bhatnagar | Orbit, Data Foundations | Required for GitLab.com | Dedicated and Self-Managed additions |
| API terms | Jean-Gabriel Doyon | Legal | Not applicable | Legal review is done. This is needed for the beta. |
| Customer Zero access | Jean-Gabriel Doyon | Orbit | IT and Security approve access to our own sources. | Not applicable |

## Product and docs

| Component | DRI | Team | Customer Zero bar | GA bar |
|-----------|-----|------|-------------------|--------|
| Product and UX | Jean-Gabriel Doyon | Data Foundations, Orbit | An internal how-to | Connection UX and Support enablement |
| Documentation | Jean-Gabriel Doyon | Technical Writing | The design, the connector contract and the on-call runbook | User docs are needed for the beta. API docs to send nodes and edges, and a Support runbook. |

## GA only

| Component | DRI | Team | GA bar |
|-----------|-----|------|--------|
| Dedicated, Cells and Self-Managed | Jean-Gabriel Doyon | Distribution, Orbit, Data Foundations | Every GA bar is met on each deployment type. |

## Decisions

Each decision has a DRI, who makes the call after hearing from the teams that are consulted.

| Decision | DRI | Consulted | Due |
|----------|-----|-----------|-----|
| Ownership and staffing | Saurabh Chopra, Angelo Rivera | Data Foundations, Orbit, Data Products | 19.7 |
| Extraction, landing zone and credentials design | Jean-Gabriel Doyon | Data Foundations, Orbit, Data Products, Intelligence Integrations, AppSec, Brian Greene | 19.8 |
| Write contract for connectors | Ankit Bhatnagar | Data Foundations, Intelligence Integrations, Orbit, Brian Greene | 19.8 |
| Graph contract, indexing and query design | Jean-Gabriel Doyon | Data Foundations, Data Products, AppSec | 19.8 |
| Source permissions in Orbit | Jean-Gabriel Doyon | Data Foundations, Intelligence Integrations, AppSec | 19.8 |
| Silver access for Data Products | Ankit Bhatnagar | Data Products | 19.9 |
| Applications on third-party data | Abhinaba Ghosh | Data Foundations, Analytics Instrumentation | After GA |
| Escalations | Jean-Gabriel Doyon | Angelo Rivera | Ongoing |

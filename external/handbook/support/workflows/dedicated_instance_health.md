---
title: GitLab Dedicated Observability and Monitoring (Grafana)
category: GitLab Dedicated
description: "GitLab Dedicated Support - Observability and Monitoring"
---

## Grafana data is primarily for internal use

Monitoring and observability graphs from Grafana should not be shared with
customers by default.

If you think sharing graphs would benefit the customer, please read
[Sharing internal logs, data & graphs](/handbook/support/workflows/dedicated/#sharing-internal-logs-data--graphs).

## Accessing Grafana

Grafana instances use Okta for authentication. On the login page, click **Sign in with OAuth**.

To request access, submit a request via Lumos for **GitLab Dedicated Observability (Prod)** and/or **GitLab Dedicated Observability (PreProd)**. For the supportsandbox tenant, request **GitLab Dedicated Observability (Test)**.

**Note:** Prior to the Okta SSO migration, Grafana authentication used stored credentials from the `GitLab Dedicated - Support` 1Password Vault. These credentials are now disabled by default and reserved for 'break glass' events only. On tenants that have been migrated, using them results in a `"Login failed: RBAC: access denied"` error.

### Preprod deployments

Use the [GitLab Dedicated Preprod switchboard](./dedicated_switchboard.md#customers-with-dedicated-preprod-deployments) to find links to the Grafana dashboard for a specific customer.

## Finding Dashboards

When logging in for the first time, dashboards are not immediately visible and you will be greeted by a Grafana welcome screen. To find the dashboards:

1. In the left pane, click on `Dashboards`.
1. The `Dashboards` page has a searchable list of all the dashboards available to you
1. The `Triage` dashboard is the best starting point, especially if you are new to Grafana.

## Grafana tips

The `General / Triage` dashboard is most useful for an emergency as it has the pods all laid out in a single view. By default it has 6 hours of data. It is helpful for finding blips & dips. Use this data to correlate to other dashboards.

If there is a point of interest on a given graph in the dashboard, you can `click + drag` to zoom in on the graph.

Remember that Grafana is used for visualizing issues and spotting problems. It won't tell us directly what is wrong. You must correlate to [the logs](/handbook/support/workflows/dedicated_logs/) to find the exact problem.

As an example, the Triage dashboard may show that `webservice` errors are increasing. Use this to correlate an approximate time and [filter](/handbook/support/workflows/dedicated_logs/#fields-and-filters) out the other logs by the `kubernetes.labels.app` to find the error for just `webservice`.

The `General / Triage` dashboard contains information about **Service Apdex** (application performance index), **Service Error Ratio**, **RPS** (requests per second) and **Saturation** information for each service included in that dashboard. In general, you should notice that increases in the **Service Error Ratio** correspond to decreases in the **Service Apdex**. Read more about [GitLab Dedicated SLAs](https://docs.gitlab.com/administration/dedicated/disaster_recovery/).

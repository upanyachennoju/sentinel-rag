---
title: "FinOps Glossary"
description: "Definitions of the terms the Cloud Cost Utilization team uses for FinOps opportunities, cloud cost data, cost allocation, and cost attribution"
---

## Overview

This glossary defines the terms the [Cloud Cost Utilization (CCU) team](_index.md) uses for FinOps opportunities, cloud cost data, and how we allocate and attribute cost. Use these terms in issues, handbook pages, and reports, so that a term or a figure means the same thing wherever it appears.

Where a term comes from the [FinOps Open Cost and Usage Specification (FOCUS)](https://focus.finops.org/), we use the FOCUS meaning.

## FinOps opportunities and their outcome

### FinOps

The practice of making cloud spend visible, accountable, and efficient, shared by engineering, finance, and the business. See the [FinOps Foundation](https://www.finops.org/introduction/what-is-finops/) for the wider definition. At GitLab, the CCU team drives this practice for cloud infrastructure.

### FinOps opportunity

A change that reduces what GitLab spends on cloud infrastructure, or gets more value from the same spend. It is the generic term for any such change, named after the `FinOps::Opportunity` labels. On its own, opportunity means a FinOps opportunity. Each opportunity is tracked in a GitLab issue and moves through [opportunity stages](#opportunity-stages); see [FinOps Opportunities](opportunities.md).

An opportunity is one of three types:

- An opportunity that reduces the [run rate](#run-rate), for example rightsizing, deleting idle resources, or a cheaper storage class. Its outcome is a [run-rate reduction](#run-rate-reduction).
- An [efficiency](#efficiency) opportunity.
- A [cost avoidance](#cost-avoidance) opportunity.

### Opportunity stages

The stages a FinOps opportunity moves through: Proposed, Confirmed, Committed, Implemented, and Realized, or Discarded when we decide not to pursue it. Each stage has a `FinOps::Opportunity::<Stage>` scoped label. See [Stages](opportunities.md#stages) for what each stage means and who moves an opportunity to the next one.

### Delivered

An opportunity in the Implemented or Realized stage. Its run-rate reduction counts from the day the change went live, if its [status note](#status-note) gives that day in `delivered_on`, or else from the day it moved to Implemented, or straight to Realized.

### Run rate

What a service, or the whole cloud bill, costs per month at current usage and prices. Annualized, it is the monthly figure times 12.

### Run-rate reduction

The outcome we aim for, and the figure we track a FinOps opportunity by: a cut in what a service costs per month, times 12, in US dollars per year. It is an engineering number.

The owning team records an estimate in the opportunity's [status note](#status-note) and, once the opportunity is Realized, the figure it measured or agreed upon as the impact. FinOps can check it against billing data, for example by comparing the [effective cost](#effective-cost) of the changed scope before and after the change. Run-rate reduction is counted gross per change, and setbacks are shown beside it rather than netted against it.

When you describe the outcome of an opportunity, say run-rate reduction, not cost savings.

### In-year run-rate reduction

The part of a run-rate reduction that lands in the current fiscal year: the annual run-rate reduction times the number of days left in the fiscal year after the change is implemented, divided by 365.

### Savings

A finance number: the [annual operating plan (AOP)](#annual-operating-plan-aop) budget minus actual costs, counted once, at month close. Until month close, it is estimated savings. Savings need a budget to compare with: we can reduce the run rate and still end over the AOP.

Every saving is a run-rate reduction, but not every run-rate reduction is a saving. When unsure, say run-rate reduction.

### Cost avoidance

A cost that never reached the bill, because we acted first, for example a guardrail or automation that stops waste from appearing. Cost avoidance has its own line and never counts toward the run-rate reduction target, because the bill has no "before" to compare with. If the avoided cost was planned in the AOP, it still shows up as savings.

### Efficiency

A FinOps opportunity type where we serve more for the same spend, for example higher utilization of an existing node pool, even when the bill does not go down.

### Annual operating plan (AOP)

The budget for the fiscal year, including the planned cloud spend. Savings are measured against it.

### Net new initiative

A known cost that is not yet in the run rate, for example a new feature or an experiment. It has its own line in the AOP, which needs adjusting for it, and above a threshold it needs formal approval by FinOps and Financial Planning and Analysis (FP&A). At launch, it becomes part of the run rate. It does not count as a setback against run-rate reduction while it stays within its line.

### Baseline

The current cost or usage of the resources in scope of an opportunity, before the change. The opportunity issue says how it was measured.

### Status note

An internal note on an opportunity issue, headed `## FinOps status`, that records where the opportunity stands, and is used to collect data such as the estimated or realized run-rate reduction and the day the change went live. For each of these values, the most recent note that gives it counts. See [Status note format](opportunities.md#status-note-format).

### Owning team

The team that owns the infrastructure resources in scope of an opportunity, as recorded in the [service catalog](#service-catalog). Its engineering manager commits to delivering the change.

## Cloud cost data

### FOCUS

The [FinOps Open Cost and Usage Specification](https://focus.finops.org/), an open standard for cloud billing data. Billing data from Google Cloud and AWS lands in the [Engineering Data Warehouse](#engineering-data-warehouse) in FOCUS 1.2 format, so both providers share one schema.

### Line item

One row of a cloud provider's billing data: a charge for one SKU, resource, and period. Cost allocation and label compliance are evaluated per line item.

### Effective cost

The FOCUS `EffectiveCost` of a line item: its amortized cost after discounts and credits, including its share of upfront commitment purchases. Our reports use effective cost, because it stays comparable over time.

### Billed cost

The FOCUS `BilledCost` of a line item: the amount invoiced for it. A commitment purchase shows up in billed cost when it is invoiced, not spread over the usage it covers, so billed cost is less suited to trends than effective cost.

### List cost

The FOCUS `ListCost` of a line item: its cost at public list prices, before negotiated discounts. The difference between list cost and effective cost shows what discounts are worth.

### Committed use discount (CUD)

A Google Cloud discount in exchange for committing to a level of spend or resource usage, for one or three years. AWS offers comparable reserved instances and savings plans. FOCUS calls all of these commitment discounts.

### Engineering Data Warehouse

The BigQuery data warehouse owned by Production Engineering. It holds the cloud billing data (`gitlab-infra-data.cloud_cost`) and the models built on it, which feed the CCU team's reports.

## Allocating cost

### Cost allocation

Distributing cloud spend across cost buckets and services, with classification rules applied to billing line items. Cost allocation answers "what does this bucket or service cost?" and, through the service catalog, "which team owns this cost?"

### Classification rule

A rule that assigns a billing line item to a cost bucket, for example by its `gl_service` label, its cloud service, or its SKU. The rules apply in precedence order, and the first match wins.

### Cost bucket

The category a classification rule assigns a line item to, for example `service_catalog`, `networking`, or `gke_cluster`.

### `gl_service` label

The resource or project label that names a service in the [service catalog](#service-catalog). Inside the `service_catalog` cost bucket, it splits cost per service. See [Labeling Strategy](labeling-strategy.md).

### Label compliance

Whether a line item carries the labels that our labeling strategy requires, or falls into one of the buckets that need no label, such as networking or support. See [compliance with the labeling strategy](labeling-strategy.md#compliance-with-this-strategy).

### Service catalog

The list of GitLab.com services, their owners, and their teams, maintained in the [runbooks repository](https://gitlab.com/gitlab-com/runbooks/-/blob/master/services/service-catalog.yml) and shown in Backstage - The Engineering Portal.

### Unallocated cost

Cost that no classification rule matched. It never reaches a cost bucket, a service, or an attribution model.

## Attributing cost

### Cost attribution

Carrying cost from a cost boundary to a reporting dimension, today product feature categories, with an attribution model. Cost attribution answers "what does a GitLab feature cost to run?" See the [cloud cost attribution design document](/handbook/engineering/architecture/design-documents/cloud_cost_attribution/).

### Cost boundary

The set of line items a classification rule draws around: a cost bucket, or inside the `service_catalog` bucket, one service. It is the unit an attribution model starts from.

### Reporting dimension

A way of breaking down total cloud cost that stakeholders at GitLab need for insights, for example by service, by owner, by feature, or by customer.

### Attribution model

How a service's cost is split across feature categories. The service owner declares one model per service in the metrics catalog:

- **Direct**: the service serves exactly one feature category.
- **Proportional**: shares follow a usage metric that carries a `feature_category` label.
- **Weighted**: fixed shares per feature category, agreed by the service owner, where no usage metric captures the split.
- **None**: the service owner decided that no model applies, and says why.

### Unattributed cost

Cost inside a cost boundary that no attribution model accounts for: the boundary has no model (as with whole-bucket boundaries such as `networking`), or its model covers only part of the usage. It is reported as its own total, not spread across feature categories.

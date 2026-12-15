---
title: "Co-Create Program Success Metrics"
description: "KPIs and OKR update process for the Co-Create Program"
---

## Overview

This page lists the KPIs we use to measure success in the Co-Create Program, and how we update them.

## KPIs

The Co-Create KPIs are tracked under [FY27 - Co-Create with the speed of imagination](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/44):

1. [Customer Growth - expansion pipeline](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/35)
1. [Product Growth - valuable contributions](https://gitlab.com/groups/gitlab-org/developer-relations/contributor-success/-/work_items/36)

## OKR Update Process

The Co-Create program tracks quarterly OKRs that require regular updates. This process allows any PM to generate reports without deep program familiarity.

### Data Location

OKR data is maintained in the [Co-Create Metrics Spreadsheet](https://docs.google.com/spreadsheets/d/1JqhcR2PSpKG3lQRU3Y8llo0K71aWWTrJNFjsjzGQiM4/edit?gid=1447987221#gid=1447987221). This data is updated via an automated pipeline.

### Running the Update Pipeline

1. Navigate to [DevRel Engineering Toolbox Pipelines](https://gitlab.com/gitlab-org/developer-relations/contributor-success/toolbox/-/pipelines/new)
1. Click "Run pipeline"
1. Add the following variables:
   - `CO_CREATE_TRACKER = 1`
   - `PERIOD_START_DATE = YYYY-MM-DD` (start of the quarter)
   - `PERIOD_END_DATE = YYYY-MM-DD` (end of the current week or end of quarter)
   - `DRY_RUN = 0`
   - `CI_PIPELINE_SOURCE = schedule`
   - `CO_CREATE_REPORT_SHEET_ID = 1JqhcR2PSpKG3lQRU3Y8llo0K71aWWTrJNFjsjzGQiM4`
1. Click "Run pipeline" and wait for completion (typically a few minutes)
1. Monitor status until it shows "job succeeded" or "job failed"

### Troubleshooting Pipeline Failures

1. Access the "Jobs" tab of the pipeline
1. Open the failed job to review error details
1. Address issues and re-run pipeline

### Using the Results

1. Open or refresh the [Co-Create results file](https://docs.google.com/spreadsheets/d/1JqhcR2PSpKG3lQRU3Y8llo0K71aWWTrJNFjsjzGQiM4)
1. Navigate to the "Calculator" tab
1. Update the Source sheet field with the dates used in your pipeline (corresponds to sheet name)
1. Use the calculated results to update:
   - Quarterly OKR progress
   - End of Week reports

### Update Frequency

Run this pipeline weekly during the quarter or as needed for reporting. Note: Automatic scheduling is pending implementation; currently requires manual execution.

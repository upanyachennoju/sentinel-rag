---
title: Threat Research Group
description: "The Threat Research group is GitLab's security research lab. It researches emerging threats, enriches the GitLab Advisory Database, and builds detection for software supply chain attacks."
---

The Threat Research group is part of the [Security Factory stage](/handbook/engineering/development/sec/security-factory/). It was named Vulnerability Research before the FY27 Sec reorg; the `group::vulnerability research` label became `group::threat research`.

## Mission

We research security threats as they emerge and turn what we learn into protection for GitLab customers. We maintain the [GitLab Advisory Database](https://gitlab.com/gitlab-org/security-products/gemnasium-db), which powers Dependency Scanning and Container Scanning, we build detection for malicious packages and other supply chain attacks, we do original vulnerability research, and we publish what we find on the [Security Labs blog](https://about.gitlab.com/blog/categories/security-labs/).

## What we do

We work in three connected areas:

- **Explore.** Time-boxed research into emerging attack surfaces, today mainly AI coding agents, agent plugins and MCP servers, and package ecosystems. Explore finds the data gaps that Enrich closes and the threat surfaces that Detect monitors.
- **Enrich.** Improve the accuracy and coverage of the advisory data behind GitLab's scanners: the GitLab Advisory Database (GLAD) for vulnerabilities and the GitLab Advisory Database for Malware (GLAM) for malicious packages, including new upstream sources and validation workflows.
- **Detect.** Run detection systems at scale on top of our supply chain intelligence platform: continuous monitoring of package registries for malicious code, with findings published as advisories.

Original vulnerability research runs across all three, and the team acts as security domain experts for other groups in the Sec section when a product decision needs a threat model checked.

### What moved elsewhere after the reorg

- SAST rules, benchmarking and false positive or false negative triage: [Code Security](/handbook/engineering/development/sec/security-factory/code-security/).
- Security of GitLab itself: the [Security department](/handbook/security/).
- CVE Numbering Authority duties remain with us for now; see [CNA processes](cna.md).

## How we work

Research work is organized as **experiments**: an epic time-boxed to one to three months, with horizons (concrete end states) and a written decision at each one: continue, pivot, or stop. An experiment ends with one or more outcomes: no result, which is a valid outcome, a publication, a product capability, or an open source release.

Tracking conventions:

- `group::threat research` on every issue and epic the team owns, across `gitlab-org`.
- `threat research::initiative::product` for work aligned with a product group, `threat research::initiative::independent` for independent research.
- Work done inside another group's program (for example advisory ingestion for Composition Analysis) is a child epic under that group's epic, so both teams see it.

Inside the team we have a weekly sync on Tuesdays at 10:00 Europe/Amsterdam time and work together live when needed. With other teams we work async in [#sec-threat-research](https://gitlab.slack.com/archives/CSELDERRN) and on the epics.

We run PoCs and experiments with coding agents (GitLab Duo and Claude Code). We create detections and find malicious packages with our own agentic workflows, and find vulnerabilities with agentic harnesses we build in house.

## Working with us

- Questions and requests: [#sec-threat-research](https://gitlab.slack.com/archives/CSELDERRN) on Slack.
- Advisory data problems (missing or wrong advisories, CVSS, false positives) and support escalations: open a [Request for Help](https://gitlab.com/gitlab-com/request-for-help/-/issues/new?issuable_template=SupportRequestTemplate-Threat-Research) using the Threat Research template, which applies the right labels and assignee.
- CVE requests: see [CNA processes](cna.md).
- Security review of a product design from a threat perspective: ask in the Slack channel; we triage these alongside experiments.

## Threat Research Team

{{< team-by-manager-slug "dabeles" >}}

## Common links

- GitLab group: [gitlab-org/secure/vulnerability-research](https://gitlab.com/gitlab-org/secure/vulnerability-research) (moving to [gitlab-org/sec/security-factory/threat-research](https://gitlab.com/gitlab-org/sec/security-factory/threat-research))
- GitLab Advisory Database: [gemnasium-db](https://gitlab.com/gitlab-org/security-products/gemnasium-db), public site [advisories.gitlab.com](https://advisories.gitlab.com)
- Security Labs blog: [about.gitlab.com/blog/categories/security-labs](https://about.gitlab.com/blog/categories/security-labs/)
- Job family: [Vulnerability Research Engineer](/job-description-library/engineering/vulnerability-research-engineer/)

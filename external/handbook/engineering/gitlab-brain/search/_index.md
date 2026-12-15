---
title: "Search & Retrieval"
description: "How GitLab finds things: search across every content type, and the indexes underneath."
---

## Scope

Search & Retrieval is a stage in the [GitLab Brain](/handbook/engineering/gitlab-brain/) section. How GitLab finds things is owned here: search across every content type (code, issues, merge requests, epics, comments, commits, wikis, users, and projects) and the indexes underneath.

## Groups

The stage has two groups.

### Search Experience

This group owns what callers see when they search GitLab: the search experience across every content type, the retrieval APIs that people and agents call under their own permissions, and ranking. Ranking sits here on purpose. Relevance is an experience outcome, so the group accountable for quality holds the lever. When a ranking change has to land in engine code, this group specifies it and Search Infrastructure reviews it. Index internals stay with that group.

### Search Infrastructure

This group runs every search index at GitLab: Zoekt behind [Exact Code Search](https://docs.gitlab.com/user/search/exact_code_search/), Elasticsearch behind [Advanced Search](https://docs.gitlab.com/user/search/advanced_search/), and the indexing pipelines that keep both fresh. It is a complicated-subsystem group: deep expertise, narrow surface. The group answers for SLOs, freshness, capacity, cost, and upgrades. The experience and ranking on top belong to Search Experience.

## Team

| Role | Team member |
|---|---|
| Engineering Manager (acting) | {{< member-by-gitlab "johnmason" >}} |

Team members, day-to-day processes and ways of working are on the [Global Search Group](/handbook/engineering/ai/search/) page.

## Working with us

- [#g_global_search](https://gitlab.slack.com/app_redirect?channel=g_global_search) Slack channel (internal)

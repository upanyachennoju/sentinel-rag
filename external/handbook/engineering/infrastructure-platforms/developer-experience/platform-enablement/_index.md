---
title: "Developer Experience: Platform Enablement"
description: "Platform Enablement helps every team know their service will work in production before it gets there. It is the umbrella for Deployment Interfaces, Deployment Environments and Performance Enablement."
---

## Overview

Platform Enablement brings together three teams that sit between the people building GitLab services and the environments those services run in. Every team shipping a service has the same question: will this work in production? Each of our teams answers one part of it.

## Functional Teams

The Platform Enablement team is divided into three functional teams:

- [Deployment Interfaces](deployment-interfaces.md): will it deploy to every environment GitLab runs in? Deployment Interfaces owns Fairway, which turns a short service manifest into a Helm chart that deploys everywhere.
- [Deployment Environments](deployment-environments.md): does it work against real infrastructure, not just my laptop? Deployment Environments owns Hangar, on-demand production-like environments for engineers and agents.
- [Performance Enablement](performance-enablement.md): will it hold up under real load? Performance Enablement owns the tools teams use to find out.

## Mission

Help every team know their service will work in production before it gets there, and let them find that out themselves.

## Vision

Before a service reaches staging, its team already knows three things: it deploys to every environment GitLab runs in, it works against real infrastructure, and it holds up under load. They got there on their own, using Fairway, Hangar and our performance tooling, without waiting on us. Engineers and agents use the same path.

This is the [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/) platform contract with evidence attached: teams declare what they need, operators decide how to provide it, and we make it easy to prove it works.

## Team members

The following people are members of the team:

{{< team-by-manager-slug manager="mkomor1" team="(Deployment Environments|Deployment Interfaces|Performance Enablement)(.*)" >}}

## Working with us

| What | Links |
|------|-------|
| **Slack** | [`#g_platform-enablement`](https://gitlab.enterprise.slack.com/archives/C0BPRFV6WNA) |

Each functional team also has its own Slack channel and issue tracker, listed on its page.

## How we work

Each quarter's work rolls up to the [Platform Enablement quarterly epic](https://gitlab.com/groups/gitlab-org/quality/-/epics/468).

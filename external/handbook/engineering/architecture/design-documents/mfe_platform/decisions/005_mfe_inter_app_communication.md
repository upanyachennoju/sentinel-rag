---
title: "MFE Platform ADR 005: MFE inter-app communication"
description: "Defers a communication channel between MFE applications until a team needs one."
creation-date: "2026-11-04"
authors: ["@fredericcaplette"]
toc_hide: true
---

## Context

MFE applications will eventually need to communicate with each other. The initial release
of the UI platform focuses on communication between the shell and MFE applications, and on
the infrastructure that serves them.

## Decision

We defer building a communication channel between MFE applications. It is out of scope for
the initial UI platform deliverables.

## Consequences

- MFE applications communicate only with the shell.
- Teams must not add their own inter-MFE channel or shared state management solution.
  Raise the need in the `#g-ui_platform` Slack channel first, and we revisit this decision.

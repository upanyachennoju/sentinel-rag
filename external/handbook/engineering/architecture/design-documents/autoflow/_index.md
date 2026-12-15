---
title: "AutoFlow - workflows for automation"
status: ongoing
creation-date: "2024-02-16"
authors: [ "@ash2k", "@ntepluhina", "@timofurrer" ]
coach: "@grzesiek"
approvers: [ "@nagyv-gitlab", "@nmezzopera" ]
dris: [ "@nicolewilliams", "@sgonugunta1" ]
owning-stage: "~section::primitives"
participating-stages: []
toc_hide: true
---

{{< engineering/design-document-header >}}

GitLab AutoFlow allows users to encode workflows of interactions between DevSecOps domain objects and external systems.

This design doc is available in the [AutoFlow design-doc project](https://gitlab.com/gitlab-org/architecture/autoflow/design-doc).

## Status

AutoFlow is a GitLab Platform primitive: the durable workflow engine that other services build on. A workflow can be started directly or by a trigger.

The design was proposed in 2024. Implementation is now ongoing: the AutoFlow service is in early access for GitLab teams.

## Who

<!-- vale gitlab.Spelling = NO -->

| Who               | Role                   |
|-------------------|------------------------|
| Sandeep Gonugunta | Sr. Director of Engineering, Primitives |
| Nicole Williams   | Engineering DRI, Workflow Engine |
| Mikhail Mazurskiy | Senior Staff Engineer         |
| Timo Furrer       | Staff Engineer        |

<!-- vale gitlab.Spelling = YES -->

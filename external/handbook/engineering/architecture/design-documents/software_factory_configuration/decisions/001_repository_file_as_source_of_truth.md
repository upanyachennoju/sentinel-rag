---
title: 'Software Factory ADR 001: Factory configuration is a repository file published to the AI Catalog'
toc_hide: true
---

## Status

Accepted.

## Context

A project needs to configure how its factory runs: which flow runs in each
Stage, where the Checkpoints are, and which Exit checks apply. There are three
places that configuration could live:

1. **A file in the repository only.** The runtime reads the file directly.
1. **The database only,** as a new type of AI Catalog item edited in the UI.
1. **A file in the repository, published to the AI Catalog.** The file is the
   source of truth, and the runtime reads a catalog item and its version.

There is precedent for the first two. Other Duo configuration already lives in
the repository, for example `.gitlab/duo/agent-config.yml`, and the project
settings UI creates that file by opening a merge request. Flows and agents in
the AI Catalog are stored in the database and edited in the UI.

## Decision

A factory's configuration is a YAML file in the repository of the project that
publishes it, and that file is the single source of truth. When it changes on
the default branch, it is validated and published to the AI Catalog as a new
version of the project's factory item. The factory runtime uses the published
version.

A factory is published once and enabled anywhere. The project that publishes it
holds the file. Projects that get their factory configuration from the AI
Catalog have no file. For example, one project can publish a shared factory
that every project in a group enables. A change to that factory is made once, in
the project that publishes it.

Publishing a factory and using one are separate. Holding the file means a
project publishes a factory. Whether a project uses a factory is a setting of
that project, and it uses one by enabling the catalog item. That is true of the
project that publishes the factory too: it does not use its own factory unless
it enables it. A factory for a group can be published from a project that does
not use it.

Any UI for configuring the factory writes to the file, by committing to it or
by opening a merge request. It does not write configuration to the database.

## Consequences

- Every configuration change is reviewed, approved, and audited like any other
  change to the repository that publishes the factory.
- Projects that get their factory configuration from the AI Catalog have no
  file, so a change to a factory never writes to the repositories of the
  projects that use it.
- The configuration is versioned alongside the code it governs.
- Changing configuration is slower than changing a setting.
- Validation is the gate before a version is published. An invalid file is not
  published, and the last published version keeps running. One set of rules
  runs before publishing, in the Factory Editor, and as a note on merge
  requests that change the file, so authors see the same errors everywhere.
- The file is not validated when it is pushed. It does not need to be, because
  an invalid file never becomes a published version.
- A factory is shared, versioned, and enabled through the AI Catalog, in the
  same way as every other catalog item, including seeing which version is live
  and updating to a new version. This document does not define those
  behaviours.
- A project that uses a factory can move back to an earlier published version,
  in the same way as for any catalog item. To fix a factory for everyone, the
  project that publishes it reverts the file, which publishes a new version.
  Versions come only from the file, so a factory's versions are not restored in
  the catalog.
- Everything the AI Catalog shows about a factory, such as its name,
  description, and visibility, comes from the file. See
  [ADR 003](003_iteration_1_schema.md).
- A project that enables a factory gets it as it is published. Changing part of
  it means publishing a separate factory. See [ADR 007](007_two_layers.md).
- Sharing a factory across top-level groups is not in Iteration 1. Statuses are
  defined for each top-level group, and validation runs in the project that
  publishes the factory. A project in another top-level group might not have
  the Statuses that the factory uses. This is another reason that mapping Stages
  to Statuses is a stopgap. See
  [ADR 006](006_iteration_1_tracks_the_stage_with_status.md). Iteration 1 is only
  used in one top-level group, so it does not need to solve this.
- Publishing is a component to build and maintain, and a rejected file needs
  clear feedback. In Iteration 1, errors are shown in the Factory Editor and as
  a note on the merge request. Showing them anywhere else, or notifying the
  owners of a factory, is an open question.

## Alternatives

**A file in the repository only.** Simplest to start with, and gives review and
history for free. The runtime reads the file on every event or caches it, a
broken file affects running work straight away, factories cannot be shared, and
configuration is hard to query across projects.

**The database only, as an AI Catalog item.** Reuses everything the catalog
offers, is validated on save, and is easy to query. Changes are not reviewed or
versioned with the code unless we build that, and they apply immediately.

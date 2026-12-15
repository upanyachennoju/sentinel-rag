---
title: 'Software Factory ADR 007: The configuration has two layers'
toc_hide: true
---

## Status

Accepted.

## Context

A factory needs two kinds of information:

- What a factory chooses: its Status names, which Stages run, which flow each
  Stage runs, and its review settings.
- How every factory works: which triggers exist, their filter rules, where each
  flow sends work when it finishes, and what must be enabled in a project for a
  factory to run.

The second kind is the same for every factory. If each factory's file holds it,
every change to how factories work means every file changes. If the file only
describes Stages, the rules that make the factory work have nowhere to go, and
Sync has to hard-code them.

## Decision

The configuration has two layers.

**The project configuration** is the `.gitlab-dap-factory.yml` of the project
that publishes a factory. It holds what that factory chooses, and is what the
Factory Editor edits:

- the schema version
- the factory name
- the Status of each Stage
- which Stages are enabled, which are manual, and which have a Checkpoint
- the flow of each Stage, where the factory uses one other than the default
- the settings of individual Stages, such as the review settings, and the
  Status that approves a held Workplan
- metadata for each Stage, which only that Stage's flow reads

**The factory definition** says how every factory works, and is the same for
every factory:

- the triggers of each Stage, their events, and their filter rules
- the default flow of each Stage
- where each Stage sends work when its flow finishes
- the entry work item types
- the settings and access the factory needs in a project, which setup checks
  before it creates anything

The factory definition refers to the project's values, such as Status names,
through a fixed list of placeholders. See
[ADR 009](009_factory_definition_format.md).

Sync builds a project's triggers from the factory definition and the
configuration of the factory the project enables.

The product owns both layers. See [ADR 002](002_product_owns_the_factory.md).

### A third layer, later

In Iteration 1, a project that enables a factory gets it as it is published. To
change any part of it, such as turning a Stage off while a team adopts the
factory, or using a different flow for one Stage, the project publishes its own
factory. Publishing a separate factory is the only way to change part of a
shared one.

Making factories extensible, so that a project can override parts of a shared
factory without publishing its own, is future work. It would add a third layer:
the settings of one project that uses a shared factory.

Which filter rules a trigger uses is part of the factory definition in
Iteration 1. Letting a factory choose them is future work.

## Consequences

- A factory's file stays small, and does not change when the factory definition
  changes.
- A factory can choose something in its file that the factory definition does
  not support, such as disabling a Stage that another Stage sends work to. The
  validator rejects it, but the Factory Editor still offers it. In the end state,
  the factory definition should say which project choices it supports, so the
  Factory Editor only offers valid ones.
- The project configuration describes Stages. The factory definition turns them
  into triggers, so every rule the factory needs can be expressed without
  adding it to each factory's file.
- A change to the factory definition has to reach projects that are already
  set up. See [ADR 008](008_definition_changes_reach_projects.md).
- The schema in [ADR 003](003_iteration_1_schema.md) covers the project
  configuration only.

## Alternatives

**One layer, with triggers in each factory's file.** Everything the factory
does is visible in the file. Every factory carries a copy of how factories
work, which goes out of date when that changes.

**Each Stage declared as its own triggers, with a prompt for each, and the state
it leaves work in.** For example, Build declares the events that start it, the
flow and prompt it runs, and the state work is in when it finishes, rather than
the Stage it hands work to. Stages are not linked to each other, so disabling one
leaves the work for a human, or for whatever expects that state. Hybrid
factories, where some work is automated and some is not, are easier to express,
and Sync translates less. Each factory's file becomes much larger, carries the
rules that every factory shares, and behaviour moves into prompts that the
product cannot validate. Open for the end state.

**One layer, with only Stages in the file, and the rules hard-coded in Sync.**
The file stays simple. The rules are not visible or reviewable as configuration,
and each new rule is a code change to Sync.

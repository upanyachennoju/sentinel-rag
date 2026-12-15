---
title: "GitLab Omnibus-Adjacent Kubernetes ADR 008: Omnibus does not manage data stores for advanced components"
description: "Decision that Omnibus does not provision or configure PostgreSQL, Redis, or other data stores for advanced components, and that advanced components should use external data stores."
owning-stage: "~devops::gitlab delivery"
toc_hide: true
---

This ADR supersedes
[ADR-006: No automated database preparation for OAK components](006_no_automated_database_preparation.md)
and the PostgreSQL and Redis guidance in the "Data storage considerations" section of
[ADR-004: Multi-node Omnibus support in OAK](004_multi_node_omnibus_support.md).

## Context

Advanced components, such as OpenBao and Artifact Central, need their own data stores. Most
need PostgreSQL, and some also need Redis. Some also need access to GitLab's own data, such as
Gitaly repositories. This ADR treats that access separately (see [Decision](#decision)).

ADR-006 decided that Omnibus doesn't provision a database automatically when a component is
enabled, but it kept `postgresql['component_databases']` as the way for operators to create the
component's role, database, and extensions on the Omnibus-managed PostgreSQL. ADR-004 described
how advanced components reach the Omnibus-managed PostgreSQL, Redis, and Gitaly over the network.

Since then:

- ADR-007 ([proposed in handbook!21809](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/21809)) limits OAK to Kubernetes clusters that run outside the Omnibus hosts. A
  component that uses an Omnibus-managed data store always reaches it across hosts.
- Exposing the bundled data stores to a cluster has proven harder than standard network
  configuration. Work in
  [omnibus-gitlab!9696](https://gitlab.com/gitlab-org/omnibus-gitlab/-/merge_requests/9696)
  found that `pg_hba.conf` usually has to allow the cluster's node addresses, not the pod CIDR,
  because many CNIs masquerade pod traffic. It also found that the `listen_addresses` change only
  takes effect after a PostgreSQL restart, and that enabling TCP and a password on a single-node
  Redis breaks the Rails connection unless other settings change with it.
- The evaluation of OpenBao on OAK in
  [gitlab#617038](https://gitlab.com/gitlab-org/gitlab/-/work_items/617038) left open whether a
  Kubernetes-hosted component should depend on the Omnibus-managed PostgreSQL at all. The
  recommendation there was that it should not.

A component that stores its data in an Omnibus-managed data store is coupled to the Omnibus
deployment in ways that neither side controls:

- **Availability and failover.** The component goes down with the Omnibus database node, and
  failover behavior depends on Omnibus topology (Patroni, PgBouncer) that the component's
  owners don't operate.
- **Isolation.** Omnibus Redis has a single shared password, and `gitlab.rb` has no setting for
  Redis ACL users, so a component can read or flush GitLab's sessions and Sidekiq queues.
  Opening PostgreSQL with `md5_auth_cidr_addresses` allows password logins to every role and
  database from the cluster's address range. The
  [Artifact Central proof of concept (internal link)](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/10143#why-ac-doesnt-use-omnibus-postgresql-or-redis)
  found these issues.
- **Upgrades.** PostgreSQL major-version upgrades with `gitlab-ctl pg-upgrade`, and Redis
  upgrades, are planned around GitLab's needs. Every component on the same server has to be
  compatible and has to accept the same downtime.
- **Backup and restore.** GitLab backup tooling covers GitLab's own databases. Component
  databases need their own backup, restore, and disaster recovery procedures either way.
- **Geo.** It's not safe to assume a component database should be replicated to secondary
  sites, or that the component supports read-only replicas.
- **Capacity.** Reference architectures size PostgreSQL and Redis for GitLab. Component load,
  connection counts, and storage add to that sizing in ways each component must document.
- **Support boundaries.** When the database is shared, it's unclear who owns a performance or
  availability problem.
- **Migration path.** OAK is a bridge to cloud-native GitLab, where production deployments
  already use external PostgreSQL and Redis. Component data that lives in the Omnibus database
  has to be migrated out first.

## Decision

1. **Omnibus does not provision or configure data stores for advanced components.** This covers:
   - Running PostgreSQL, Redis, or other data store servers for a component.
   - Creating database objects for a component, such as roles, databases, schemas, extensions,
     or PgBouncer pools.
   - Exposing Omnibus-managed PostgreSQL or Redis to a Kubernetes cluster network for a
     component.
1. **Advanced components should use external data stores**, such as a managed cloud service or a
   self-managed server that is not part of the Omnibus deployment, sized and operated for the
   component.
1. **Using an Omnibus-managed data store is possible, but not recommended.** Nothing prevents an
   operator from pointing a component at the Omnibus-managed PostgreSQL or Redis by using the
   existing settings (for example, `postgresql['listen_address']`,
   `postgresql['md5_auth_cidr_addresses']`, and the Redis `bind`, `port`, and `password`
   settings). GitLab does not test or document this setup for advanced components, and Omnibus
   does not automate it. Support for this setup is best effort. See [Context](#context) for the
   risks.

This decision applies to advanced components that run outside the Omnibus hosts. It does not
change how Omnibus manages data stores for the services it ships. `postgresql['component_databases']`
stays as an internal mechanism for those services, for example a future foundational component
whose database the Omnibus-managed PostgreSQL has to host. It is not a user-facing way to create
databases for advanced components.

This decision covers components that store their own data. It does not cover components that
need read access to GitLab's own data at the source, such as Orbit replicating the GitLab
database, or Zoekt reaching Gitaly
([Configure Gitaly for an external Zoekt server](https://docs.gitlab.com/integration/zoekt/#configure-gitaly-for-an-external-zoekt-server)).
Those components enable that access with existing settings and document it, including
safeguards that protect GitLab's data stores, such as a cap on retained WAL and monitoring for
replication slots. Omnibus does not add OAK-specific automation for this case either.

## Consequences

- Component documentation describes an external data store as the supported setup, and lists
  the data store requirements (engine and version, extensions, sizing, connection counts, and
  TLS).
- Component documentation does not include `postgresql['component_databases']` entries for
  advanced components. ADR-006's requirement to document a copy-pasteable entry for each
  component no longer applies.
- Omnibus does not add OAK-specific automation that exposes Omnibus-managed PostgreSQL or Redis
  to a cluster network.
- Customers with a single-node Omnibus installation need an additional data store before they
  can run an advanced component. This adds cost for small installations and should be reflected
  in component sizing guidance.
- Provisioning and operating component data stores moves to tools built for it, rather than to
  the customer alone:
  - Managed services, for example Amazon RDS, Cloud SQL, Azure Database, ElastiCache, or
    Memorystore.
  - In-cluster operators, such as CloudNativePG.
  - Crete, which bundles a CloudNativePG-managed PostgreSQL for components
    ([Crete ADR-0016 (internal link)](https://gitlab.com/gitlab-org/crete/-/blob/main/docs/adr/0016-crete-facilitates-oak-transition.md),
    proposed).
  - The GitLab Operator and Bridge
    ([gitlab-operator#2308](https://gitlab.com/gitlab-org/cloud-native/gitlab-operator/-/work_items/2308)).

  Automation that reduces this friction belongs in those tools, not in Omnibus.
- Existing installations that host a component database on the Omnibus-managed PostgreSQL must
  move it to an external data store, at the latest by the release that removes the `oak`
  settings under ADR-007. Each component documents how. For OpenBao, the steps are proposed in
  [gitlab!266750](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/266750), under
  "Migrate from a colocated cluster".
- Traffic between the component and its data store must be encrypted, as for any traffic that
  crosses hosts.

## Alternatives considered

- **Keep ADR-006 as is**, with `postgresql['component_databases']` as the recommended way to
  host component databases. Rejected because of the coupling described in [Context](#context),
  which becomes worse when every component runs on separate infrastructure.
- **Automate network exposure of the bundled PostgreSQL and Redis**, as proposed in
  [omnibus-gitlab!9696](https://gitlab.com/gitlab-org/omnibus-gitlab/-/merge_requests/9696),
  which was closed without merging. Rejected because it makes a non-recommended topology
  easier to adopt. Operators who choose it can already expose these services on an internal
  interface with existing settings (see Decision 3).

## References

1. [omnibus-gitlab#10150: Reduce OAK scope](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/10150)
1. [gitlab#617038: Evaluate Secrets Manager on OAK](https://gitlab.com/gitlab-org/gitlab/-/work_items/617038)
1. [omnibus-gitlab#9997: Define design strategy for database preparation for OAK](https://gitlab.com/gitlab-org/omnibus-gitlab/-/work_items/9997)
1. [ADR-004: Multi-node Omnibus support in OAK](004_multi_node_omnibus_support.md)
1. [ADR-006: No automated database preparation for OAK components](006_no_automated_database_preparation.md)

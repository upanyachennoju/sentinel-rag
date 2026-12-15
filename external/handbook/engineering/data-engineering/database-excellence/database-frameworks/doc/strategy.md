---
title: Database Strategy
---

## Database Strategy: Guidance for proposed database changes

GitLab is offered as a [Single Application](/handbook/product/categories/gitlab-the-product/single-application/). The GitLab Rails monolith keeps its data in a [Single data-store](/handbook/product/categories/gitlab-the-product/single-application/#single-data-store). [All new features are built as modular services](/handbook/engineering/development/principles/#build-new-features-as-modular-services), and each modular service owns its data, as described in the [Database architecture guidelines](/handbook/engineering/architecture/guidelines/database/). This handbook entry is meant as guidance for when you encounter a situation where you are considering changes or additions to the data-store architecture of the monolith. For information on tooling, migrations, debugging and best practices please read the [Database guides](https://docs.gitlab.com/ee/development/#database-guides) section in [GitLab Docs](https://docs.gitlab.com/).

### Requirement

Database changes follow [risk-based review](/handbook/engineering/workflow/code-review/#risk-based-review). Database schema changes and migrations are high risk, so they need a second, independent human reviewer, in addition to the [database review](https://docs.gitlab.com/ee/development/database_review.html#database-review-guidelines). Start the database review early in development, not only before deployment.

### PostgreSQL

The GitLab web app uses [PostgreSQL](https://docs.gitlab.com/ee/development/architecture.html#postgresql) for our persistent database information. For the supported versions, see the [PostgreSQL requirements](https://docs.gitlab.com/ee/install/requirements.html#postgresql-requirements).

#### When to consider another data-store

Over time there have been proposals to use different types of data-stores (for example, NoSQL). For persistent data in the monolith, PostgreSQL remains the data-store. The [Database Architecture](/handbook/engineering/data-engineering/database-excellence/database-architecture/) team provides [decision frameworks](https://docs.gitlab.com/development/database/datastore_guidance/) for choosing a data-store across PostgreSQL, Redis, OpenSearch, ClickHouse, and Object Storage, including for modular services. See also the [Database architecture guidelines](/handbook/engineering/architecture/guidelines/database/).

#### Single Data-store

We are intentionally requiring that the data for the GitLab Rails monolith lives in a single data-store, in this case that means a single database. The term "database" can be taken many different ways. Here is how we are using the following terms:

- [database](https://www.postgresql.org/docs/11/manage-ag-overview.html) - A database is a named collection of SQL objects ("database objects"). Generally, every database object (tables, functions, etc.) belongs to one and only one database.
- [database cluster](https://www.postgresql.org/docs/8.1/creating-cluster.html) -  A database cluster is a collection of databases that is managed by a single instance of a running database server.
- [schema](https://www.postgresql.org/docs/8.1/ddl-schemas.html) - A database contains one or more named schemas, which in turn contain tables. Schemas also contain other kinds of named objects, including data types, functions, and operators. The same object name can be used in different schemas without conflict; for example, both schema1 and myschema may contain tables named mytable. Unlike databases, schemas are not rigidly separated: a user may access objects in any of the schemas in the database he is connected to, if he has privileges to do so.

##### Why a single database?

- Our company strategy is built around the [advantages of a single application](/handbook/product/categories/gitlab-the-product/single-application/).
  - Sid describes the importance of our single database strategy and theFlywheel with two turbos in [this video](https://youtu.be/TGulb4sGJ9g?t=877).
- Our current efforts around database scalability are focusing on database sharding as a solution.

##### The trouble with microservices

[All new features are built as modular services](/handbook/engineering/development/principles/#build-new-features-as-modular-services) on [Theseus](/handbook/engineering/architecture/design-documents/theseus_platform_vision/). The cautions below apply to moving existing functionality out of the GitLab application to solve a scaling or performance problem. That work goes through the [Rails Monolith Decomposition](/handbook/engineering/architecture/design-documents/modular_monolith/): existing code is modularized in place first, and extracted into a separate service when there is a data-driven reason to do so.

Often, moving to a separate service or microservice is seen as a solution to a scaling or performance problem within the GitLab application.  However, moving to a microservice based solution may simply be defering the problem while creating a more complex architecture.  The articles and quotes below discuss real world examples of the struggles with microservices.

- [To Microservices and Back Again - Why Segment Went Back to a Monolith](https://www.infoq.com/news/2020/04/microservices-back-again/)

>"If microservices are implemented incorrectly or used as a band-aid without addressing some of the root flaws in your system, you'll be unable to do new product development because you're drowning in the complexity."

- [Bad Reasons For Microservices](https://www.youtube.com/watch?v=V9tQXugskR8)

>Maintaining a bunch of loose microservices is not easier than maintaining a monolith. There might be an argument for moving from a distributed monolith to microservices, provided that the organizational problems that led to a distributed monolith have been addressed. A shift to microservices is likely to make things worse before it makes them better. If things are already bad, that's going to make life difficult.

### Process for proposing a separate database

The process for proposing a separate database has moved to the [required approvals](/handbook/engineering/development/required-approvals/) section of our handbook.

---
title: "Publishing a modular feature's OpenAPI specification"
description: "Steps for a modular feature team to publish its OpenAPI 3.1 specification in the public API reference, and to keep internal operations and documents out of it."
toc_hide: true
---

## Overview

This page lists the steps to put a modular feature's OpenAPI specification in the public API reference at `https://api.gitlab.com/rest/`.
The rules are in [ADR 008](/handbook/engineering/architecture/design-documents/theseus_platform_vision/decisions/008_openapi_specification_for_modular_http_apis/).

Out of scope:

- The lint ruleset. See the [ruleset documentation](https://gitlab.com/gitlab-com/gl-infra/common-ci-tasks/-/blob/main/openapi-ruleset.md).
- Breaking-change detection. See [epic 432](https://gitlab.com/groups/gitlab-org/quality/-/work_items/432).
- Contract testing. See [epic 434](https://gitlab.com/groups/gitlab-org/quality/-/work_items/434).

## Before you start

To list a document as public, its repository must be public.
The public reference commits every listed document to the public `gitlab-org/api-docs` repository.

You need two approvals from outside your team:

1. An API Platform code owner approves your change to `gitlab-org/api-docs` (step 5). A Maintainer merges it.
1. An infra-mgmt approver from `gitlab-com/gl-infra`, `gitlab-org/delivery` or `gitlab-org/production-engineering` approves your change to `gitlab-com/gl-infra/infra-mgmt` (step 6). Fleet Management owns the file.

| # | Step | File | Who acts |
|-|-|-|-|
| 1 | Write one document per assembly | `openapi/<assembly>-v1.yaml` | Team |
| 2 | Give the public document an absolute `servers` URL | the public document | Team |
| 3 | Add one `apis` entry per document | `openapi/redocly.yaml` | Team |
| 4 | Mark internal operations | `x-internal` on operations | Team |
| 5 | List each public document | api-docs `src/config/registrations.json` | Team opens the MR. An API Platform code owner approves. A Maintainer merges. |
| 6 | Create the trigger token | infra-mgmt `environments/gitlab-com/project_api_docs_trigger_tokens.tf` | Team opens the MR. An infra-mgmt approver approves. Atlantis applies. |
| 7 | Include `api-docs-refresh` | `.gitlab-ci.yml` | Team |
| 8 | Check the result | none | Team |

Do step 5 before step 7. An unlisted spec refreshes nothing.
Do step 6 before step 7. Without the token, the job fails on your default branch.
Until steps 6 and 7 are done, the daily api-docs refresh at 05:00 UTC picks up your changes within a day.

The worked example is Artifact Registry.
It is only an example. Its repository is `gitlab-org/ops/artifact-registry`.

## Step 1. Write one document per assembly

Each assembly with HTTP inbound endpoints has one document, at `openapi/<assembly>-v1.yaml` in your component repository.
`<assembly>` is the assembly's `name` in `bench.yaml`.
No document spans assemblies.
A component repository can hold several assemblies, so their documents share `openapi/`.
`bench scaffold` seeds the document from the routes in `bench.yaml`, and `bench build` writes it when it's missing.
Do not rename it. If you do, `bench build` writes a new `openapi/<assembly>-v1.yaml`.
You choose how you produce the rest of the document.

To add another API surface, such as an internal API, scaffold another assembly in the same component repository.
It gets its own document, and it deploys as its own service with its own listener.

## Step 2. Give the public document an absolute `servers` URL

An absolute URL makes "Try it" on `api.gitlab.com` call your service, not `api.gitlab.com`.
The host is a variable because self-managed installations run on their own domain.
The relative `/` entry keeps same-origin callers working.
This is the block from Artifact Registry's public document:

```yaml
# openapi/<assembly>-v1.yaml
servers:
  - url: https://{hostname}
    description: The Artifact Registry service.
    variables:
      hostname:
        default: artifact-registry.gitlab.com
        description: The Artifact Registry host serving this API.
  - url: /
    description: The artifact-registry service root.
```

## Step 3. Add an apis entry per document

`bench scaffold` creates `openapi/redocly.yaml`.
It extends the shared ruleset at a full release tag.
Add one `apis` entry for each document in `openapi/`, one for each assembly.
This is the file for a component with one assembly:

```yaml
# openapi/redocly.yaml
# The shared ruleset is a floor: add rules here, never switch off or weaken one.
# Docs: https://gitlab.com/gitlab-com/gl-infra/common-ci-tasks/-/blob/main/openapi-ruleset.md
extends:
  - https://gitlab.com/gitlab-com/gl-infra/common-ci-tasks/-/raw/v5.37.0/openapi-ruleset.yaml
apis:
  <assembly>@v1:
    root: <assembly>-v1.yaml
```

If you move the ruleset pin later, use a full release tag, never a minor tag.
See the [ruleset documentation](https://gitlab.com/gitlab-com/gl-infra/common-ci-tasks/-/blob/main/openapi-ruleset.md).
The lint CI component is not shipped yet.

## Step 4. Mark internal operations

Mark an internal operation with `x-internal: true` on the operation object:

```yaml
paths:
  /example:
    get:
      x-internal: true
      # ... rest of the operation
```

The API reference UI hides marked operations.
They stay in the published document, so they are still linted and still compared with `bench.yaml`.
To keep a whole internal API out of the reference, put it in its own assembly (step 1), and do not list that assembly's document (step 5).
See [Internal operations and documents](#internal-operations-and-documents).

## Step 5. List each public document

Open an MR in [`gitlab-org/api-docs`](https://gitlab.com/gitlab-org/api-docs) that adds an entry to `src/config/registrations.json`.
Add one entry for each public document.
Do not list an internal document, or a document your component keeps out of the reference.
An API Platform code owner approves each entry.
This is Artifact Registry's entry:

```json
  {
    "title": "GitLab Artifact Central API",
    "slug": "artifact-central",
    "file": "artifact_registry_v1.json",
    "published": true,
    "upstream": {
      "en": {
        "project": "gitlab-org/ops/artifact-registry",
        "path": "api/openapi/v1.yaml"
      }
    }
  }
```

It has no `ja` locale, so the Japanese reference serves it in English.

This is the generic form:

```json
  {
    "title": "<display name>",
    "slug": "<component name>",
    "file": "<service>_v1.json",
    "published": true,
    "upstream": {
      "en": {
        "project": "<project path>",
        "path": "openapi/<assembly>-v1.yaml"
      }
    }
  }
```

The fields:

1. `title` is the display name.
1. `slug` is a permanent URL. Use one path segment named after the component, never the protocol. Scalar prefixes every link hash with it, such as `#gitlab/tag/projects`. Changing it breaks every shared link.
1. `file` is the served filename, at `https://api.gitlab.com/rest/<file>`.
1. `published` is required on every entry. `true` renders the document. `false` fetches, lints and keeps it fresh but does not render it. `false` is not privacy. The document is still committed to the public repository and deployed to `/rest/<file>`.
1. `upstream` maps a locale to the document's location. `en` is required. `ja` is optional. `project` is the project path, and `path` is the document's path in it. Add `ref` after `path` only if your default branch is not `main`.

Keep the file's format. The api-docs tests reject anything else:

1. Entries are sorted by `slug`.
1. An entry uses only the keys shown, in that order. `default` is not allowed. Only the `gitlab` entry has it, and that entry is not in this file.
1. The file is indented with two spaces and ends with a newline.

The MR runs the `validate-registrations` job.
It fetches your document without credentials and runs the same lint check api-docs runs on every refresh.
It fails if your repository is not public, if the project or path is wrong, or if the document fails lint.
Because the fetch sends no credentials, a document in a private repository fails here instead of being published.

## Step 6. Create the trigger token

Open an MR in [`gitlab-com/gl-infra/infra-mgmt`](https://gitlab.com/gitlab-com/gl-infra/infra-mgmt) that adds a token and a CI/CD variable to `environments/gitlab-com/project_api_docs_trigger_tokens.tf`.
There is one token for each consuming project.
One approval from the infra-mgmt `Infrastructure` rule is required. Fleet Management is the code owner. Atlantis applies the change after merge.
The token reaches your project as the masked, protected `API_DOCS_TRIGGER_TOKEN` variable.

This is Artifact Registry's pair:

```hcl
resource "gitlab_pipeline_trigger" "api-docs-trigger-artifact-registry" {
  project     = module.project_api_docs.id
  description = "Triggered by gitlab-org/ops/artifact-registry to refresh its OpenAPI spec (IaC managed)"
}

resource "gitlab_project_variable" "api-docs-trigger-artifact-registry" {
  project = 79865069 # gitlab-org/ops/artifact-registry, not managed in this environment

  key   = "API_DOCS_TRIGGER_TOKEN"
  value = gitlab_pipeline_trigger.api-docs-trigger-artifact-registry.token

  protected         = true
  masked            = true
  environment_scope = "*"
}
```

This is the generic copy:

```hcl
resource "gitlab_pipeline_trigger" "api-docs-trigger-<service>" {
  project     = module.project_api_docs.id
  description = "Triggered by <project path> to refresh its OpenAPI spec (IaC managed)"
}

resource "gitlab_project_variable" "api-docs-trigger-<service>" {
  project = <project ID> # <project path>, not managed in this environment

  key   = "API_DOCS_TRIGGER_TOKEN"
  value = gitlab_pipeline_trigger.api-docs-trigger-<service>.token

  protected         = true
  masked            = true
  environment_scope = "*"
}
```

## Step 7. Include `api-docs-refresh`

Add the [`api-docs-refresh` component](https://gitlab.com/gitlab-com/gl-infra/common-ci-tasks/-/blob/main/api-docs-refresh.md) to your `.gitlab-ci.yml`.
It runs on a push to your default branch when a path in `spec_paths` changed.
It runs on gitlab.com only, and not on `*/security/*` mirrors.
It uses the trigger token, so it does not matter who merged.
Your default branch must be protected.

```yaml
include:
  - component: $CI_SERVER_FQDN/gitlab-com/gl-infra/common-ci-tasks/api-docs-refresh@v5.38
    inputs:
      spec_paths:
        - openapi/<assembly>-v1.yaml
```

Use the same version as your other common-ci-tasks components.
They share includes, and a mismatch silently changes which one wins.
`stage` defaults to `validate`. Set `stage` only if you need a different one. Artifact Registry sets `publish`.
List public documents only in `spec_paths`. Artifact Registry lists `v1.yaml` and not `gitlab-v1.yaml`.

Do not copy the `trigger-api-docs-pipeline` job from `gitlab-org/gitlab`. It runs as the merging user and needs Maintainer on api-docs. See [gitlab-org/gitlab#627956](https://gitlab.com/gitlab-org/gitlab/-/work_items/627956).

## Step 8. Check the result

A green `api-docs-refresh` job only means a refresh was requested.
Open the api-docs pipeline URL that the job prints.
Then open `https://api.gitlab.com/rest/#<slug>`.
For Artifact Registry, that is `https://api.gitlab.com/rest/#artifact-central`.

## Internal operations and documents

Internal does not mean secret.
The upstream repository is public, so anyone can read the operations you mark.
The marker only hides them in the rendered API reference. The published document still contains them.

An internal operation is marked with `x-internal: true` (step 4).

A whole internal API goes in its own assembly (step 1).
That assembly's document is not listed in `registrations.json` and not in `spec_paths`.

## Opting out

Do not list the component's documents in `registrations.json`.
Skip steps 5 to 8 for them.
With no public document, there is nothing for `spec_paths`, so no token and no include.
An unlisted document is never fetched or rendered.

## Planned automation

These items are tracked elsewhere. They do not change the steps above yet.

1. Registration (step 5): [api-docs#43](https://gitlab.com/gitlab-org/api-docs/-/work_items/43) tracks opening the MR for you. Approval is still needed.
1. The trigger in the scaffold (step 7): [common-template-copier#18](https://gitlab.com/gitlab-com/gl-infra/common-template-copier/-/work_items/18).
1. Stub generation in `bench build`: [common-template-copier#19](https://gitlab.com/gitlab-com/gl-infra/common-template-copier/-/work_items/19).
1. Existing services: [common-template-copier#21](https://gitlab.com/gitlab-com/gl-infra/common-template-copier/-/work_items/21) and [bench#48](https://gitlab.com/gitlab-org/lab-bench/bench/-/work_items/48).
1. The lint CI component: [gitlab-org/gitlab#624044](https://gitlab.com/gitlab-org/gitlab/-/work_items/624044), [#633601](https://gitlab.com/gitlab-org/gitlab/-/work_items/633601) and [#633603](https://gitlab.com/gitlab-org/gitlab/-/work_items/633603).

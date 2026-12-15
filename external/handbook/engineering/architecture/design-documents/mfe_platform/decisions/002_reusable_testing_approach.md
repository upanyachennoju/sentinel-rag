---
title: "MFE Platform ADR 002: Reusable testing approach"
description: "Proposes a single @gitlab/frontend-tests package with unit, integration and browser-driven test layers shared by the monolith, MFEs and LabBench modules. Amended 2026-11-18: the mount contract and host runtime come from @gitlab/mfe-shell, host-side tests follow the marketplace, and scaffolding comes from @gitlab/mfe-scripts. Amended 2026-11-24: browser-driven tests are the package's E2E layer, with accessibility and visual regression checks built into the same scenarios."
creation-date: "2026-10-07"
authors: ["@fredericcaplette"]
dris: ["@fredericcaplette"]
toc_hide: true
---

## Amendments

- **2026-11-18.** The Module Federation compatibility and browser-driven sections, the
  package wiring, the decision and the consequences are amended to match later ADRs:
  - The mount contract ships in `@gitlab/mfe-shell/contract`, not as a monolith CI
    artifact ([ADR 006](006_mount_contract.md)).
  - Every test mounts an MFE through `@gitlab/mfe-shell`, the only host runtime, instead
    of a hand-wired federation plugin or a host page of the test package's own
    ([ADR 009](009_host_runtime.md)).
  - The monolith's tests follow what the marketplace lists rather than a version bump in
    the monolith ([ADR 007](007_marketplace.md), [ADR 008](008_version_overrides.md)).
  - `@gitlab/mfe-scripts create` writes the test setup ([ADR 010](010_scaffolding.md)).

  The open questions on what an MFE mounts on and which monolith expectations it tests
  against are closed. Two new parts draft the result: a
  [Playwright test](#draft-a-playwright-test) under browser-driven tests, and
  [What it looks like for a developer](#what-it-looks-like-for-a-developer). The amended
  text is marked *Amended* below; the original wording is in this file's history.
- **2026-11-24.** Browser-driven tests are the package's E2E layer, not an optional smoke
  layer. Applications start from a smoke test and extend it into full user flows.
  [Visual regression](#visual-regression) runs in the same scenarios as the
  [accessibility checks](012_accessibility_testing.md#browser-driven-tests). The open
  question on whether browser-driven tests belong in the package is closed.
- **2026-11-25.** Accessibility helpers move to an `a11y/` directory, published as
  `@gitlab/frontend-tests/a11y` and used by every layer
  ([ADR 012](012_accessibility_testing.md)). The Playwright draft calls `makeAxeBuilder()`,
  and `mountApp` accepts `preferences` so a scenario can run in the `dark` theme. Visual
  regression runs are not a colour contrast check.

## Context

Every micro-frontend (MFE) application should be testable within the confines of its own package. Most of the current test setup will therefore be shared across apps, and no package should have to rebuild or copy/paste the same testing strategies. At a high level, the three testing levels must be easy to consume from any package:

- Unit tests
- Integration tests
- Browser-driven tests

This document proposes a single test package, `@gitlab/frontend-tests`, that holds the shared setup and utilities for every GitLab frontend package. The repository is split into one `src/` directory per test layer, plus a shared `utils/` directory, and offers the bootstrapping and utilities needed to test MFE apps.

Proposed structure:

```mermaid
flowchart TB
  subgraph repo["gitlab-org/frontend/tests · @gitlab/frontend-tests"]
    direction LR
    unit["unit/<br/>shared Rstest config, mount helpers"]
    integ["integration/<br/>MSW server, fixtures, variants, request capture<br/>(exists today)"]
    e2e["e2e/<br/>Playwright fixture route helper, visual checks"]
    a11y["a11y/<br/>accessibility helpers for every layer, exclusion registry"]
    utils["utils/<br/>cross-layer helpers: fixture loading, DOM waiters, matchers"]
  end

  unit --> utils
  integ --> utils
  e2e --> utils
  unit --> a11y
  integ --> a11y
  e2e --> a11y

  repo -->|"@gitlab/frontend-tests/&lt;layer&gt;"| mono["gitlab monolith"]
  repo -->|"@gitlab/frontend-tests/&lt;layer&gt;"| mfe["MFEs / LabBench modules"]
```

### Requirements

The test setup itself is only one concern. Each layer must also provide every tool an MFE app needs to be fully tested. MFE applications will no longer have direct access to the GitLab Rails API, so they can become fully isolated, without a meaningful means to keep their tests coherent with the exposed API.

The requirements are therefore:

1. Unit, integration and E2E layers are easy to set up for any MFE app.
1. MFE applications can be tested holistically with as little reliance on the GitLab Rails monolith as possible.
1. Semantically meaningful mock data is made accessible.

## Options per layer

### Unit tests

#### Tools

The monolith currently uses Jest as its test environment, which leverages jsdom. In terms of **config**, however, Jest requires a lot of logic related to Babel transformers. This makes it a poor choice to scale across many MFE applications: each app would need to keep its own list of modules to exclude from the Jest transform, which is time consuming and hard to maintain as dependencies evolve.

The proposed solution is to use Rstest for the reusable test setup. Rstest has a Jest-compatible API, so existing test knowledge carries over, and it supports jsdom. With `@rstest/adapter-rspack` it reuses the Rspack config, so build and test share one toolchain. Its Module Federation plugin lets us test MFE compatibility, described in [Module Federation compatibility](#module-federation-compatibility) below. Rstest is still pre-1.0 and less mature than Vitest, and we accept that tradeoff.

The Jest configuration for unit tests in the GitLab monolith is mostly (~90%) specific to that project, so we probably do not need to port its setup, aliases, or other tooling to the test package. New applications benefit from a leaner Rstest config from the start.

#### New systems

One of the biggest foreseeable issues with MFE unit tests is the need to re-define every API mock the consumer cares about, and the potential drift from the defined schema. This has always been the case, but it becomes more apparent (and harder to catch) when living in an external package.

A possible solution is a mock data generator in the test package, built in four layers:

1. Get the GraphQL schema from the monolith.
1. Create a map of types to generators for the core types of the schema, such as User, WorkItem, MergeRequest, Pipeline, etc.
1. Use FakerJS to generate the data.
1. Match GraphQL operations to the schema shape to get the right mocks out.

The generator only needs a published schema, not the monolith itself. If the GraphQL or REST API later moves to separate backend modules, the download step points at the new publisher and nothing else changes.

The end result is similar to [proof-of-concept merge request for schema-based mock generation](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/257929), where data is generated from the schema and consumed for the right operation. If the schema changes, the repository can re-generate its mocks quickly, and if tests break as a result, they can be addressed in the same merge request before it ever reaches the monolith.

#### How it would work

This is roughly what the POC does. The test package has a script that downloads the GraphQL schema from the package that the monolith CI already publishes on every `master` pipeline, so there is no need for a Rails environment. From there, a spec passes its real `.graphql` query to a `generateOperationResponse` helper and gets back a response that matches the query shape, aliases and fragments included.

The query is checked against the schema first, so if the schema changed and the query no longer fits, the test fails right there instead of passing with stale data. The values themselves come from FakerJS with a few GitLab rules on top: ids look like `gid://gitlab/<Type>/<n>`, dates are real dates, enums come from the schema, and fields like `name`, `title` or `webUrl` get something that looks like the real thing. The same query always gets the same data, so tests stay stable.

When a spec needs a specific value, it passes an override object shaped like the response, and an override that points to a field that does not exist throws. The data is valid for the schema but it has never been through the backend, so it knows nothing about permissions or licensing. This is why the integration layer keeps using recorded fixtures.

Recorded Rails fixtures are also fine in unit tests, and we do not discourage them. They help when a test needs realistic, complex relationships between several entities, such as a merge request with its pipeline and approvals, which a generator would fake independently. The same download script the integration layer uses provides them.

#### REST

The generator targets GraphQL first because the schema already exists. REST is supported, not discouraged. Options for REST mock data:

1. Reuse the recorded Rails fixtures, with the same download script as the integration layer. This is costly for a simple unit test that needs new data, but cheap when the core fixtures already cover the case.
1. Plain hand-written mocks. Boring, but valid for unit tests and a small burden for a first version.
1. Generate a REST schema from the Rails endpoint helper, which lists every known endpoint, and build a generator on it the same way as for GraphQL.

Options 1 and 2 are supported natively in the first iteration. Option 3 only makes sense once there are many REST consumers.

#### Accessibility

*Amended:* defined in [ADR 012](012_accessibility_testing.md#unit-tests).

#### Open questions

- Whether schema-based REST generation (option 3) is worth building.

### Integration tests

#### Tools

Integration tests are very new and were already built with reuse by different consumers in mind. They use Mock Service Worker (MSW) to intercept API calls and serve fixture data. They currently rely on fixtures generated by Rails, and can keep doing so through a reusable download script that gets the latest fixtures from Rails.

One huge advantage of fixtures over the generated mocks proposed for unit tests is that fixtures inherently carry authentication and authorization. Fixtures can be generated for any user role: guest, developer, maintainer, admin, and so on. Each role yields a different payload, so we can test the UI against each one and verify it matches that role's permissions. If permissions change, the test fails with the latest fixture and the regression is caught in time.

#### New systems

- Ability to download the latest fixtures from Rails, including in CI. This creates a small dependency on the monolith, but it is currently better than using mocks or generating disconnected data.

*Amended:* who records which fixtures. Turning a fixture file into the response for an operation already lives in `@gitlab/frontend-tests/integration` (`loadFixturesMap`, `mapStaticOperationHandlers`), so it works in any repository that has the files. Recording them does not move: the Rails fixture generators in the monolith send the GraphQL query and record what Rails answers, with real data and a real user role. An MFE's queries live in its own repository, so the monolith cannot record them on its own.

We keep the generators in the monolith. The MFE team adds or updates a fixture generator in the monolith for each query or REST request its application makes, with a copy of the query text. Handlers that choose a fixture from the request's variables, and the variant files, stay in the MFE repository, in one place that both the integration and the browser tests read ([shared API mocks](#shared-api-mocks)).

- **The MFE does not wait for the monolith MR to merge.** The download script can fetch fixtures from a monolith merge request's pipeline, so the MFE merge request can use them as soon as the monolith fixture MR's pipeline has run.
- **A changed query cannot go unnoticed.** The generator writes a hash of the query text it sent into each fixture. `fixtures:download` compares it with the MFE's own `.graphql` file and fails, naming the generator to update, when they differ. Without it, a fixture recorded for an older copy of the query would still pass, missing the fields the MFE added.
- **Fixture-only MRs could be low risk.** A monolith MR that only adds or changes fixture generators changes no product code. It could be classified as low risk and merged automatically once its pipeline passes, which keeps the cost of this dependency to one pipeline run.

The alternative, where an MFE publishes its queries and the monolith records them without a hand-written generator, removes the copy but ties every MFE merge request to a monolith CI job. It stays reachable if the copies become a burden.

Backend services outside the monolith follow the same rule. A service that an MFE talks to records fixtures for that MFE's queries in its own CI, with the same recorded format and query hash, and `fixtures:download` fetches them from that service's pipeline the way it does from the monolith's. This is the safest first path. Having the MFE query the live service during CI, or generating data from a schema the service publishes, are possible later options, but neither is part of the first iteration.

##### Shared API mocks

*Amended:* an MFE keeps its API mocks in one directory, `spec/api_mocks/`, and both test layers read it. A mock is the code that decides which recorded fixture answers a request: by operation name, by the request's variables, or by the variant a spec selected. Writing it once means a new variant or matching rule works in integration and browser tests alike, and a spec selects a variant the same way in both.

```plaintext
spec/
  api_mocks/
    handlers.ts          # featureHandlers and restEndpoints, defined once
    fixture_variants/    # one file per query
  integration/
    setup.ts             # hands the mocks to MSW
  e2e/
    test.ts              # hands the mocks to Playwright
```

The handlers return the response data, not an MSW or a Playwright response. Each layer's adapter in `@gitlab/frontend-tests` wraps the data the way its tool needs. The monolith's feature resolvers wrap their result in `HttpResponse.json` themselves today, so `buildHandlers` takes over that step.

```ts
// spec/api_mocks/handlers.ts
import {
  getActiveVariant,
  loadFixturesMap,
  mapStaticOperationHandlers,
  matchFixture,
} from '@gitlab/frontend-tests/integration';
import './fixture_variants';

const fixtures = loadFixturesMap('./tmp/fixtures');

// One operation recorded twice: pick the recording that matches the request.
const workItemsTable = [
  { matches: ({ state }) => state === 'closed', fixture: () => fixtures.getWorkItemsFullClosed },
  { matches: ({ state }) => !state || state === 'opened', fixture: () => fixtures.getWorkItemsFull },
];

const OPERATION_HANDLERS = {
  ...mapStaticOperationHandlers(fixtures),
  getWorkItemsFull: ({ variables }) =>
    getActiveVariant('getWorkItemsFull') ??
    matchFixture(variables, workItemsTable, 'getWorkItemsFull').fixture(),
};

export const featureHandlers = [
  ({ operationName, variables }) => OPERATION_HANDLERS[operationName]?.({ variables }) ?? null,
];

export const restEndpoints = [];
```

```ts
// spec/integration/setup.ts
import { createServer } from '@gitlab/frontend-tests/integration';
import { featureHandlers, restEndpoints } from '../api_mocks/handlers';

const server = createServer(featureHandlers, restEndpoints);

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

`mfe-scripts create` writes the empty `spec/api_mocks/` directory and both setup files, so a new application starts with the layers already sharing their mocks.

#### Accessibility

*Amended:* defined in [ADR 012](012_accessibility_testing.md#integration-tests).

#### Open questions

- None at this time.

### Module Federation compatibility

#### Tools

The Module Federation plugin for Rstest, `@module-federation/rstest`. See the [Rstest 0.12 announcement](https://rstest.rs/blog/announcing-0-12#module-federation).

#### How it would work

An MFE is built into a bundle that the host (the monolith) loads at runtime. For that to work, the two sides have to agree on a few things: which libraries they share, like Vue and `@gitlab/ui`, and how the host mounts the MFE. If they disagree, the MFE renders nothing, or two copies of Vue end up on the page. Today we only find out in a browser or in production.

Rstest has a Module Federation plugin that closes that gap. It lets a jsdom test load the MFE's real built bundle the same way the host would, with the same shared libraries declared. So a plain unit test can import the MFE, mount it, and check that it rendered. No browser needed, and it is fast.

We would run it on both sides. In the MFE's pipeline, we build the bundle, download what the monolith expects (shared library versions and the mount contract) from monolith CI output, and run the test against that build. This is the same idea as the GraphQL schema and the Rails fixtures. A broken build or a version mismatch shows up on the MR that caused it, with no monolith checkout. On the monolith side, the same test runs against the published MFE package when we bump its version and on `master`. That catches the monolith changing something the MFE relied on.

*Amended:* the mount contract is not downloaded from monolith CI. It ships in `@gitlab/mfe-shell/contract`, and its major version is the manifest `schema` number ([ADR 006](006_mount_contract.md#5-versioning-and-extensibility)). The MFE pins `@gitlab/mfe-shell` like any other dependency. Only the shared library versions remain a monolith CI artifact.

*Amended:* the test does not configure a federation plugin itself. `@gitlab/mfe-shell` owns the only federation runtime, registers a remote from its manifest URL, and ships test utilities that mount an application the same way the monolith and `mfe-shell dev-host` do ([ADR 009](009_host_runtime.md#1-gitlabmfe-shell-is-the-only-host-runtime)). The MFE side runs the test in Rstest. The monolith side runs it in Jest, through the package's `require` build. The test calls `mount(el, props)` with the six `MountProps` keys and then `unmount(el)` ([ADR 006](006_mount_contract.md#1-the-shape-of-mountprops)). `mfe-scripts create` writes it into every new application as the contract test ([ADR 010](010_scaffolding.md#1-gitlabmfe-scripts-create---into-owns-the-frontend-setup-everywhere)).

*Amended:* the monolith does not bump an MFE's version. A release reaches GitLab.com through a marketplace lock MR, and the instance serves the source's default or an administrator's override ([ADR 007](007_marketplace.md), [ADR 008](008_version_overrides.md)). The monolith must not name applications in its code ([ADR 009](009_host_runtime.md#constraints)), so its test reads the marketplace index instead of keeping one test per MFE. It mounts the current defaults together, and each application's previous listed version against the current defaults of the others ([ADR 008](008_version_overrides.md#consequences)). It runs on `master` and when the index changes.

The original example below shows the idea. *Amended:* the plugin configuration is replaced by the shell's test utilities, and the remote is the application's manifest URL, not `remoteEntry.js`.

```ts
// rstest.config.ts
import { defineConfig } from '@rstest/core';
import { federation } from '@module-federation/rstest';

export default defineConfig({
  testEnvironment: 'jsdom',
  plugins: [
    federation({
      remotes: { 'work-items-app': 'work-items-app@https://example.com/remoteEntry.js' },
      shared: { vue: { singleton: true }, '@gitlab/ui': { singleton: true } },
    }),
  ],
});

// work_items_app.test.ts
describe('WorkItemsApp remote', () => {
  describe('when the host loads the exposed module', () => {
    it('exposes a mount function', async () => {
      const { mount } = await import('work-items-app/WorkItemsApp');

      expect(mount).toBeInstanceOf(Function);
    });
  });
});
```

#### New systems

- The monolith publishes what it expects from an MFE (shared library versions and how it mounts one) as a CI artifact, next to the GraphQL schema.
- The test package provides a preset that reads that file and sets up the Rstest federation plugin, so an MFE does not write that config by hand.
- A CI job on each side: the MFE tests against its own build, and the monolith tests against the latest published package.

*Amended:* the artifact carries the shared library versions only; the mount contract comes from the pinned `@gitlab/mfe-shell`. The preset sets up the shell's test utilities, not a federation plugin. The monolith's job tests the versions the marketplace index lists, as described above.

#### Accessibility

*Amended:* defined in [ADR 012](012_accessibility_testing.md#module-federation-compatibility).

#### Open questions

- Should an MFE MR also trigger a monolith pipeline to test the real thing? It would be the most faithful check, but it costs a full monolith pipeline per MFE MR and ties the two CI setups together.
- Which version of the monolith's expectations does an MFE test against: latest `master`, or a tagged version? **Closed by [ADR 006](006_mount_contract.md#5-versioning-and-extensibility) and [ADR 008](008_version_overrides.md#6-compatibility-in-v1-lockstep-with-gitlabcom)**: the contract version is the `@gitlab/mfe-shell` version the MFE pins, and in v1 every listed version is assumed compatible with GitLab.com, where producers release against the current monolith.

### Browser-driven tests

#### Tools

In the GitLab monolith, we currently use Capybara to run what we call feature tests and E2E tests. Both are "browser-driven" tests (technically [graphical user interface testing](https://en.wikipedia.org/wiki/Graphical_user_interface_testing)). MFEs will not have access to the existing Capybara tests, so it makes sense to offer our own solution. The GitLab monolith would still want to test that consuming the package works as intended.

The proposed tool is Playwright.

#### What a browser layer adds over integration tests

Browser-driven tests in the package would replay the same Rails GraphQL fixtures as the integration layer. The data is not the differentiator. What jsdom cannot see is:

- Real chunk loading: the federation smoke tests cover the remote entry and shared singletons in jsdom, so the browser adds loading chunks over the network through the browser's own module loader.
- Layout: jsdom has no box model, so virtual scroll, sticky headers, overflow and responsive breakpoints go untested.
- Browser APIs that jsdom stubs: `IntersectionObserver`, `ResizeObserver`, clipboard, drag and drop, file inputs, focus trapping.
- Visual regression and accessibility checks in a real browser.

Everything else (Apollo, routing, permission-bound fixtures, user flows) the integration layer already covers, and faster. A browser layer in the package is therefore best scoped as a smoke layer: load the built bundle in a real browser, mount it, render, run axe. Apps that need real layout or browser APIs opt in to more.

*Amended:* the browser layer is the package's E2E layer. Every application gets a default smoke test (load the built bundle, mount it, render, run the accessibility and visual checks) and extends it into full user flows where the integration layer cannot see the result. Accessibility and visual regression are not separate suites: each E2E scenario runs both checks at the states it reaches.

#### How it would work

Playwright intercepts the API in the browser with `page.route`, the same way MSW does in jsdom. The fixture utilities (`loadFixturesMap`, `matchFixture`, variants) are plain TypeScript and run in the Node side of Playwright, so they are reused as-is; only the MSW-bound `buildHandlers` and `createServer` are replaced.

```ts
import { test, expect } from '@playwright/test';
import { loadFixturesMap, getActiveVariant } from '@gitlab/frontend-tests/integration';

const fixtures = loadFixturesMap('./tmp/fixtures');

test.describe('work items list', () => {
  test.describe('given the API answers with recorded fixtures', () => {
    test.beforeEach(async ({ page }) => {
      await page.route('**/api/graphql', async (route) => {
        const { operationName } = route.request().postDataJSON();
        const fixture = getActiveVariant(operationName) ?? fixtures[operationName];
        if (!fixture) return route.fulfill({ status: 400 });
        await route.fulfill({ json: fixture });
      });
    });

    test.describe('when the user opens the page', () => {
      test.beforeEach(async ({ page }) => {
        await page.goto('/host.html?remote=/dist/remoteEntry.js&module=./WorkItemsApp');
      });

      test('then it shows the work items heading', async ({ page }) => {
        await expect(page.getByRole('heading', { name: 'Work items' })).toBeVisible();
      });
    });
  });
});
```

`host.html` is a static page shipped by the package: a mount element, the base `@gitlab/ui` CSS, and a script that loads the federation remote and calls its mount function with the injected config. It implements the host mount contract (mount element, injected config, emitted events, shared dependencies, base CSS) that the monolith and LabBench modules also implement.

*Amended:* the test package does not ship its own host page. A second host would re-implement the runtime that [ADR 009](009_host_runtime.md#alternatives-considered) keeps in one package. Playwright loads `mfe-shell dev-host`, or a page that calls `MfeShell.init` with the base `@gitlab/ui` CSS and test clients. The application is registered from its manifest URL (`/-/mfe/<app>/<version>/gitlab-mfe-manifest.json`), not from `remoteEntry.js`. What the host passes is the `MountProps` of [ADR 006](006_mount_contract.md#1-the-shape-of-mountprops): `context`, `clients`, `props`, `features`, `preferences` and `services`.

#### Draft: a Playwright test

*Amended:* this draft shows what a browser test looks like under the amended setup. Command flags, configuration keys, file names and feature flags are illustrative; the packages that own them define the final API.

##### Writing the test

Imagine you work on a work items application that lives in its own repository, outside the GitLab monolith. You want to check that the list of work items shows up in a real browser, that a button appears when a feature is turned on, and that the page has no accessibility problems.

You create a test file and import `test` and `expect` from `./test`, a short file next to your specs (see [Configuring it once](#configuring-it-once)). They work like Playwright's own, with one addition: every test receives a `mountApp` function. Calling it opens a browser page with your application running in it, ready to use. The API data comes from the same [shared API mocks](#shared-api-mocks) as your integration tests, so you can select a variant exactly as you would there.

```ts
// spec/e2e/work_items.spec.ts
import { makeAxeBuilder } from '@gitlab/frontend-tests/a11y';
import { setQueryVariant } from '@gitlab/frontend-tests/integration';
import getWorkItemsFullVariants from '../api_mocks/fixture_variants/get_work_items_full';
import { test, expect } from './test';

test.describe('work items list', () => {
  test.describe('given the default page settings', () => {
    test.beforeEach(async ({ mountApp }) => {
      await mountApp();
    });

    test('then it shows the work items heading', async ({ page }) => {
      await expect(page.getByRole('heading', { name: 'Work items' })).toBeVisible();
    });

    test('then it has no accessibility violations', async ({ page }) => {
      const results = await makeAxeBuilder(page, { include: ['[data-mfe-app]'] }).analyze();

      expect(results).toHaveNoViolations();
    });
  });

  test.describe('given the bulk edit feature flag is on', () => {
    test.beforeEach(async ({ mountApp }) => {
      await mountApp({ features: { work_items_bulk_edit: true } });
    });

    test('then it shows the bulk edit button', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'Bulk edit' })).toBeVisible();
    });
  });

  test.describe('given the work items request fails', () => {
    test.beforeEach(async ({ mountApp }) => {
      setQueryVariant(getWorkItemsFullVariants).withError();
      await mountApp();
    });

    test('then it shows an error message', async ({ page }) => {
      await expect(page.getByRole('alert')).toContainText('Something went wrong');
    });
  });
});
```

The file reads as behaviour: each `describe` block sets up a situation ("given the bulk edit feature flag is on"), its `beforeEach` starts the application in that situation, and each test states one thing the user should see ("then it shows the bulk edit button"). Tests look at the page the way a user would, finding a heading or a button by its visible name. A feature flag is a switch GitLab uses to roll features out gradually; here it is turned on only for one group of tests. The last group selects a variant, a prepared version of a recorded answer (here, the work items request returning an error), before starting the application. The accessibility test runs axe, a tool that scans the page for problems such as missing labels, and fails when it finds any that the [exclusion registry](012_accessibility_testing.md#exclusion-registry) does not waive.

The test file contains nothing about how the application is loaded, where its data comes from, or what GitLab looks like around it. That is the point: you describe what a user sees, and the shared packages handle the rest.

##### Configuring it once

Three small files tell the tests where to find your application and its data. `mfe-scripts create` writes all of them when it scaffolds the application, so you rarely edit them.

The first one connects your shared API mocks to Playwright. It is the browser twin of `spec/integration/setup.ts`:

```ts
// spec/e2e/test.ts
import { createE2eTest } from '@gitlab/frontend-tests/e2e';
import { featureHandlers, restEndpoints } from '../api_mocks/handlers';

export const { test, expect } = createE2eTest({ featureHandlers, restEndpoints });
```

The second one is Playwright's configuration. Before any test runs, Playwright builds your application and starts `mfe-shell dev-host`, a small local web page that loads applications exactly the way GitLab does. Tests then open that page. Because it serves your real build, the browser downloads and runs the same files your users will get.

```ts
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: 'spec/e2e',
  use: { baseURL: 'http://localhost:4173' },
  webServer: {
    command: 'pnpm build && mfe-shell dev-host --dist dist --config mfe-host.config.ts --port 4173',
    url: 'http://localhost:4173',
    reuseExistingServer: !process.env.CI,
  },
});
```

The third one describes the GitLab page your application pretends to be on. In production, GitLab tells an application which group and project the user is looking at, which feature flags are on, and the user's language and theme. Here you write those values down once, and every test starts from them.

```ts
// mfe-host.config.ts
export default {
  context: {
    resources: [
      { id: 'gid://gitlab/Group/1', fullPath: 'gitlab-org' },
      { id: 'gid://gitlab/Project/2', fullPath: 'gitlab-org/gitlab' },
    ],
    basePath: '/gitlab-org/gitlab/-/work_items',
  },
  features: { work_items_bulk_edit: false },
  preferences: { locale: 'en', theme: 'light' },
};
```

##### Under the hood

When a test calls `mountApp`, `@gitlab/frontend-tests/e2e` does four things for you:

1. **It answers your application's API requests.** Your application asks GitLab for data, such as the list of work items. In a test there is no GitLab server, so the package catches each request in the browser and asks your shared API mocks for the answer. The mocks answer with recorded responses, called fixtures: real answers that the GitLab monolith saves during its own test runs, which `pnpm fixtures:download` copies to `tmp/fixtures/`. Integration tests use the same mocks and the same files, so both layers test against what GitLab really returns. A request no mock answers fails loudly instead of returning empty data.
1. **It opens the local GitLab-like page.** It goes to `mfe-shell dev-host` and passes any per-test changes, such as the feature flag in the second test above.
1. **It waits until your application is on screen.** `@gitlab/mfe-shell` loads your application and starts it in a placeholder element on the page, the same code that does this inside GitLab. Before starting it, the shell checks that the application only asks for things the page can provide. `mountApp` waits until the placeholder is marked as either mounted or refused. If the check fails, the shell refuses to start the application, marks the placeholder as refused, and writes the reason into it. `mountApp` then fails the test with that reason.
1. **It cleans up after each test.** It resets the selected variants, so one test's variant never leaks into the next.

This is roughly what the package does. Playwright calls this kind of shared helper a "fixture" too, which is unrelated to the recorded API responses:

```ts
// @gitlab/frontend-tests/e2e (inside the test package)
import { test as base, expect as baseExpect } from '@playwright/test';
import { a11yMatchers } from '@gitlab/frontend-tests/a11y';
import { captureMissingOperation, captureRequest, resetAllVariants } from '@gitlab/frontend-tests/integration';

type MountOverrides = {
  features?: Record<string, boolean>;
  props?: Record<string, unknown>;
  preferences?: { theme?: 'light' | 'dark' };
};

// Adds toHaveNoViolations, which applies the exclusion registry (ADR 012).
const expect = baseExpect.extend(a11yMatchers);

export function createE2eTest({ featureHandlers, restEndpoints }) {
  const test = base.extend<{ mountApp: (overrides?: MountOverrides) => Promise<void> }>({
    mountApp: async ({ page }, use) => {
      await page.route('**/api/graphql', async (route) => {
        const { operationName, variables } = route.request().postDataJSON();

        for (const handle of featureHandlers) {
          const data = handle({ operationName, variables });
          if (data) {
            captureRequest(operationName, route.request(), variables);
            return route.fulfill({ json: data });
          }
        }

        captureMissingOperation(operationName);
        return route.fulfill({ status: 400 });
      });
      // REST: one page.route per entry in restEndpoints, with the same lookup.

      await use(async (overrides = {}) => {
        await page.goto(`/?overrides=${encodeURIComponent(JSON.stringify(overrides))}`);
        const app = page.locator('[data-mfe-app]');
        await expect(app).toHaveAttribute('data-mfe-state', /^(mounted|refused)$/);
        if ((await app.getAttribute('data-mfe-state')) === 'refused') {
          // The shell renders the refusal code into the mount element (ADR 006 §5).
          throw new Error(`mfe-shell refused to mount the application: ${await app.textContent()}`);
        }
      });

      resetAllVariants();
    },
  });

  return { test, expect };
}
```

The same handler list answers both layers; only the wrapping differs (`route.fulfill` here, an MSW response in integration tests). `@msw/playwright`, which runs MSW handlers through Playwright's routing, could replace the loop above if it fits. Nothing here is specific to the work items application. Every application uses the same helper, and it loads applications through the same shell as GitLab, so a test that passes here reflects how the application behaves in production.

#### New systems

1. A host page to mount MFE apps on, plus a Playwright fixture that wires `page.route` to the downloaded Rails fixtures. *Amended:* the host page is `mfe-shell dev-host`; the test package adds only the Playwright fixture.
1. Possibly a GitLab skeleton generated from an existing contract.

#### Accessibility

*Amended:* defined in [ADR 012](012_accessibility_testing.md#browser-driven-tests).

#### Visual regression

*Amended:* visual regression is a first-class check of the E2E layer. The monolith has never had one, so MFEs start with it from the first test.

- Each E2E scenario takes screenshots at the states it reaches, with Playwright's `toHaveScreenshot`, next to the accessibility check.
- Screenshots are taken in the `light` and `dark` themes. A scenario switches theme with `mountApp({ preferences: { theme: 'dark' } })`.
- Visual tests are not a colour contrast check. `toHaveScreenshot()` compares pixels against a baseline, and a small colour shift can fall under its threshold. Contrast is checked in design ([ADR 012](012_accessibility_testing.md#decision)).
- Baselines live in the application's repository, next to its specs, and change in the same merge request as the UI.
- Tests run in a pinned Playwright container image, locally and in CI, so fonts and rendering match and baselines do not drift between machines.
- The recorded fixtures already make the data deterministic. The helper masks what still changes between runs, such as relative dates and avatars.

The package ships the screenshot helper and the container image version. Tooling for reviewing baseline changes in merge requests is out of scope for this record.

#### Open questions

**Should browser-driven tests live in the package at all?** *Amended: closed, yes.* The package ships the E2E layer for every application. The original reasoning follows. The alternative is to rely on the integration layer alone and let the host own browser-based testing. The case for the package is the list above (bundle, layout, browser APIs) and the fact that LabBench modules have no Capybara, so for them the package is the only place a browser test can live. The case against is one more layer to maintain for data the integration layer already exercises.

**What does the MFE mount on?** Options:

1. An empty host page implementing the mount contract, where we only test our application.
1. A shell of the GitLab monolith that contains navigation and a few skeleton elements, to smoke test the integration.
1. A full GitLab page pulled or generated from the CI output of the repository.

Option 1 is probably enough to start. Anything more and we risk adding too much tooling early on. The GitLab monolith can retain the responsibility to test how the packages work together.

**Closed by [ADR 009](009_host_runtime.md)**: option 1, provided by `mfe-shell dev-host`, the standalone host that mounts any conforming application from the six `MountProps` keys.

## How a package consumes it

A package adds `@gitlab/frontend-tests` as a devDependency and wires each layer the same way the other shared configs are wired in [ADR 004](004_packages_group_and_shared_setup.md#how-do-we-keep-packages-in-sync): import the base, spread it, override locally. Nothing from the test setup is copied into the package.

```json
{
  "scripts": {
    "test": "rstest",
    "fixtures:download": "frontend-tests fixtures download",
    "test:integration": "rstest -c rstest.integration.config.ts",
    "test:e2e": "playwright test"
  },
  "devDependencies": {
    "@gitlab/frontend-tests": "^2.0.0"
  }
}
```

```ts
// rstest.config.ts
import { defineConfig } from '@rstest/core';
import base from '@gitlab/frontend-tests/unit';

export default defineConfig({
  ...base,
  include: ['src/**/*.spec.ts'],
});
```

```ts
// rstest.integration.config.ts
import { defineConfig } from '@rstest/core';
import base from '@gitlab/frontend-tests/integration';

export default defineConfig({
  ...base,
  include: ['spec/integration/**/*.spec.ts'],
  setupFiles: [...base.setupFiles, './spec/integration/setup.ts'],
});
```

`@gitlab/frontend-tests/unit` carries the jsdom environment, the Rspack adapter and the mount helpers. `@gitlab/frontend-tests/integration` adds a setup file that starts the MSW server from the fixtures under `tmp/fixtures/`, which `fixtures:download` fills from the latest monolith `master` pipeline. The download is a separate script on purpose. Locally it runs once and `test:integration` is then fast and offline; the setup file fails fast with a message naming the script when `tmp/fixtures/` is missing, and deleting the directory forces a refresh. In CI, `ci/base.yml` always runs `fixtures:download` before `test:integration`, so every pipeline tests against the latest fixtures and catches API drift. The script does not skip when fixtures exist: stale fixtures passing silently is worse than an explicit refresh. A spec then imports from the layer as shown in the sections above, for example `getActiveVariant` and `loadFixturesMap` from `@gitlab/frontend-tests/integration`.

`new-gitlab-module` from ADR 004 writes these three files when it creates a package, and `ci/base.yml` from `@gitlab/frontend-config` runs `test` and `fixtures:download && test:integration` as separate jobs.

*Amended:* for an MFE application, `mfe-scripts create --into` writes these files as part of the test setup and contract test it scaffolds. Repository generators and LabBench call it instead of carrying their own templates ([ADR 010](010_scaffolding.md)). The platform's CI template adds `mfe-scripts validate` on every merge request ([ADR 010](010_scaffolding.md#5-one-validator-one-ci-template)).

## What it looks like for a developer

This section is a draft of the day-to-day flow once the amendments above are in place. Command flags, configuration keys and fixture names are illustrative; the packages that own them define the final API.

1. Scaffold the application with `pnpm dlx @gitlab/mfe-scripts create --into .`. It writes the Rspack configuration, the Rstest unit and integration configs, the contract test, the `dev` and `mfe:validate` scripts, and the CI snippet.
1. Run `pnpm fixtures:download` once to fill `tmp/fixtures/` from the latest monolith `master` pipeline.
1. Run `pnpm dev`. The application mounts in `mfe-shell dev-host` through the same runtime and `MountProps` as in the monolith.
1. Run `pnpm test` for unit tests and the contract test, and `pnpm test:integration` for the MSW layer, which covers most behaviour.
1. Run `pnpm test:e2e` for the E2E layer, which runs the accessibility and visual checks in each scenario. It builds the application, serves it on `mfe-shell dev-host`, and replays the same Rails fixtures in a real browser, as in the [Playwright draft](#draft-a-playwright-test).
1. Open a merge request. CI runs the same jobs plus `mfe-scripts validate`.
1. Tag a release. `mfe-scripts release` creates the Release, the marketplace proposes a lock MR, and once it merges the monolith's data-driven smoke test picks up the new version from the index.

## Decision

1. Use Rstest as the unit test environment and provide a shared Rstest config to import.
1. Have the test package provide a mock data generator based on the GraphQL schema.
1. Smoke test Module Federation compatibility on both sides with Rstest: the MFE against its own build and the host against the published package, importing each MFE's exposed module through its real built remote entry in jsdom. *Amended:* both sides mount through `@gitlab/mfe-shell`'s test utilities, Rstest on the MFE side and Jest in the monolith. The host side tests the versions the marketplace lists ([ADR 008](008_version_overrides.md#consequences), [ADR 009](009_host_runtime.md)).
1. Keep MSW for integration tests and add a reusable script to download the latest Rails fixtures.
1. Treat the integration layer as the primary layer for MFE behaviour.
1. Use Playwright for browser-driven tests, if the package offers them. *Amended:* they mount on `mfe-shell dev-host` ([ADR 009](009_host_runtime.md)). The package offers them as its E2E layer, with accessibility and visual regression checks in every scenario.

**Open**: schema-based REST generation; whether an MFE MR should trigger a monolith pipeline; whether browser-driven tests belong in the package. *Amended:* which version of the monolith's expectations an MFE tests against, what the MFE mounts on, and whether browser-driven tests belong in the package are closed above.

## Consequences

- The `gitlab-org/frontend/tests` repository gains `unit/`, `utils/` and possibly `e2e/` next to the existing `integration/`. *Amended:* it gains `unit/`, `utils/`, `e2e/` and `a11y/`. The `a11y/` directory holds the accessibility helpers for every layer, owned by the Accessibility Engineer through CODEOWNERS ([ADR 012](012_accessibility_testing.md)).
- The repository moves to `gitlab-org/frontend/toolkit` and consumes `@gitlab/frontend-config` for its CI, ESLint and TSConfig setup, see [ADR 004](004_packages_group_and_shared_setup.md#migrating-the-existing-packages). The npm package name does not change.
- Each layer is published as a subpath, `@gitlab/frontend-tests/<layer>`, and consumed by the monolith, MFEs and LabBench modules alike.
- The test package takes a build-time dependency on the monolith for the GraphQL schema, the Rails fixtures, and the host contract, including in CI. *Amended:* the host contract comes from `@gitlab/mfe-shell/contract`, so the monolith dependency covers the schema, the fixtures and the shared library versions only.
- The host (monolith, LabBench module) keeps one browser smoke test per MFE against the published package. *Amended:* the monolith keeps no per-MFE test code. One data-driven smoke test reads the marketplace index and covers the current defaults together, plus each application's previous listed version. Other version combinations are untested by design ([ADR 008](008_version_overrides.md#consequences)).
- *Amended:* `@gitlab/frontend-tests` depends on `@gitlab/mfe-shell` for mounting and does not re-implement a host.
- *Amended:* each MFE query or REST request needs a fixture generator in the monolith. A hash check catches a copy that drifts from the MFE's query, and fixture-only monolith MRs are candidates for automatic merge.
- *Amended:* each layer owns a defined part of accessibility testing, decided in [ADR 012](012_accessibility_testing.md).
- *Amended:* the `e2e/` directory is no longer optional. Each application keeps visual baselines in its repository and runs E2E tests in the pinned Playwright container.

---
title: "MFE Platform ADR 012: Accessibility testing"
description: "Draft. Decides which accessibility checks each test layer of @gitlab/frontend-tests owns, so that micro-frontends neither repeat nor miss them."
creation-date: "2026-11-18"
authors: ["@trevorpierce"]
dris: ["@trevorpierce"]
toc_hide: true
---

*Draft:* the technical decisions below are agreed. The [policy](#policy) is proposed and open for comment. Helper and file names are placeholders until the `@gitlab/frontend-tests/a11y` package defines them.

## Context

[ADR 002](002_reusable_testing_approach.md) gives every micro-frontend (MFE) the same test layers through `@gitlab/frontend-tests`: unit, integration, Module Federation compatibility and browser-driven tests. Each layer runs in a different environment and can catch a different kind of accessibility problem. Without a shared rule, applications either repeat the same check in several layers or skip one that only a single layer can run.

This record decides what each layer checks, and what `@gitlab/frontend-tests` provides for it.

## Per layer

Each layer tests a different size of interface:

| Layer | Size | Runs in |
|---|---|---|
| Unit | Small: components | Rstest, jsdom |
| Integration | Medium: modules composed from components | Rstest, jsdom, Mock Service Worker (MSW) |
| Browser-driven | Large: pages | Playwright, a real browser |

Every layer imports its accessibility helpers from `@gitlab/frontend-tests/a11y`, and every layer reads the same [exclusion registry](#exclusion-registry).

### Unit tests

Run axe-core in jsdom through the shared `toHaveNoViolations` matcher from `@gitlab/frontend-tests/a11y`, and query by role and label so missing semantics fail the component's own tests. jsdom cannot check colour contrast, focus visibility or layout.

### Integration tests

Integration tests mount the whole application, or a module of it, instead of a single component. MSW answers its API requests with the recorded fixtures, and tests find elements the way a user would, with `@testing-library`. Run axe with the same `toHaveNoViolations` matcher on the mounted application at each state of a user flow, once per fixture role variant. The same jsdom limits as unit tests apply. Focus management is tested in [browser-driven tests](#focus-management-testing).

### Module Federation compatibility

Out of scope: the contract test checks that an application mounts, not how it renders. Accessibility is covered by the other layers.

### Browser-driven tests

Browser-driven tests are the E2E layer of [ADR 002](002_reusable_testing_approach.md#browser-driven-tests). Accessibility checks run inside the same E2E scenarios as the functional and [visual regression](002_reusable_testing_approach.md#visual-regression) checks, not in a separate suite. At each state a scenario reaches, run `@axe-core/playwright` in a real browser to check for correct markup, use of ARIA attributes, and other common accessibility issues. Test with reduced motion. The page around the application stays the host's responsibility.

Scenarios also run in the `dark` theme with `mountApp({ preferences: { theme: 'dark' } })`. These runs are visual regression checks of the theme: no layer checks colour contrast, so a passing `dark` run does not mean the theme's contrast is correct. Contrast is checked in design.

#### makeAxeBuilder function

Use the `makeAxeBuilder` function from `@gitlab/frontend-tests/a11y` to run browser accessibility tests. This ensures a consistent ruleset and disables slow colour contrast checks. The helper has no way to exclude elements: a team that needs to waive a rule adds an entry to the [exclusion registry](#exclusion-registry).

```ts
// @gitlab/frontend-tests/a11y (inside the test package)
import AxeBuilder from '@axe-core/playwright';
import type { Page } from '@playwright/test';

type AxeScope = {
  /** MFE container element(s) to test */
  include?: string[];
};

/**
 * See https://github.com/dequelabs/axe-core-npm/blob/develop/packages/playwright/README.md
 */
export function makeAxeBuilder(page: Page, { include }: AxeScope = {}): AxeBuilder {
  // Call options() before withTags(): options() replaces the whole options
  // object, so calling it second would drop the tag filter.
  const builder = new AxeBuilder({ page })
    .options({
      resultTypes: ['violations'],
      rules: {
        tabindex: { enabled: true },
        'color-contrast': { enabled: false },
      },
    })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']);

  if (include?.length) builder.include(include);

  return builder;
}
```

Run the helper in a scenario's `beforeEach`, after `mountApp`, and assert the results in the test. `toHaveNoViolations` applies the registry before it checks for violations. `mountApp`, `test` and `expect` come from the [Playwright draft in ADR 002](002_reusable_testing_approach.md#draft-a-playwright-test):

```ts
// spec/e2e/work_items.spec.ts
import type { AxeResults } from 'axe-core';
import { makeAxeBuilder } from '@gitlab/frontend-tests/a11y';
import { test, expect } from './test';

test.describe('work items list', () => {
  test.describe('given the default page settings', () => {
    let results: AxeResults;

    test.beforeEach(async ({ mountApp, page }) => {
      await mountApp();
      results = await makeAxeBuilder(page, { include: ['[data-mfe-app]'] }).analyze();
    });

    test('then it has no accessibility violations', () => {
      expect(results).toHaveNoViolations();
    });
  });
});
```

Host applications test the entire page, so they call `makeAxeBuilder(page)` without `include`. MFE tests always pass `include`.

#### Keyboard navigation testing

All functionality must be operable with a keyboard alone ([SC 2.1.1: Keyboard](https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html)). Screen reader users on desktop navigate with the keyboard, so a keyboard failure blocks them too.

Developers check full keyboard navigation paths manually, because scripted tab sequences break whenever the layout changes. A later amendment may add a scripted focus smoke test for the few paths worth automating.

#### Focus management testing

Focus management is required to meet WCAG [SC 2.4.3: Focus Order](https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html). Keyboard and screen reader users depend on focus to be set, managed, and restored when the interface changes. Users lose their place on the page when focus falls back to the page body or stays on an element that was removed.

Key situations to test for focus management:

- When list items or cards are loaded dynamically.
- When a persistent message takes focus, or is dismissed.
- When elements are dismissed or removed from the DOM.
- When design system components like a [modal](https://design.gitlab.com/components/modal) or [drawer](https://design.gitlab.com/components/drawer) are extended or composed.

```ts
test.describe('given more work items are loaded', () => {
  test.beforeEach(async ({ mountApp, page }) => {
    await mountApp();
    await page.getByRole('button', { name: 'Load more' }).press('Enter');
  });

  test('then focus moves to the first new item', async ({ page }) => {
    const firstNewItem = page.getByRole('listitem').filter({ hasText: 'Your list item' });

    await expect(firstNewItem).toBeVisible();
    await expect(firstNewItem).toBeFocused();
  });
});
```

```ts
test.describe('given an item is removed', () => {
  test.beforeEach(async ({ mountApp, page }) => {
    await mountApp();
    await page.getByRole('button', { name: 'Remove item 1', exact: true }).press('Enter');
  });

  test('then focus moves to the add button', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Remove item 1', exact: true })).toHaveCount(0);
    // Example focus target. Choose the target that fits your use case.
    await expect(page.getByRole('button', { name: 'Add an item' })).toBeFocused();
  });
});
```

## Exclusion registry

An exclusion waives specific axe rules for one part of an application, for a limited time, with a recorded reason. Each application keeps its exclusions in one registry file, which every test layer reads through `toHaveNoViolations`. The registry is the only record of what is waived, where, and why.

The registry is YAML, so anyone on the team can read and edit it. `@gitlab/frontend-tests/a11y` ships a JSON Schema for it: editors use the schema for autocomplete, and CI fails on an entry that does not match it.

```yaml
# spec/a11y-exclusions.yaml
# yaml-language-server: $schema=../node_modules/@gitlab/frontend-tests/a11y/exclusions.schema.json
exclusions:
  - id: work-items-sidebar-label
    selector: '[data-testid="sidebar-labels"]'
    rules: ['label']
    type: temporary # temporary | permanent
    impact: serious # copied from the axe violation
    team: '@gitlab-org/plan/project-management'
    issue: https://gitlab.com/gitlab-org/gitlab/-/issues/000000
    added: 2026-11-24
    expires: 2027-02-24
  - id: vendor-chart-svg-img-alt
    selector: '.vendor-chart'
    rules: ['svg-img-alt']
    type: permanent
    impact: serious
    team: '@gitlab-org/example-team'
    issue: https://gitlab.com/gitlab-org/gitlab/-/issues/000001
    added: 2026-11-24
    expires: 2027-11-24 # review date for permanent entries
    justification: 'Vendored charting library renders the SVG; replacement tracked in the issue'
    approved_by: '@accessibility-engineer'
```

- **Required fields.** Every entry has an `issue`, a `team` and an `expires` date. CI rejects an entry without them.
- **Permanent entries.** Allowed only for vendored third-party code. They also need a `justification` and `approved_by`, and their `expires` date is a review date no more than 12 months away.
- **Matching.** An entry matches a violation on a node when the node is the element `selector` points to or sits inside it, and the violation's rule is listed in `rules`. Other rules keep running on the same elements.
- **No wildcard.** `rules` lists rule IDs. `'*'` is not allowed, because waiving every rule on a region removes it from accessibility testing.
- **Reported, never silent.** Each run reports how many violations each entry suppressed, so a waived violation never disappears from view.
- **Stale entries.** An entry that matches no violation is stale: the violation was fixed, or the markup changed. Stale entries are reported in the merge request and queued for removal.
- **Expiry.** Expired entries follow the [test quarantine process](/handbook/engineering/testing/quarantine-process/). The owning team is warned one week before `expires`. On that date, a merge request that removes the entry is assigned to the team to approve. From that date the helpers ignore the expired entry, even if the merge request is not merged, so the violation fails the application's pipelines until the team fixes it, merges the removal, or gets an [extension](#extensions).

## Policy

*Proposed:* this policy is open for comment. Suggest changes on the merge request.

### Time to fix

An exclusion's `expires` date is set from the axe impact of the violation it waives. The impact also sets the issue's label, using the same levels as Deque. The Accessibility Engineer can change the level when triaging the issue.

| axe impact | Time to fix | Label |
|---|---|---|
| critical | 30 days | `accessibility::critical` |
| serious | 60 days | `accessibility::serious` |
| moderate | 90 days | `accessibility::moderate` |
| minor | 90 days | `accessibility::minor` |

These follow the [bug severity SLOs](/handbook/product-development/how-we-work/issue-triage/#severity-slos), capped at the 3 months of the [test quarantine process](/handbook/engineering/testing/quarantine-process/).

### Extensions

An entry can be extended once, with the Accessibility Engineer's approval. When the same rule and selector are excluded a third time, the owning team's engineering manager is mentioned on the issue.

### Applications moving into the platform

Moving an existing feature into an MFE is never blocked by its existing violations. When an application first runs these checks, it gets one 90-day window: every violation found is added to the registry with its own issue, so the team starts with a full accounting of what the automated checks find.

### What is binding

- New violations **must** fail the merge request pipeline.
- Every registry entry **must** have an `issue`, a `team` and an `expires` date.
- Expired entries **must** be removed.
- Unit tests **should** run axe checks.

### Ownership and approvals

- The product team that owns the application fixes its violations. The registry entry's `team` names it.
- The application's maintainers approve temporary entries. Accessibility is notified, and does not block.
- The Accessibility Engineer approves permanent entries and their 12-month reviews. Anyone in the management chain, of the Accessibility Engineer or of the owning team, can override that decision. The override is recorded on the entry's issue.
- `@gitlab-org/maintainers/design-system` is the backup approver.
- The Accessibility Engineer and `@gitlab-org/maintainers/design-system` own `src/a11y/` in `@gitlab/frontend-tests` through CODEOWNERS. The MFE platform team co-owns its CI wiring.
- Registry files have no CODEOWNERS entry, so each application owns its own. A Danger rule asks for the Accessibility Engineer's approval only when a permanent entry is added.
- The MFE platform team builds the expiry job. Accessibility owns what the reports and dashboard show.

### Issues and labels

Exclusion issues live in the application's own project, with the labels `accessibility`, `accessibility::<level>`, `accessibility-exclusion` and the owning `group::*`.

### Getting help

- **Merge request reviews:** ask on the issue or merge request.
- **Audits and consults:** open an accessibility support request. This is the official channel, because it tracks every request:
  - [GitLab](https://gitlab.com/gitlab-org/gitlab/-/issues/new?description_template=accessibility_support_request)
  - [Pajamas design system](https://gitlab.com/gitlab-org/gitlab-services/design.gitlab.com/-/issues/new?description_template=Accessibility%20support)

### Reporting

Engineering managers get a weekly summary of suppressed, expiring and stale entries for each application. The summary is not built yet.

## Decision

- Unit, integration and browser-driven tests check accessibility, at the component, module and page level.
- Unit and integration tests run in Rstest with jsdom. Browser-driven tests run in Playwright.
- No layer tests colour contrast. These tests are expensive and error-prone in automated testing. Colour contrast is better evaluated by designers working on the product or feature. `dark` theme runs are visual regression checks only.
- `mountApp` accepts `preferences`, so a scenario can run in the `dark` theme.
- Accessibility helpers live in one package, `@gitlab/frontend-tests/a11y`, and every layer imports them from it.
- `makeAxeBuilder()` cannot exclude elements. Rules are waived only through the [exclusion registry](#exclusion-registry), per rule and per selector, never with a wildcard.
- Expired exclusions follow the test quarantine process. Stale exclusions are reported and queued for removal.
- Time to fix, extensions, approvals, ownership and reporting follow the [policy](#policy), which is proposed and open for comment.
- Keyboard navigation is tested manually. Focus management is tested in browser-driven tests.
- The `@gitlab/frontend-tests/a11y` helpers live in the test package and are reviewed by accessibility specialists.

## Consequences

- Unit tests alone do not provide adequate accessibility test coverage. They must be paired with integration and browser tests for composed modules, unique pages and UI states. These might include modal dialogs, menu drawers, or other significant layout changes.
- Accessibility test coverage will increase at the component, module and page level. This will identify regressions sooner and reduce the number of accessibility issues in production over time.
- Product teams will need to own their exclusions. They will coordinate with the Design Expressions team, other Product teams, and the Accessibility Engineer to fix issues that require exclusions.
- Waiving a rule is a deliberate change to a reviewed file, with an issue and an expiry date, instead of an `exclude` in a test.
- Colour contrast regressions are not caught by automated tests. Design reviews own them.
- The policy cannot be fully enforced until the expiry job, the weekly summary and the `accessibility-exclusion` label exist.
- As the platform evolves, new accessibility needs will come up. Teams involve accessibility specialists early, and later amendments extend this record.

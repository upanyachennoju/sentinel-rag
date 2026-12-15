---
title: "MFE Platform ADR 011: Internationalization"
description: "How a micro-frontend authors its strings, keeps the monolith's translations when code moves out of it, round-trips through Crowdin, ships translations inside each version, and controls who can change them."
creation-date: "2026-11-16"
authors: ["@rfrederico"]
toc_hide: true
---

## TL;DR

Each MFE owns its strings in vue-i18n catalogues instead of using gettext, so a string
change ships with the MFE and never waits on a monolith release. Developers write the
English inline in `t()`, as with gettext, and a script extracts it into `locales/en.json`.
To get those strings translated, all MFEs share their own Crowdin project, `gitlab-mfes`,
and leave the monolith's `gitlab-ee` project alone.

CI jobs in each repository push new strings to Crowdin and bring translations back as a
merge request, because Crowdin's built-in integration can't clean up what it exports. When
code moves out of the monolith, its strings keep the translations they already had there,
matched by msgid.

Every MFE version bundles its own translations, so air-gapped instances work and nothing is
fetched at run time. They ship in the next version a team tags. Control over who can change
translations tightens in steps, each before more people or repositories can write them. Who
translates strings written for an MFE is still open with the localization team.

## What it looks like for a developer

You write the English inline and pass it to `t()`, as you would with `s__()`:

```vue
<script setup>
import { useI18n } from 'vue-i18n';

const { t } = useI18n();
</script>

<template>
  <p>{{ t('Hi {name}, how can I help?', { name }) }}</p>
</template>
```

`pnpm i18n:extract` writes the English into `locales/en.json`, which you commit with your
change. `check-translations` fails when it is out of date with the code. Crowdin writes the
other `locales/<locale>.json` files.

Once your merge request lands on `main`, `push-translations` sends the changed `en.json` to
the `gitlab-mfes` Crowdin project. On weekdays, `pull-translations` brings back whatever has
been translated as a merge request, and the translations ship in the next version your team
tags. Until a string is translated, users see the English.

When you move code out of the monolith, you run `pnpm i18n:port` instead of rewriting it by
hand. The codemod turns `s__('DuoChat|Close chat')` into `t('DuoChat|Close chat')`, keeping
the gettext msgid as the key. Then you run the manual `bootstrap-translations` job on a
protected branch. It looks up each msgid in the monolith's `locale/*/gitlab.po` and imports
the translations, so the ported UI is translated on the day it ships. A string you write for
the MFE gets a monolith translation only if its English is already a msgid there
(decision 4). Otherwise it waits for a translator (decision 7).

You don't set up any of this CI yourself. The translation jobs move into the platform CI
template in `@gitlab/frontend-config` ([ADR 004](004_packages_group_and_shared_setup.md)),
which `mfe-scripts create --into` wires into every new MFE ([ADR 010](010_scaffolding.md)),
so a new MFE only needs its `locales/en.json` and `crowdin.yml`. That move is proposed, not
validated (decision 6): today the jobs run only in the `gitlab-mfe` repository.

## Context

The monolith translates its UI with gettext. Ruby tooling extracts `__()`, `s__()` and
`n__()` calls into `locale/gitlab.pot`, and
[`crowdin-translation-sync`](https://gitlab.com/gitlab-org/frontend/crowdin-translation-sync)
round-trips it with the `gitlab-ee` Crowdin project (288872). The localization team owns
that project and its tooling.

None of this reaches an MFE. A string that lives only in an MFE repository never lands in
`gitlab.pot`, so nobody translates it. Routing MFE strings through the monolith would tie
every string change to a monolith release, which is exactly the coupling the
[design document](../_index.md) wants to remove.

The Duo Chat MFE built and validated a pipeline for this in
[`gitlab-org/frontend/gitlab-mfe`](https://gitlab.com/gitlab-org/frontend/gitlab-mfe),
with the localization team. This ADR proposes it as the platform default.

- How to use it: [`docs/i18n.md`](https://gitlab.com/gitlab-org/frontend/gitlab-mfe/-/blob/main/docs/i18n.md)
- Tracking and end-to-end validation: [work item 602651](https://gitlab.com/gitlab-org/gitlab/-/work_items/602651)
- Localization team decision: [localization-team work item 916](https://gitlab.com/gitlab-com/localization/localization-team/-/work_items/916)
- AI pre-translation from specifications: [localization-team work item 920](https://gitlab.com/gitlab-com/localization/localization-team/-/work_items/920)

### Where it stands (2026-11-16)

- `gitlab-mfes` (923421) is public, with the 26 non-English languages the monolith renders.
- Duo Chat has 257 strings, 230 ported from the monolith. 11 locales have 168 or more
  translated, the other 15 have 59 or fewer.
- The scheduled pull has been opening and merging translation MRs since 2026-08-31.
- Most translations came from the monolith import or Translation Memory (TM) matches. On
  2026-11-01 a community translator joined and translated 183 Traditional Chinese strings,
  so `zh-TW` is at 100%. As of 2026-11-17 the project has five members, two of them
  translators for all 26 languages: the vendor contact and that community translator.

### Constraints

- **Independent release.** A string change ships with the MFE, not the monolith.
- **Air-gapped.** Translations travel with the code. We can't assume an instance reaches
  Crowdin at run time.
- **Immutable versions.** A translation update is a new version
  ([ADR 003](003_module_carried_packaging_and_serving.md#1-one-source-protocol-for-every-surface)).
- **Polyrepo.** It has to work per repository, not only in the `gitlab-mfe` monorepo
  ([ADR 001](001_tooling_repository_strategy.md#mfe-application-code-open)).
- **`gitlab-ee` is not ours.** Its sync and webhooks must keep working as they do.
- **One viewport.** An MFE renders next to monolith UI, so the same words should translate
  the same way in both.
- **Locale codes.** The host passes `Gitlab::I18n` codes (`pt_BR`, `es`), not BCP 47 tags,
  as `preferences.locale` in [ADR 006](006_mount_contract.md).

## Decisions

### 1. Each MFE owns vue-i18n catalogues, keyed by their English

Each MFE, and each shared package with strings, has a flat `locales/en.json`. Components
call `t()` or `useI18n()` from [vue-i18n](https://vue-i18n.intlify.dev/) 11, with the
English as the key, so a template reads as the copy it renders.

```json
{
  "Send": "Send",
  "Hi {name}, how can I help?": "Hi {name}, how can I help?",
  "DuoChat|Close chat": "Close chat"
}
```

- `pnpm i18n:extract` writes `en.json` from every literal `t()` call, and
  `check-translations` fails when it is out of date. The PoC's scanner does this for ported
  keys today; it is widened to every key.
- Nobody edits a locale file by hand. Crowdin writes the other locales.
- Namespaces are optional, for when the same English means two things in one MFE
  (`Status|Open` next to an `Open` button). Ported strings keep theirs, because decision 4
  matches the exact msgid.
- `pnpm i18n:port` rewrites `s__()` to `t()` and `n__()` to pipe plurals. New plurals use
  the whole pipe message as the key: `t('{count} item | {count} items', count)`. Plural
  rules follow gettext's form order, so imported plurals pick the same form as in the
  monolith.

We picked it because it's Vue 3 native, Crowdin's `i18next_json` parser protects
`{placeholders}` from translators, and developers keep gettext's workflow: copy written
inline and extracted by a script.

The costs we accept:

- A second i18n API next to the monolith's.
- Editing the English makes a new key, so the string loses its translations, as with
  gettext. Pre-translation applies only 100% TM matches.
- Keys aren't type-checked: a mistyped key becomes a new English string, not a compile
  error. Dynamic keys (`t(label)`) can't be extracted and need a lint rule.
- Crowdin shows a pipe plural as one opaque string. A Ukrainian or Polish translator sees
  two English forms and has to type all four of their language's forms into one line, in
  gettext's order. The CI check only compares the count with `en.json`'s two, so it warns on
  a correct four-form translation and passes a wrong two-form one. What a translator sees in
  Crowdin is untested. That test, and a check that knows each locale's number of forms, come
  before the first MFE-only plural ships.
- `sprintf` escaped parameters, `t()` does not. Ported strings with parameters must stay out
  of `v-html` and `v-safe-html`. The codemod flags the risky files.

Alternatives:

- **camelCase keys in a hand-edited `en.json`**, the PoC's first rule. Keys are
  type-checked and editing the English keeps its translations, but templates stop reading as
  the copy and ported strings need a second key style anyway. The PoC barely used it: Duo
  Chat's 27 camelCase keys all belong to its demo shell.
- **gettext in the MFE (Jed + PO files).** Same API as the monolith, but Jed is unmaintained
  since 2015, extraction is Ruby tooling in the monolith, and it still needs its own Crowdin
  sync. The repository is what makes the pipeline separate, not the file format.
- **Host-injected translations** (the `@gitlab/ui` / `@gitlab/duo-ui` model, through
  `setConfigs({ translations })`). No new pipeline, but every string waits for a monolith
  release, and a newer MFE on an older self-managed monolith renders new strings in English.
  It also duplicates every string and adds a payload to the mount contract.
- **ICU MessageFormat (FormatJS).** Nicer plurals in Crowdin, but a third syntax and not
  tested against our setup.

### 2. One Crowdin project for every MFE, separate from `gitlab-ee`

We started out planning to share `gitlab-ee`: one translator community, reports the
localization team already runs, and no new project to administer. Crowdin support and the
localization team's audit talked us out of it:

- Connecting a second repository switches every integration in the project to namespaced
  branches. `crowdin-translation-sync` passes `--branch master`, which would then create a
  second copy of `gitlab.pot` for translators.
- New translations go to the default TM only, so MFE strings would pollute TM 82641
  (611,369 segments) with no way to scope them.
- Webhooks can't be scoped by path, so both pipelines would fire on MFE files.
- `exportApprovedOnly` is on there, and our import doesn't approve.
- It wouldn't even reuse the monolith's translations: `DuoChat|Delete this chat` with
  `%{name}` never matches `Delete this chat` with `{name}`.

So all MFEs share `gitlab-mfes` (923421):

| Setting | Value | Why |
| --- | --- | --- |
| Default TM | 738983, 2,306 namespace-stripped segments from the monolith's PO files | MFE translations land here, not in 82641 |
| Read-only TMs | 82641 (`gitlab-ee`) | Generic strings (`Send`, `Project`) match the monolith |
| Glossaries | 532447 | 71952 is unassigned while the localization team cleans it up |
| `exportApprovedOnly` | off | The import doesn't approve. The MR is the review, until decision 8 moves it |
| `skipUntranslatedStrings` | on | Otherwise an export writes English into every catalogue |
| `useGlobalTm` | off | Keeps the TM set explicit |
| Target languages | the 26 the monolith renders, without `en` | Anything else is a catalogue nothing loads |

The downsides:

- Members and proofreader rights need setting up again, vendor-managed languages included.
- The localization tooling only reads `gitlab-ee` today. `contributions.py`, `comments.py`
  and `context.py` need extending, and `gitlab-string-search` misses MFE strings.
- Crowdin tokens can't be scoped to a directory, so any repository with a token can
  overwrite another's files (decision 8).

We also considered **one project per MFE**. It isolates credentials, but repeats all the
setup above for every MFE and splits translators across projects.

### 3. CI jobs sync with Crowdin

| Job | When | What |
| --- | --- | --- |
| `check-translations` | catalogue or source changes | Fails when `en.json` is out of date with the code, on dropped or invented `{placeholders}`, on unknown locales, and on HTML in a translation (decision 8) |
| `push-translations` | `main`, when an `en.json` changed | `crowdin push sources` |
| `bootstrap-translations` | manual, protected branch | Imports the monolith's translations of ported strings (decision 4) |
| `pull-translations` | weekdays, scheduled | Pulls, normalizes, validates, opens a translation MR |

The jobs discover every package with a `crowdin.yml`, so a new MFE needs no pipeline change.
Running our own jobs lets us post-process each pull (`normalize-locales.mjs` drops empty
values, stale keys and unknown locales) and review it as an MR.

What it costs us:

- The repository holds a Crowdin token and a GitLab token that can push and open MRs, until
  decision 8 moves the Crowdin token to a central job.
- Protected variables don't reach MR pipelines, so the bootstrap runs on a protected branch.
- `changes:` is always true on schedules, so scheduled jobs need extra guards.

**Crowdin's GitLab integration** needs no CI and no tokens in the repository. We tried it
once and deleted it:

- It commits Crowdin's raw export, which for `i18next_json` means empty values for
  untranslated keys. vue-i18n renders those as blank instead of falling back to English,
  and there's no hook to post-process.
- It writes sources to its own Crowdin branch while the CLI writes to the root. We ended up
  with 54 strings for a 27-key catalogue.
- Its config parser ignores YAML anchors, so we got `de_DE.json` instead of `de.json`.
- No API to inspect or automate it.

The monolith landed on a pipeline for the same reason: it needs post-processing an
integration can't host. A Crowdin Custom Exporter could change that, but it's a much bigger
piece of work.

Extending **`crowdin-translation-sync`** to MFE repositories would centralize credentials,
but it's built around `gitlab.pot` and one target repository, and would need write access to
every MFE repository. We didn't try it.

### 4. Ported strings keep the monolith's translations

Code moving out of the monolith is usually translated already. A key is ported when it is a
msgid in the monolith's `gitlab.pot`, and `bootstrap-translations` imports the monolith's
translation of that exact msgid, plurals included. Imports aren't approved in Crowdin; a
person reviews the MR diff, until decision 8 makes Crowdin approval the gate.

The PoC still decides "ported" by key shape: anything that isn't camelCase. With English
keys everywhere, every key would look ported, and a bootstrap run would overwrite or delete
translators' work on MFE-only strings. The `gitlab.pot` rule needs to land in the PoC first.

The monolith stays authoritative for ported strings: the next run replaces a different
translation in `gitlab-mfes` with the monolith's, so a translator who wants to change one
changes it in `gitlab-ee`. A new string whose English is already a monolith msgid (`Send`)
counts as ported and follows the monolith the same way. The import never deletes: when the
monolith has no translation, it leaves what `gitlab-mfes` has. The PoC still deletes. Run
against the monolith's default branch on 2026-11-19, it would replace 36 of the 183
Traditional Chinese translations from 2026-11-01 and delete 4.

The hand-off needs no extra step. The bootstrap job reads `gitlab.pot` on every run, so once
the monolith deletes a msgid, the key stops being ported. The job then leaves its
translations alone, and `gitlab-mfes` holds the only copy. Nothing reports it, because only
a bootstrap run sees it (open question 8).

Matching on msgid means a ported surface ships translated on day one, with the same words as
the monolith around it. The cost: the job pushes the branch's `en.json` before the MR
merges, so translators see strings early.

Alternatives:

- **Convert PO files to JSON and commit them.** Our first plan, and simple, with no Crowdin
  calls. But Crowdin never sees those translations, so the next pull drops them.
- **Pre-translate from the TM by English text.** It would also cover strings that have no
  msgid. On the first run, 201 values differed from the monolith (German
  `MergeRequest|Approved` came back `Akzeptiert` instead of `Genehmigt`), and 712 came from
  unrelated surfaces. Still available behind a variable, off by default.

### 5. Translations ship inside each version

Each locale is a lazily loaded chunk of the MFE build. On mount, the MFE loads the host
locale's catalogue plus those of the shared packages it uses. Missing keys fall back to
English one at a time.

A translation MR is not a release. Translations ship in the next version the team tags, as
any other change on `main` does. Applications release from a tag
([ADR 007, decision 2](007_marketplace.md#2-producers-release-in-their-own-projects-the-marketplace-pulls)),
so a bot-authored translation MR needs no release metadata.

This works air-gapped, keeps versions immutable, adds no CSP origin, and pinning a version
pins its text. The cost is latency: a Crowdin fix waits for the translation MR to merge, for
a tag, and for the marketplace lock MR review. The tag has no bound, and on a quiet MFE it
can take weeks. A fast path removes those waits in stages, each only once its replacement
gate exists:

1. **Now:** translations ship in the next tagged version, and `check-translations` rejects
   HTML (decision 8).
2. **Once Crowdin approval is the gate** (decision 8, step 3): bot translation MRs that touch
   only non-`en` catalogues auto-merge, and when nothing but translations has landed since
   the last tag, a bot tags a translation-only version. ADR 007 requires the tag to equal
   the package's own version, so the bot first commits a version bump, which an approval
   policy like ADR 004's sends to a human. With ADR 004's `0.0.0-dev` placeholder it would
   be just a tag.
3. **If ADR 007 enables auto-merge:** catalogues ship as JSON files, and `discover`
   auto-merges a lock MR whose only changed files are catalogues. A JSON file can be checked
   as a flat map of strings, a JS chunk can't be proven to hold only messages. The build
   precompiles messages for vue-i18n's runtime-only build, so raw JSON needs the message
   compiler in the bundle, or precompiled messages saved as JSON. That needs a spike.

Alternatives:

- **Crowdin's over-the-air delivery.** Fixes reach users without a release, but it's a
  third-party origin at run time, unreachable when air-gapped, text that changes after
  release, and no review step.
- **A translation pack versioned apart from the code.** It skips the code release, but adds
  a second artifact type to every resolution in ADR 003 and ADR 007, and a pinned version
  would no longer pin its text.
- **Serving from the monolith** has the same problems as host injection in decision 1.

### 6. Other repositories get the pipeline from platform tooling

Proposed, not validated. The PoC runs in one repository.

- `mfe-scripts create --into` ([ADR 010](010_scaffolding.md)) writes `locales/en.json` and `crowdin.yml`, and wires in the platform CI template at a
  pinned ref.
- The translation jobs move into that template, which ships in `@gitlab/frontend-config`
  ([ADR 004](004_packages_group_and_shared_setup.md)).
- Each repository pushes under a top-level directory named after its GitLab project path,
  so no two repositories write the same file. The PoC's paths predate this.
- Strings shared by several MFEs live in the package that owns them. The PoC merges
  workspace packages' catalogues at build time. npm packages aren't handled yet.

Where the Crowdin credentials live is decision 8.

### 7. Who translates new MFE strings: open, the localization team's call

Decision 4 covers ported strings. New strings have no translator yet. The options from
localization-team work item 916:

- **Community translators in Crowdin.** The real pool for product UI, but coverage is thin
  in many languages, the project needs members again, and involving the community is a
  conversation with Contributor Success.
- **Crowdin AI pre-translation** after the TM. The pipeline already calls the endpoint with
  `method: "tm"`; switching to `method: "ai"` is small, and an AI provider is already
  configured. It fills languages the TM can't (Bulgarian and Filipino have 4 strings each).
  The catch: the prompt lives in Crowdin's UI, not in git, with no review or history.
- **AI driven from specifications in git.** The rules are reviewed in merge requests. The
  localization team's
  [agentic translation harness](https://gitlab.com/gitlab-com/localization/agentic-translation-harness)
  works this way: it reads the termbase and translation rules from
  [GDATP](https://gitlab.com/gitlab-com/localization/gitlab-duo-agent-translation-platform)
  and posts unapproved suggestions to Crowdin. It has run daily on Ukrainian strings in
  `gitlab-ee` since 2026-11-16, and would need extending to `gitlab-mfes`.

On 2026-09-01 the localization team leaned towards Crowdin AI for now, with specifications
next. On 2026-11-17 they closed
[work item 920](https://gitlab.com/gitlab-com/localization/localization-team/-/work_items/920)
and named the harness as the likely route for MFE strings. The decision is still open and
will be recorded in
[work item 916](https://gitlab.com/gitlab-com/localization/localization-team/-/work_items/916).

Whichever route wins, the pipeline doesn't change: everything writes to Crowdin and comes
back through `pull-translations` and the same checks, with Crowdin approval as the gate
(decision 8, step 3).

### 8. Control over translations tightens in three steps

Vue escapes `{{ t() }}`, so a bad translation can't run script, but it can show misleading
copy, or a link where a string reaches `v-safe-html`. It is same-origin text users trust,
and the marketplace lock MR reviews digests, not strings. Today any repository with the
Crowdin token can overwrite another's files (decision 2), and `gitlab-mfes` exports
unapproved translations, so the only review is whoever merges the translation MR. The
localization team doesn't expect developers to review translations.

Each step lands when the change that makes it necessary arrives:

1. **Now:** `check-translations` rejects `<` and `>` in translations, as the monolith's
   `PoLinter` does. The PoC doesn't check this yet.
2. **Before a second repository joins:** a central job holds the only Crowdin token and
   opens translation MRs in each repository, as `crowdin-translation-sync` does for the
   monolith. It follows ADR 007's model, where producers hold no credentials, and costs an
   owner plus a bot with Developer access to every MFE repository.
3. **Once anyone but the monolith import writes translations** (decision 7): Crowdin
   approval becomes the gate. `exportApprovedOnly` goes on, and the decision 4 import
   approves what it imports, including translations that already match the monolith's, or
   those stop shipping. Other translations ship once a proofreader approves them.

Step 3's trigger has been met. A community translator has written in `gitlab-mfes` since
2026-11-01, and their 183 Traditional Chinese translations shipped through a translation MR
on 2026-11-03 with no other review. The project is public, so any Crowdin user can join as
a translator, and it has no proofreaders yet. The localization team decides when
`exportApprovedOnly` goes on, in
[work item 916](https://gitlab.com/gitlab-com/localization/localization-team/-/work_items/916).
When it does, Traditional Chinese keeps the monolith's translations of ported strings, and
the rest renders in English until a proofreader approves it.

Alternatives:

- **A token per repository, indefinitely.** Simple, but every repository can write every
  other repository's files.
- **One Crowdin project per repository.** It isolates through Crowdin's own boundary, but
  repeats members, proofreaders, TM, glossaries and every localization report for each MFE.

## Discussion with the localization team

Full thread in localization-team work item 916. The short version:

- **2026-08-27.** @rfrederico asked Crowdin support about sharing `gitlab-ee`. They flagged
  the branch rename and recommended a separate project. @opysaryuk recorded the decision and
  `gitlab-mfes` was created the same day. The first import ran with no translator involved.
- **2026-09-01.** @opysaryuk reported the pipeline live with two defects: duplicate source
  strings (fixed by deleting the integration, decision 3) and a Spanish translation needing
  a native check. They framed routing as rules in git versus a prompt in Crowdin, and opened
  work item 920.
- **2026-09-02.** @mchrastek-ext noted that the AI translation script, `crowdin-automation`
  and `gitlab-string-search` all need to learn about the second project.
- **2026-09-09.** The localization team's
  [FY27 roadmap](https://gitlab.com/groups/gitlab-com/localization/-/work_items/171) puts
  product UI translation third, including rethinking Crowdin for MFEs.
- **2026-11-17.** The localization team closed work item 920 and named the agentic
  translation harness as the likely route for MFE strings (decision 7).
- **2026-11-18.** The reworked roadmap, for FY27 Q4 and FY28 H1, lists this ADR under
  goal 10, product UI in multiple languages, with the architecture decisions due in Q4
  FY27.

## Consequences

- Every MFE has `locales/en.json` and `crowdin.yml` and calls `t()` with the English.
  Ported code goes through the codemod.
- The PoC needs five changes: widen the extractor to every key, decide "ported" by
  membership in `gitlab.pot`, stop the import deleting translations, reject HTML in
  translations, and check plural form counts per locale.
- Product UI lives in two Crowdin projects. Extending the localization tooling to the second
  is the localization team's to schedule.
- Source strings count against GitLab's shared Crowdin plan. A ported string counts twice
  while the monolith keeps its copy.
- On a quiet MFE, translations wait on `main` until someone tags, until decision 5's bot
  tag exists.
- The central Crowdin job needs an owner before a second repository joins (decision 8).
- `@gitlab/duo-ui` keeps host injection while the monolith consumes it. Inside the MFE, its
  348 keys render in English until a bridge passes vue-i18n messages into
  `setConfigs({ translations })`
  ([work item 612825](https://gitlab.com/gitlab-org/gitlab/-/work_items/612825)). Any
  library shared between the monolith and MFEs has the same gap.
- Plurals stay a translator burden for languages with more than two forms.

## Open questions

1. Who translates new MFE strings (decision 7)? Owner: localization team (@opysaryuk),
   recorded in work item 916.
1. When does Crowdin approval become the gate, and who proofreads (decision 8, step 3)?
   Owner: localization team (@opysaryuk), recorded in work item 916.
1. Who owns the central Crowdin job (decision 8, step 2)?
1. Do applications commit their version, as ADR 007 requires, or keep ADR 004's
   `0.0.0-dev` placeholder? That decides whether a bot can tag a translation-only version on
   its own (decision 5, step 2).
1. Would a catalogue-only lock MR be acceptable as ADR 007's first auto-merge case
   (decision 5, step 3)?
1. Do we assign glossary 71952 once it's cleaned up?
1. Who extends the localization tooling to `gitlab-mfes`, and when?
1. Should anything report a hand-off, now that only a bootstrap run sees it (decision 4)?
   Owner: UI platform team, since the bootstrap job ships in the platform CI template
   (decision 6).

---
title: "GitLab Secret Detection Validity Checks ADR 007: Evaluate extracting validity checks from the monolith"
description: "ADR recording that validity checks run in the monolith today and that we are evaluating how to extract them. The Secret Detection team will own them, including on-call, once they are extracted. Adds to ADR 004."
---

## Status

**Accepted**

This ADR records the direction and the evaluation. It does not choose an extraction shape.
That choice will be made in a later ADR, after the [spike](https://gitlab.com/gitlab-org/gitlab/-/work_items/618762) produces a recommendation.

## Summary

Validity checks run in the GitLab monolith today based on previous [design decisions](004_use_direct_partner_api_calls.md) that were made based on the infrastructure limitations at the time. Since then, the [Theseus platform](/handbook/engineering/architecture/design-documents/theseus_platform_vision/) has been created to allow for modular services outside of the monolith.

In addition to this, GitLab has also moved to a modular service model for new features. Work in the monolith is limited to fixes, improvements to existing features, reliability, scalability, and cost. Feature teams own their services from first commit to production, including on-call.

We are therefore evaluating a path to extract validity checks out of the monolith, which the Secret Detection team will own. This ADR adds to ADR 004, which remains an accurate record of why validity checks were built in the monolith.

## Context

Validity checks are an existing feature, so keeping them in the monolith is still allowed. But the feature is growing. Today it covers 46 vendors and 69 token types. The plan is to cover more. See the [vendor expansion epic](https://gitlab.com/groups/gitlab-org/-/work_items/20343) for the direction. A larger feature that depends on the monolith's release and on-call processes does not fit the direction above. We want to know what extraction takes.

[ADR 006](006_map_token_types_directly_to_verifiers.md) already keeps the verifier classes free of ties to models, workers, or other monolith state. That keeps extraction possible. The vendor definitions are declarative: each one records the endpoint, the auth style, and the status-code mapping. That knowledge stays useful whichever shape we choose.

## Decision

1. Validity checks stay in the monolith until a later ADR chooses an extraction shape that supports our design requirements. Until then, the design in ADR 004 and ADR 006 remains the implementation.
1. We will complete an evaluation of the extraction shapes. The primary candidate is a modular component on the Theseus platform, and the baseline for comparison is a Ruby gem. The result will be presented as a follow-up ADR.
1. **The evaluation must answer these questions:**
   - What additional infrastructure is required, such as a queue or a persistence layer? The [spike](https://gitlab.com/gitlab-org/gitlab/-/work_items/618762) found that the earlier SDRS attempt (ADR 003) stalled on the lack of a queue.
   - Does the chosen shape work across all deployment models: GitLab.com, GitLab Self-Managed, and GitLab Dedicated?
   - What does the review and release workflow look like for each new vendor?
   - What other refactors are needed in order to enable faster/flexible development of new checks (i.e. file-based checks instead of class-based checks)?
   - What are the security implications of extracting the validity checks from the monolith? What are the risks and mitigations?
1. The Secret Detection team owns validity checks, including on-call, once they are extracted. Until then, the SRE on-call support that ADR 004 lists stays in place. After extraction, it no longer applies. SRE continues to provide platform and infrastructure support.

## Consequences

### Benefits

If extraction goes ahead, we expect these benefits. They apply mainly to the partner-token path, and they depend on the answers to the questions above.

1. **Faster development of new checks.** Vendor checks follow a fixed pattern, and the vendor expansion epic adds many more. A service built for this one job shortens the path from a finished check to a released one.
1. **Releases independent of the monolith on GitLab.com.** On GitLab.com, a fix to one vendor check ships on its own schedule. It does not wait for the monolith release process. This holds for GitLab.com only. Self-Managed keeps bundled monthly releases, and GitLab Dedicated updates in its maintenance window. A fix still waits for those releases there. See [Theseus ADR 004](/handbook/engineering/architecture/design-documents/theseus_platform_vision/decisions/004_independent_vs_bundled_releases/).
1. **Isolation from third-party API failures.** Slow vendor APIs, failing vendor APIs, and retries stop competing with other background work in the monolith. Bursts of verification jobs stop competing too.
1. **Independent scaling, rate limiting, and SLOs.** The feature has dozens of per-project, per-vendor rate limits and calls APIs that we do not control. A separate service can scale and rate limit for this workload alone. It gets its own SLOs, error budget, and cost view. In the monolith, the work shares Sidekiq capacity and error budgets with everything else.
1. **Reuse beyond Rails.** A service with its own API can serve callers outside the monolith. Examples are other Secret Detection features, IDE and firewall contexts, and agents.

### Drawbacks

If extraction goes ahead, we accept these drawbacks.

1. **Moving to Theseus means a rewrite as a new component.** Theseus is for new modular components. It has no supported path for existing monolith code yet. Legacy extraction is paused, and Ruby is deferred. A move to Theseus therefore means rewriting the verifiers in Go or Rust as a new component. The Ruby verifier classes do not carry over. The declarative vendor definitions can carry over, but the spike has not yet shown that the generator can emit Go clients. A Ruby gem, the comparison baseline, needs no rewrite. See [Theseus v1 overview: Not in v1](https://gitlab.com/gitlab-org/theseus/theseus/-/blob/main/docs/platform/v1-overview.md#not-in-v1).
1. **Rate limiting must be rebuilt or shared.** A service must copy the rate limits or depend on the monolith for them.
   - The feature has dozens of per-project, per-vendor rate limits in the monolith's rate limiter.
   - The raw-token API adds its own limits: a cap per request, and separate per-user and per-namespace-and-vendor limits that stay apart from the per-project limits. The per-user and per-namespace limits are in review at the time of writing, in [merge request 274120](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/274120). An extracted service must carry both sets.
   - The Lab Bench chassis has no outbound rate limiting today. See [work item 118](https://gitlab.com/gitlab-org/lab-bench/bench/-/work_items/118).
   - Retries on rate limits can stay as delayed Sidekiq jobs in the monolith, with Rails calling an extracted verifier service. This does not block extraction. Moving the retries out of Rails needs a background job system for Theseus services. Theseus plans one as part of AutoFlow, around mid-2027, and only for customers who run Kubernetes. See the [Sidekiq to AutoFlow migration issue](https://gitlab.com/gitlab-org/architecture/autoflow/design-doc/-/work_items/1) for AutoFlow's plans for background work.
1. **No full migration until every customer segment is supported.** Validity checks are a GA feature. We cannot fully migrate until the new shape supports GitLab.com, GitLab Self-Managed, and GitLab Dedicated. Self-Managed reach on the Theseus platform is through Omnibus Adjacent Kubernetes (OAK), where the customer brings Kubernetes. Omnibus-only customers get nothing. For them, moving the feature out of Omnibus is a breaking change. GitLab removes features in a major release, and a breaking change needs an approved exception that is requested at least six months before the removal. The next major release is 20.0, scheduled for May 20, 2027. The monolith implementation stays in place until all segments are supported. See the [maintenance policy](https://docs.gitlab.com/policy/maintenance/) and the [deprecation guidelines](https://docs.gitlab.com/development/deprecation_guidelines/).
1. **GitLab tokens stay in Rails.** GitLab token types live in several monolith tables and need the monolith's token secrets. A service cannot read the monolith database. It calls Rails for each GitLab token. This adds a network hop and keeps a dependency on Rails. The spike keeps this path in the monolith.
1. **The verdict write-back stays in Rails.** The service must still write each result to the token status of the finding in the monolith database. This needs a callback or a results event. The choice is open in [issue 618763](https://gitlab.com/gitlab-org/gitlab/-/work_items/618763). Either way, it adds a failure mode and a question of consistency between the two systems.

## References

1. [ADR 004: Use direct partner API calls instead of SDRS](004_use_direct_partner_api_calls.md)
1. [ADR 006: Map token types directly to verifier classes](006_map_token_types_directly_to_verifiers.md)
1. [Spike: evaluate extracting validity checks from the monolith, issue 618762](https://gitlab.com/gitlab-org/gitlab/-/work_items/618762)
1. [Vendor expansion epic 20343](https://gitlab.com/groups/gitlab-org/-/work_items/20343)
1. [Theseus platform vision design document](/handbook/engineering/architecture/design-documents/theseus_platform_vision/)

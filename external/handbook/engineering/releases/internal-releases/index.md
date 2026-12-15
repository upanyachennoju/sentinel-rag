---
title: "Internal Releases"
---

## Internal Release Policy

> [!IMPORTANT]
> All internal releases for critical bug fixes require a [Feature Change Lock (FCL)](/handbook/engineering/#feature-change-locks)
> and a [post-release review](/handbook/engineering/infrastructure-platforms/incident-review/).
>
> All internal releases for critical security vulnerabilities strongly encourage participation in the
> post-release SIRT/PSIRT retrospective, and require a [Root Cause Analysis (RCA)](/handbook/security/root-cause-analysis/) in the
> cases described under [Post-release](#post-release).

Internal releases adhere to the same policy requirements as [patch releases](/handbook/engineering/releases/patch-releases/#patch-release-overview-and-policy):
they are limited to critical bug fixes and security patches only. Internal releases do not contain new features, feature flag changes, or
incomplete work, nor may be used for testing purposes.

For the general release policy framework including ownership, exception process, and escalation paths, see the [Release Policy](/handbook/engineering/releases/#release-policy) section.

## Internal release overview

Internal releases are private GitLab releases for our single-tenant SaaS instances. They remediate high-severity issues
(S1 or S2) on Dedicated instances:

* As quickly and efficiently as on GitLab.com
  ([SLA driven](/handbook/security/product-security/vulnerability-management/sla/#vulnerability-management-slas-and-labels))
* Without disclosing vulnerabilities before a public patch release
* Without introducing version gaps in the public packages

Internal releases are performed according to a specific criteria:

* Address S1 or S2 issues (bug or security vulnerabilities) that impact GitLab Dedicated availability. Lower severity issues
should be addressed via patch release.
* Target the current minus one (N-1) and current minus two (N-2) GitLab versions.
* Deliver fixes through a private channel before public disclosure.

If you need to fix a high-severity issue on Dedicated instances, follow the
[request process](#request-process) and the [internal release runbook for GitLab engineers](https://gitlab.com/gitlab-org/release/docs/-/blob/master/general/internal-releases/engineers.md).

### Relationship to Other Release Types

Internal releases follow the same process as [patch releases](/handbook/engineering/releases/patch-releases/) but serve a different purpose:

* Both use stable branches created during [monthly releases](/handbook/engineering/releases/monthly-releases/)
* Internal releases deliver fixes to GitLab Dedicated *before* public patch releases
* After an internal release, the same fixes are included in the next scheduled patch release for all self-managed customers

### Timeline

Internal releases have two phases with different time characteristics:

| Phase | Duration | Notes |
|-------|----------|-------|
| **Request** | Variable | Depends on issue severity validation and fix readiness |
| **Execution** | ~8 hours | Once an internal release has been requested, Release Managers can complete the release process |

The request phase includes:

* Issue detection and Dedicated severity assessment
* Fix development and validation on GitLab.com
* Backport preparation with passing pipelines

Only after these prerequisites are met can Release Managers begin the ~8 hour execution phase.

## Request process

Internal releases are reserved for S1 or S2 bugs and security vulnerabilities that impact GitLab Dedicated and cannot wait for the next scheduled patch
release. Because Dedicated is a GitLab SaaS environment, an S1 or S2 issue that affects it is always patched, so no separate approval is required.

> [!IMPORTANT]
>
> * **Critical bug fixes** require a [Feature Change Lock (FCL)](/handbook/engineering/#feature-change-locks)
>   and a [oost-release review](/handbook/engineering/infrastructure-platforms/incident-review/).
>   Neither is optional.
> * **Critical security vulnerabilities** strongly encourage participation in the
>   post-release SIRT/PSIRT retrospective, and require a
>   [Root Cause Analysis (RCA)](/handbook/security/root-cause-analysis/) in the cases described under [Post-release](#post-release).

### Criteria

An internal release is only produced when **all** of the following are true:

* The issue is an **S1 or S2** bug or security vulnerability impacting Dedicated.
* The fix targets the **N-1 or N-2** GitLab version.

Requests that don't meet these criteria are rejected. Release Managers may also decline any request that doesn't qualify. Pressure from
Customer Success, Sales, or other teams does not justify an internal release.

### How to request an internal release

1. Contact the [active Release Managers](/handbook/engineering/releases/release-managers/) and tell them which version (N-1 or N-2) needs the internal release.
   An internal release request issue is created automatically from the internal release process.
1. Identify the engineering team responsible for the affected area. This team is the DRI for preparing the fix and the N-1 and N-2 backports. For security
   vulnerabilities, only Release Managers can merge to the security repository.
1. Contact the Engineering Manager of that team and assign them to the request issue. They are the post-release owners (see [Post-release](#post-release)).
1. Release Managers build and deliver the internal release packages for Dedicated.
1. Once the packages are delivered, Release Managers assign the request issue
   to the owners of the post-release items (see [Post-release](#post-release)).

### Post-release

The engineering team responsible for the affected area is the DRI of the post-release items:

* **Bug fixes:** Complete a [post-release review](/handbook/engineering/infrastructure-platforms/incident-review/)
  to determine how the bug escaped detection and a [Feature Change Lock (FCL)](/handbook/engineering/#feature-change-locks). These are **mandatory**.
* **Security vulnerabilities:** Participate in the SIRT/PSIRT retrospective issue (**strongly encouraged**). If the vulnerability is tied to a product
  feature, the team that introduced it **must** complete an [RCA](/handbook/security/root-cause-analysis/), with no exceptions.
  * For vulnerabilities in upstream third-party code, an RCA is required only if a GitLab decision or delay contributed to the exposure, such as not
    applying an available fix or relying on an end-of-life dependency. Otherwise it is optional.

Internal releases approved outside this process set a precedent that undermines release stability and the reliability of GitLab Dedicated.

## Internal release process

An internal release moves through six phases, from identifying the issue to rolling out the packages on Dedicated.

![internal release overview](/images/engineering/releases/internal-releases/internal-release-overview.jpg)

* [Diagram source - internal](https://docs.google.com/presentation/d/1rI47asPEzIaAGZ6t4rQASv88jnJJ17y55k3yD9IVkVI/edit?usp=sharing)

1. **Request**: A high-severity issue is identified and the [request process](#request-process) starts. The internal release process
   automatically creates a request issue to track the release. The trigger depends on the issue type:
   * **Security vulnerability**: The SIRT team investigates and confirms the issue is S1 or S2.
   * **Critical bug**: The Dedicated team reports an S1 or S2 bug causing availability degradation.
2. **Prepare**: Release Managers start the initial implementation steps, and notify the [GitLab Dedicated Group](/handbook/engineering/infrastructure-platforms/gitlab-dedicated).
3. **GitLab.com remediation**: The team responsible for the vulnerability or bug prepares and merges the fix into the appropriate GitLab repositories,
   then ensures it is deployed to GitLab.com. For security vulnerabilities:
   * Only Release Managers can merge to the security repository.
   * The [PSIRT team](/handbook/security/product-security/psirt) validates the fix on GitLab.com before moving forward.
4. **Backports**: The responsible team prepares backports targeting the N-1 and N-2 stable branches.
   * Engineers ensure backports are reviewed and approved with green pipelines.
   * Engineers merge the backports into the stable branches once they're ready.
   * For security vulnerabilities, only Release Managers can merge to the security repository.
5. **Release**: Release Managers build the internal CNG images and Omnibus
   packages and upload them to the pre-release channel. Once the packages are
   delivered to Dedicated, Release Managers assign the request issue to the owners of the
   [post-release items](#post-release):
   * **Bug fixes**: Post-release review and FCL.
   * **Security vulnerabilities**: SIRT/PSIRT retrospective and, where required, an RCA.
6. **Final Steps**: The internal release packages are rolled out to GitLab single-tenant SaaS instances.
   * The GitLab Dedicated Group is notified about package availability.
   * A [Dedicated emergency maintenance](https://docs.gitlab.com/administration/dedicated/maintenance/#emergency-maintenance)
     process starts.

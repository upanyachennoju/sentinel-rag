---
title: "Rate Limiting"
description: "This page exists to consolidate GitLab Rate Limiting documentation into a single source of truth. It is intended to reflect the current state of our rate limits, with the target audience being Operators (SRE and Support team members)."
---

## Overview

Rate limiting is a critical feature in GitLab that enhances security and performance by restricting the number of requests users or IP addresses can make within a set timeframe. GitLab's approach to rate limiting helps prevent abuse, ensures fair resource allocation, and maintains system stability, effectively safeguarding against potential attacks and ensuring a reliable user experience.

Rate limited requests will return a `429 - Too Many Requests` response.

## Processes

- Changes to rate limits require a [Change Request](../change-management/#change-request-workflows).
- Request assistance for a user's application rate limiting settings with the [application rate limiting request template](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=request-application-rate-limiting).
- Request assistance for a user's Cloudflare or HAProxy rate limiting settings with the [rate limiting request template](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=request-rate-limiting).
- For internal teams seeking a bypass, please refer to the [Rate Limit Bypass Policy](/handbook/engineering/infrastructure-platforms/rate-limiting/bypass-policy/).

## GitLab Rate Limit Architecture

### GitLab.com

```mermaid
flowchart TD
    A[Internet]
    A -->|gitlab.com| D(Cloudflare WAF)
    A -->|customers.gitlab.com| F
    subgraph ide3 [Cloudflare WAF]
        D[gitlab.com zone]
        F[customers.gitlab.com zone]
    end
    A -->|*.gitlab.io| K
    A -->|registry.gitlab.com| N
    D --> G
    F --> H
    G[https + ssh]
    subgraph ide2 [GitLab]
        subgraph ide1 [HAProxy]
            N[registry_https]
        end
        H[nginx]
        K[pages kubernetes limits]
        K-->M[pages application limits]
        I["LabKit request rate limiter (Rack::Attack fallback)"]
        J["Gitlab::ApplicationRateLimiter (LabKit)"]
    end
    G --> I
    G --> J
```

### Cloud Connector

```mermaid
flowchart LR
  A[Internet]
  subgraph cf [Cloudflare WAF]
      E[cloud.gitlab.com zone]
  end
  subgraph G [GitLab]
    subgraph cc_be [CloudRun / GKE]
      F[Cloud Connector backends]
    end

    subgraph GKE
      C[gitlab.com]
    end

    subgraph AWS
      D[GitLab Dedicated]
    end
  end

  E --> F
  A -->|cloud.gitlab.com| E
  C -->|cloud.gitlab.com| E
  D -->|cloud.gitlab.com| E
```

Rate limits exist in multiple layers for GitLab.com, each boxed area above represents a place where rate limits are implemented.

### Limits

To minimise duplication, please see the following sources to determine the current active rate limits:

<table>
<tr>
<th>
Cloudflare
</th>
<td>

- GitLab.com:
  - [Cloudflare Dashboard](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/gitlab.com/security/waf/rate-limiting-rules)
  - [Base Cloudflare Rules Terraform](https://gitlab.com/gitlab-com/gl-infra/terraform-modules/cloudflare/cloudflare-waf-rules) shared with Dedicated.
  - [GitLab.com Cloudflare Rules Terraform](https://ops.gitlab.net/gitlab-com/gl-infra/config-mgmt/-/blob/main/environments/gprd/cloudflare-custom-rules.tf)
- Cloud Connector:
  - [Cloudflare Dashboard](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/cloud.gitlab.com/security/waf/rate-limiting-rules)
  - [Runbook + TF links](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/cloud_connector/README.md#rate-limiting)

</td>
</tr>

<tr>
<th>
Application
</th>
<td>

- [Application Settings](https://gitlab.com/admin/application_settings/network) (admin access only)
  - See `User and IP Rate Limits` and `Protected Paths`
- [Runbook: Rate limits in the Admin area](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/admin-area-limits.md), which maps each setting to its throttle name and LabKit cohort
- [GitLab.com Docs](https://docs.gitlab.com/user/gitlab_com/rate_limits/) (published manually), including the tier-aware [rate limits by plan](https://docs.gitlab.com/user/gitlab_com/rate_limits/#rate-limits-by-plan)

</td>
</tr>

</table>

### Bypasses

[Published rate limits](https://docs.gitlab.com/user/gitlab_com/#rate-limits-on-gitlabcom) apply to all customers and users with no exceptions.

Customers or internal teams seeking a bypass should refer to the [Rate Limit Bypass Policy](/handbook/engineering/infrastructure-platforms/rate-limiting/bypass-policy/).

## Traffic management Rate Limits

### Cloudflare

Cloudflare serves as our "outer-most" layer of protection, sitting at the network edge on inbound traffic. We use Cloudflare's standard DDoS (Distributed Denial of Service) protection plus [Spectrum](https://www.cloudflare.com/en-us/application-services/products/cloudflare-spectrum/) to protect git over ssh.

How rate limits are applied in Cloudflare:

<table>
<tr>
<th>
Gitlab.com Page Rules
</th>
<td>

- Configured by Terraform in [config-mgmt](https://ops.gitlab.net/gitlab-com/gl-infra/config-mgmt/-/blob/main/environments/gprd/cloudflare-pagerules.tf).
- URL pattern matching.
- Control Cloudflare's DDoS interventions and caching (e.g. bypasses, security levels etc).
- No rate limits configured by default, but they can be enabled when under an attack

</td>
</tr>
<tr>

<th>
Gitlab.com Rate Limiting
</th>
<td>

- Configured by Terraform in `config-mgmt` with [base limits shared with Dedicated](https://gitlab.com/gitlab-com/gl-infra/terraform-modules/cloudflare/cloudflare-waf-rules/-/blob/main/cloudflare-rate-limits.tf) and [GitLab.com specific ones](https://ops.gitlab.net/gitlab-com/gl-infra/config-mgmt/-/blob/main/environments/gprd/cloudflare-custom-rules.tf) rules.
- Covers a wide range of cases:
  - Global limits per `IP`
  - Global limits per `session` (cookies) or `tokens` (headers) can be used as rate counters to avoid IP scope false positives, e.g. many users behind a single IP, VPN.
- Endpoint-specific limits.
- Independent of application rate limits.

</td>
</tr>

<th>
Cloud Connector Rate Limiting
</th>
<td>

- Configured by Terraform (see [runbook links](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/cloud_connector/README.md#cloudflare)).
- Throttles requests from both end-user clients such as IDEs as well as GitLab Rails instances (GL.com, SM and Dedicated.)
- Limits are counted against any GitLab user's anonymous global user ID, regardless of where the request originates from.
- Primarily used to throttle consumption of non-horizontally scalable resources such as AI vendor limits.
- Can be configured for each Cloud Connector backend individually.

</td>
</tr>

</table>

**Note:** Cloudflare is _not_ application aware and does not know how to map to our users and groups.

Cloudflare is also responsible for applying the `X-GitLab-Rate-Limit-Bypass` header to a subset of requests from:

- Legacy customer IP rate limit bypasses
- Third party vendors with whom we have integrations
- Internal infrastructure

For a full list of conditions where the header will be applied, see [this configuration](https://ops.gitlab.net/gitlab-com/gl-infra/config-mgmt/-/blob/main/environments/gprd/cloudflare-transform-rules.tf).

Our [Cloudflare runbook](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/cloudflare/) contains more detail on configuring this layer of our infrastructure.

Changes to Cloudflare rate limits require a [Change Request](../change-management/#change-request-workflows), and should
be discussed with the [Production Engineering::Networking & Incident Management](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=request-rate-limiting) SRE team before implementing.

### HAProxy

The majority of GitLab's traffic management rate limits have been moved out of HAProxy and into Cloudflare (see this [confidential issue](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/24699) for more details).

However, HAProxy is still responsible for Registry rate limits, as that component is not fronted by Cloudflare. See [Registry](#registry) for more details.

Currently HAProxy also handles applying the `X-GitLab-Rate-Limit-Bypass` for a limited number of special paths. The list can be found [here](https://gitlab.com/gitlab-cookbooks/gitlab-haproxy/-/blob/master/templates/default/frontends/https.erb?ref_type=heads#L40-43), but there is [work underway](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/26205) to move this logic out into Cloudflare as well.

## Application Rate Limits

Application rate limits allow for more informed traffic management than Cloudflare, because the application knows who the requester is (user, deploy token, project, or plan).

GitLab has migrated its application rate limiting from Rack Attack to the [LabKit rate limiting SDK](https://gitlab.com/gitlab-org/ruby/gems/labkit-ruby/-/blob/master/lib/labkit/rate_limit/README.md).
LabKit request rate limiting has been [enabled by default](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/250401) since GitLab 19.3, and both application rate limiters now use LabKit, with counters in the rate limiting Redis instance:

| Mechanism | What it limits | Where it runs | Log message |
| --- | --- | --- | --- |
| [LabKit request rate limiter](#labkit-request-rate-limiter) | Volume of requests to groups of routes, by IP address or authenticated requester | Rack middleware, before the request reaches a controller or API endpoint | `Rate_Limit_Block` |
| [Rack::Attack fallback](#rackattack-fallback) | All throttles, for the requests that LabKit allows, when any LabKit cohort flag is disabled | Rack middleware, directly below the LabKit middleware | `Rack_Attack` |
| [ApplicationRateLimiter](#applicationratelimiter) | A single action, such as creating an issue or downloading a project export | Controller, API endpoint, service, or worker code | `Application_Rate_Limiter_Request` |
| [Plan limits](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/helpers/plan_limits_helper.rb) | Counts of resources, such as the number of project webhooks | Model validations | None |

The three rate limiters write to `auth_json.log`, which ships to the Rails logs in Kibana. For how to find them, see [Rate Limiting Troubleshooting](/handbook/engineering/infrastructure-platforms/rate-limiting/troubleshooting/#application).

Please see [Application Limits Development](https://docs.gitlab.com/development/application_limits/) to contribute application limits to GitLab.

### Overview

Most request rate limits on GitLab.com count requests over a 60 second period, but not all of them.
For example, the virtual registry limits use 15 seconds, the projects list and `/api/v4/users/:id` limits use 10 minutes, and the tier-aware sustained limits use one hour.
Check the [GitLab.com rate limits](https://docs.gitlab.com/user/gitlab_com/rate_limits/) for the period of each limit.

<table>
<tr>
<th>

Category

</th>
<th>

Identifier

</th>
</tr>

<tr>
<th>

Unauthenticated

</th>
<td>

IP address

</td>
</tr>

<tr>
<th>

Authenticated

</th>
<td>

User or deploy token for request rate limits. Any combination of user, project, group, path, and other values for ApplicationRateLimiter limits.

</td>
</tr>

<tr>
<th>

Protected Paths

</th>
<td>

Configurable list of paths e.g. `/users/sign_in`

</td>
</tr>

</table>

### LabKit request rate limiter

The `Gitlab::Middleware::LabkitRackRateLimit` middleware enforces the request rate limits that are configured under **Admin** > **Settings** > **Network**, such as `throttle_authenticated_api`, `throttle_unauthenticated_web`, the Git HTTP and Git LFS limits, and protected paths.
It runs after Warden authenticates the request and before the request reaches a controller or Grape endpoint.

- Each throttle is a LabKit rule. The limit and period still come from the application settings and the throttle definitions in `Gitlab::RackAttack`, so the throttle names (`throttle_*`) are unchanged.
- In the general limiter, GitLab checks the rules in a fixed order and the first enabled rule that matches counts the request. Protected paths, per-project Git, MCP server, and incident management limits count separately. For the order and exemptions, see [request rate limit precedence](https://docs.gitlab.com/rate_limits/precedence/).
- A blocked request receives a `429` response with the same body (`Retry later`) and `RateLimit-*` headers that Rack::Attack returned, so clients cannot tell the two limiters apart.
- Blocked requests never reach the application, so they have no `production_json.log` or `api_json.log` entry. GitLab logs some of them as `Rate_Limit_Block` messages. See [troubleshooting](/handbook/engineering/infrastructure-platforms/rate-limiting/troubleshooting/#labkit-rate-limiter).

For more information about configuring rate limits for a GitLab instance, see the [User and IP rate limits](https://docs.gitlab.com/administration/settings/user_and_ip_rate_limits/) doc.
For operating the limiter on GitLab.com, see the [rate limiting runbooks](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/rate-limiting).

#### Tier-aware rate limits (GitLab.com only)

GitLab.com also applies [rate limits by plan](https://docs.gitlab.com/user/gitlab_com/rate_limits/#rate-limits-by-plan) (Free, Premium, Ultimate), and a limit of 60 requests each hour for unauthenticated traffic from an IP address.
These are LabKit rules with no Rack::Attack equivalent.
Every rule name contains `_traffic_per_`, for example `unauthenticated_traffic_per_ip` or `burst_traffic_per_user_free_plan`.
Some other GitLab.com-only LabKit rules also contain `_traffic_per_`, such as `expired_oauth_token_traffic_per_token`, but are not plan limits.
Each plan, the sustained MCP limit of each plan, the unauthenticated limit, and the unauthenticated GraphQL limit have a pair of `_info` and `_enforce` feature flags, so moving between observe and enforce mode needs no deployment. The burst MCP limits have no flags.
An `_enforce` flag only takes effect while its `_info` flag is also enabled.

Anonymous GraphQL requests have their own limit, `unauthenticated_graphql_traffic_per_ip` (240 requests each hour for an IP address).
Once that limit is enforced, which also needs the unauthenticated limit to be enforced, anonymous GraphQL requests count against it instead of the shared 60 requests each hour.
Until then, they count against the shared limit.
Unlike `unauthenticated_traffic_per_ip`, a `429` from this limit includes the `RateLimit-Limit`, `RateLimit-Observed`, and `RateLimit-Remaining` headers.

Check the [GitLab.com docs](https://docs.gitlab.com/user/gitlab_com/rate_limits/#rate-limits-by-plan) for which plan limits are currently enforced.
For the design, see [Tier-aware throttles](https://internal.gitlab.com/handbook/engineering/architecture/design-documents/rate-limiting/tier-aware-throttles/) (internal).

### Rack::Attack fallback

Rack::Attack is still installed while the LabKit migration completes.
Six feature flags, `rate_limiter_use_labkit_rack_cohort_<1|2|3>` and `rate_limiter_use_labkit_rack_cohort_<1|2|3>_enforce`, control whether LabKit enforces each group (cohort) of throttles. All six are enabled by default.

- When all six flags are enabled, LabKit enforces every throttle and Rack::Attack safelists every request. Rack::Attack then throttles nothing and writes no `Rack_Attack` throttle log lines or `gitlab_rack_attack_*` metrics. This is the expected state.
- When any flag is disabled, Rack::Attack evaluates every throttle again for the requests that LabKit allows. Rack::Attack does not use rule order, so one request can count against several throttles.

The cohort flags are planned to be removed in GitLab 19.7 ([production-engineering#29663](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/work_items/29663)).
For which flags to change during an incident, see [LabKit cohort flags: levers by symptom](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md).

The Git and container registry [failed authentication ban](https://docs.gitlab.com/user/gitlab_com/rate_limits/#git-and-container-registry-failed-authentication-ban) is separate from the request throttles.
It is configured with the `rack_attack.git_basic_auth` settings and can run on either Rack::Attack or LabKit, controlled by the `use_labkit_git_basic_auth_ban` feature flag. GitLab.com uses LabKit for the ban.
Either way, it logs `Rack_Attack` messages with `env: blocklist`. See [Failed authentication ban](/handbook/engineering/infrastructure-platforms/rate-limiting/troubleshooting/#failed-authentication-ban).

### ApplicationRateLimiter

`Gitlab::ApplicationRateLimiter` limits a single action, and is used when we need more flexibility than a request rate limit can provide, since it throttles at the controller, API, service, or worker level.
Each rate limit key is a LabKit rule, registered in [`supported_rate_limits.rb`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/gitlab/application_rate_limiter/labkit_adapter/supported_rate_limits.rb) (and the EE equivalent).
The scope is up to the individual limit and can be any combination of values. It is commonly per-user or per-project (or both), but it can be anything, e.g. the `raw_blob` limit counts by project and path.

- Requests checked with `check_rate_limit!` honor the rate limit bypass header, and some limits accept a users allowlist. There are no per-group or per-project bypasses.
- When the limit is reached, GitLab returns a `429` response and logs an `Application_Rate_Limiter_Request` message. The `env` field is the rate limit key with a `_request_limit` suffix, for example `project_download_export_request_limit`.
- These limits are not reflected in the `RateLimit-*` quota headers. See [Headers](#headers).

Instructions for adding these rate limits can be found in the [GitLab docs](https://docs.gitlab.com/development/application_limits/#implement-rate-limits-using-gitlabapplicationratelimiter).

For more information about introducing new Rate Limits for GitLab, see the [Product Processes Handbook](/handbook/product/product-processes/#introducing-application-limits) page.

## Other Rate Limits

### GitLab Pages

Because GitLab Pages is not behind CloudFlare and doesn't have CDN support, rate limits are set in several places:

1. Within the [Kubernetes settings](https://gitlab.com/gitlab-com/gl-infra/k8s-workloads/gitlab-com/-/blob/1c12c9ac84921893ac774e95e1087f144dd3b04a/releases/gitlab/values/values.yaml.gotmpl#L492) for GitLab.com.
2. In the [Go ratelimiter module](https://gitlab.com/gitlab-org/gitlab-pages/-/blob/master/internal/ratelimiter/ratelimiter.go?ref_type=heads) for Pages.

For more information, see the [Pages Rate Limit documentation](https://docs.gitlab.com/ee/administration/pages/index.html#rate-limits).

### Registry

Registry is not fronted by Cloudflare (see this [confidential issue](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/16468) for full details around why). There is no application-level setting for it either (though there is an [open feature request](https://gitlab.com/gitlab-org/gitlab/-/issues/438690) to add that), so the only place where there is rate limiting in place for Registry is [in HAProxy](https://gitlab.com/gitlab-cookbooks/gitlab-haproxy/-/blob/master/templates/default/frontends/registry_https.erb).

There are no rate limit exceptions available for Registry.

## Headers

The list of semi-standard rate limiting response headers can be found in the [response headers](https://docs.gitlab.com/administration/settings/user_and_ip_rate_limits/#response-headers) docs.

- `Cloudflare` does not return rate limit response headers on any request.
- The request rate limiters (LabKit, and Rack::Attack when it is the fallback) return `RateLimit-Limit`, `RateLimit-Name`, `RateLimit-Observed`, `RateLimit-Remaining`, and `RateLimit-Reset` on responses that are not publicly cacheable, for the most restrictive throttle that applies. Throttled (`429`) responses also include `Retry-After` and `RateLimit-ResetTime`.
- `RateLimit-Name` on a `429` response names the throttle or tier-aware rule that blocked the request, for example `throttle_authenticated_api` or `unauthenticated_traffic_per_ip`. LabKit and Rack::Attack send the same header, so it does not tell you which of the two limiters returned the `429`.
- A `429` from `unauthenticated_traffic_per_ip` omits `RateLimit-Limit`, `RateLimit-Observed`, and `RateLimit-Remaining`, and includes only the name and reset headers.
- `ApplicationRateLimiter` limits are not reflected in the quota headers. A `429` from a Grape API endpoint includes `RateLimit-Name`, set to the rate limit key, and `Retry-After`. Other `ApplicationRateLimiter` responses do not include rate limiting headers.
- `429` responses from the Projects, Groups, and Users API limits do not include quota headers.

See [this issue](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/25372) for improvements to returning rate limiting response headers.

## Client-Side Best Practices

To minimize the risk of hitting rate limits, you can try the following:

1. Implement Retry Logic
    - Configure [exponential back off and retry](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/retry-backoff.html) for failed attempts.
    - Respect the `429` response status and `Retry-After` headers.
    - Implement circuit breakers for persistent failures.
1. Stagger Automated Pipelines
    - Reduce the volume of requests being made at any one time.
1. Request Batching
    - Combine multiple operations into single requests where possible.
    - Implement client-side queue management.
1. Implement Caching
    - Cache responses where possible to reduce request frequency.
    - Implement conditional requests, utlizing `If-Modified-Since` for example.
1. Monitor for Rate Limited Responses
    - Log and alert on unexpected increases in rate limited requests.
    - Track rate limit responses and headers where applicable.

## Troubleshooting

Please see [Rate Limiting Troubleshooting](/handbook/engineering/infrastructure-platforms/rate-limiting/troubleshooting/).

## Important Links

- [docs: GitLab.com](https://docs.gitlab.com/user/gitlab_com/rate_limits/)
- [docs: Self Managed (and Dedicated)](https://docs.gitlab.com/rate_limits/)
- [docs: Request rate limit precedence](https://docs.gitlab.com/rate_limits/precedence/)
- [docs: Application limits development](https://docs.gitlab.com/development/application_limits/)
- [runbook: GitLab.com rate limiting](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/rate-limiting)
- [runbook: LabKit cohort flags: levers by symptom](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md)
- [handbook: Unified rate limiting architecture](/handbook/engineering/architecture/design-documents/unified_rate_limiting/)
- [handbook: Identifying the cause of IP Blocks on GitLab.com](/handbook/support/workflows/ip-blocks/)

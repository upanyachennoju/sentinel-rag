---
title: "Rate Limiting Troubleshooting"
description: "This documentation is intended to aid in investigations related to GitLab.com rate limiting and potential IP blocks."
---

## Overview

Troubleshooting rate limiting issues can be complicated,
particularly as requests can be throttled at different layers of our stack.
This page provides GitLab team members (who have the correct permissions) steps to follow
in order to find where a customer's request has been rate limited, and why.

## Has a request been rate limited?

Rate limited requests will return a `429 - Too Many Requests` response.

Following these troubleshooting guides for other status codes may still be beneficial.

## What layer is rate limiting the request?

All traffic to GitLab.com is subject to rate limiting,
there are different [limits](/handbook/engineering/infrastructure-platforms/rate-limiting/#limits) applied at Cloudflare and within the Application.

**Note:** If you are troubleshooting rate limiting issues for GitLab Pages or Registry,
see [other rate limits](/handbook/engineering/infrastructure-platforms/rate-limiting/#other-rate-limits) for details on how these are configured.

The following diagram should aid you in determining where to look first,
and for further detail scroll down to the related section.

```mermaid
flowchart TD

    http[HTTP request] --> 429
    429[Was there a 429 response?]

    not-limited[The request was likely not rate limited]
    header[Does the response contain RateLimit-* Headers?]

    subgraph Cloudflare
        c-status[Filter the Cloudflare Dashboard by status code]
        c-http[Did you find the request in the Cloudflare Dashboard?]
    end

    subgraph Application
        l-logs[Did you find the request in the Rate_Limit_Block or Rack_Attack logs?]
        a-logs[Did you find the request in the ApplicationRateLimiter logs?]
        w-logs[Did you find the request in the workhorse logs?]
    end

    yay[You hopefully found what you were looking for!]
    sre[Request SRE help]

    429 -- no --> not-limited
    429 -- yes --> header

    not-limited --> c-status

    header -- no --> c-http
    header -- not sure --> c-http
    header -- yes --> l-logs

    c-status --> yay
    c-http -- yes --> yay
    l-logs -- yes --> yay
    a-logs -- yes --> yay

    c-http -- no --> l-logs
    l-logs -- no --> a-logs
    a-logs -- no --> w-logs

    w-logs -- no --> sre
    yay -- still require assistance?--> sre
```

### Rate Limit Response Headers

The `RateLimit-*` response headers are a good signal for where to start your investigation.
Which headers a client sees depends on the layer that has throttled the request.
This behaviour is documented in the [Rate Limiting Headers](/handbook/engineering/infrastructure-platforms/rate-limiting/#headers) section of the handbook.

- Cloudflare does not return `RateLimit-*` response headers.
- The application request rate limiters (LabKit, and Rack::Attack when it is the fallback) return `RateLimit-*` headers on most responses, and `Retry-After` on a `429`.
- On a `429`, the `RateLimit-Name` header names the throttle or rule that blocked the request, for example `throttle_authenticated_api`. A name that contains `_traffic_per_` is a GitLab.com-only LabKit rule, usually a [tier-aware rule](/handbook/engineering/infrastructure-platforms/rate-limiting/#tier-aware-rate-limits-gitlabcom-only).
- An ApplicationRateLimiter `429` from a Grape API endpoint has `RateLimit-Name` set to the rate limit key, such as `project_download_export`, but no quota headers. The same limit logs `json.env: project_download_export_request_limit`.

Ask the customer to share the full response headers, for example with `curl -i`. The `RateLimit-Name` value is often the quickest way to identify the limit.

## Cloudflare

GitLab team members with access can [use SSO to login to our Cloudflare account](https://dash.cloudflare.com/login).
To do so, enter your GitLab email and the `Log in with SSO` option will appear.

To request access, open an [access request](https://gitlab.com/gitlab-com/team-member-epics/access-requests/-/issues/new?issuable_template=Access_Change_Request) for the Cloudflare Analytics role.

Watch a [recorded walkthrough of the Cloudflare Dashboard](https://www.youtube.com/watch?v=7oW5WrlJWp0) (private to GitLab Team Members).

### Quick Links

- [Cloudflare Overview: gitlab.com domain](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/gitlab.com)
- [Analytics & Logs: Network Analytics](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/network-analytics/all-traffic)
- [Analytics & Logs: HTTP Traffic for gitlab.com](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/gitlab.com/analytics/traffic)
- [Security Center: Events for gitlab.com](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/security-center/events?host=gitlab.com)
- [Security: Bot Analytics for gitlab.com](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/gitlab.com/security/bots)

#### Select custom date ranges for your searches

Doing so serves two purposes:

1. It narrows your search to a specific time period.
1. It allows you to share a snapshot view with colleagues,
whereas the `Previous 24 hours` will generate a link with a rolling window.

**Note:** that the dates seen in the UI are in your local time zone.

### HTTP Traffic Analytics

This dashboard will show the HTTP traffic for `gitlab.com`,
which can return sampled results.
Use this dashboard to look up paths, IPs, source user agents, data centers, and more.

<details>
<summary>Click to see Cloudflare HTTP Traffic Analytics</summary>

![Cloudflare HTTP Traffic Analytics](/images/handbook/engineering/infrastructure/rate-limiting/troubleshooting/cloudflare-http-traffic-analytics.jpeg)

</details>

#### Add filters

There are a number of filters that can be applied when looking at HTTP traffic.
A few useful filters to be aware of:

- `Source IP` - filter by the customer's IP address.
- `Edge status code` - this is the response code from Cloudflare.
- `Origin status code` - this is the response code from GitLab.

For example, seeing that the Edge status is different
to the Origin status returned from GitLab
could be an indication that a request isn't making it past Cloudflare.

You can apply as many filters as required,
then scroll down to see the results.
The default view will return the top 5 items,
but this can be increased to 15 items if required.

### Security Events

The [Security Events](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/security-center/events?host=gitlab.com)
show the volume of requests that were blocked, challenged, or skipped.
Use this dashboard to investigate if (and what) Cloudflare rule might be blocking traffic.

<details>
<summary>Click to see Cloudflare Security Events</summary>

![Cloudflare Security Events](/images/handbook/engineering/infrastructure/rate-limiting/troubleshooting/cloudflare-security-events.jpeg)

</details>

#### Add filters

The most useful filters you can apply when looking at Security Events are:

- `Source IP` - filter by the customer's IP address.
- `Action` - search for allowed, blocked, challenged, or other statuses.
- `Ray ID` - search for a specific identifier [[Cloudflare Ray ID docs](https://developers.cloudflare.com/fundamentals/reference/cloudflare-ray-id/)].

You can apply as many filters as required,
then scroll down to see the results.
The default view will return the top 5 items,
but this can be increased to 15 items if required.

**Note:** Search results may be limited to 30 days.

#### Interpreting Results

Once you have filtered your results then you can use the results to further investigate:

- **Source IP Addresses:** Are requests coming from one, or many IP addresses?
- **User Agents:** Are requests from a common library? What version?
- **Paths:** What resources or paths are they targetting, is there a pattern?
- **Firewall/ Rate limiting/ Managed rules**: What rules are being hit? Is this expected behaviour?
  - Note: these may show as `Rule unavailable` to those with Analytics access,
  but can still be beneficial to know which type of rule has blocked a request.

If any of the results are particularly interesting,
you can hover over the value to further `Filter` or `Exclude` to dig deeper into your investigation.

<details>
<summary>Click to see Cloudflare Security Event Results</summary>

The below results have been redacted
to remove any potentially sensitive information.

![Cloudflare Security Events Example](/images/handbook/engineering/infrastructure/rate-limiting/troubleshooting/cloudflare-security-events-example.jpeg)

</details>

### SSH Traffic

The [Network Analytics](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/network-analytics/all-traffic?dest-port=22) dashboard allows you to filter by destination port.
Setting a filter of `Destination port equals 22`
will allow you to do basic analysis on SSH traffic.

For more detailed investigation, logs are pushed to a Google Cloud Storage (GCS) bucket
where those with access to GCP can investigate further.

See the [Cloudflare runbook](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/cloudflare/logging.md) for details on querying the Cloudflare logs,
or follow guidance to request further SRE assistance.

### Bots

The [Bot Analytics](https://dash.cloudflare.com/852e9d53d0f8adbd9205389356f2303d/gitlab.com/security/bots) dashboard (Administrator access only)
allows you to filter in the same way as other Cloudflare dashboards,
which can be useful if all other options have been exhausted
to determine the likelihood of automation versus human requests.

<details>
<summary>Click to see Cloudflare Bot Analytics</summary>

![Cloudflare Bot Analytics Example](/images/handbook/engineering/infrastructure/rate-limiting/troubleshooting/cloudflare-bot-analytics.png)

</details>

## HAProxy

HAProxy is not used to throttle requests to `gitlab.com`,
however if you're investigating rate limits related to Registry or Pages,
then you can refer to the [HAProxy Logging runbook](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/frontend/haproxy-logging.md).

## Application

There are two main throttling mechanisms in the GitLab Application, and both use LabKit:

- The [LabKit request rate limiter](/handbook/engineering/infrastructure-platforms/rate-limiting/#labkit-request-rate-limiter) enforces the request throttles, such as `throttle_authenticated_api`, and on GitLab.com the tier-aware limits. [Rack::Attack](/handbook/engineering/infrastructure-platforms/rate-limiting/#rackattack-fallback) only throttles requests when a LabKit cohort flag is disabled.
- The [ApplicationRateLimiter](/handbook/engineering/infrastructure-platforms/rate-limiting/#applicationratelimiter) limits specific actions, such as project exports.

All of these write to `auth_json.log` (`json.subcomponent: auth_json`), which ships to the Rails logs in Kibana:

| Limiter | `json.message` | Status | When it is logged |
| --- | --- | --- | --- |
| LabKit request rate limiter | `Rate_Limit_Block` | `429` | Only some blocked requests. See [LabKit rate limiter](#labkit-rate-limiter). |
| Rack::Attack throttle | `Rack_Attack`, with `json.env: throttle` | `429` | Every throttled request, but only while the Rack::Attack fallback is active. |
| Failed authentication ban | `Rack_Attack`, with `json.env: blocklist` | `403` | One line when the ban starts, and one for every request that is rejected during the ban. See [Failed authentication ban](#failed-authentication-ban). |
| ApplicationRateLimiter | `Application_Rate_Limiter_Request` | `429` | Throttled requests checked with `check_rate_limit!` in controllers and API endpoints, and `RateLimitedService` errors rescued by them. Limits checked directly with `throttled?`, for example in background jobs, are not logged. |

`json.remote_ip` is on every one of these lines, and on the Rails request logs, so a filter on `json.remote_ip` finds all of them.
`json.meta.remote_ip` is not on the `Rate_Limit_Block` and Rack::Attack throttle lines, because they are written in Rack middleware, before GitLab sets the request context.

You can observe trends for all of them using the [Rate Limiting Overview](https://dashboards.gitlab.net/d/rate-limiting-main/rate-limiting3a-overview) and [Rate limiting detail](https://dashboards.gitlab.net/d/rate-limiting-detail/rate-limiting-detail) Grafana dashboards.
The Workhorse 429 panels on the detail dashboard count the `429` responses that clients receive from every application-level limiter.

### Quick Links

- [Metrics: Rate Limiting Overview dashboard](https://dashboards.gitlab.net/d/rate-limiting-main/rate-limiting3a-overview)
- [Metrics: Rate limiting detail dashboard](https://dashboards.gitlab.net/d/rate-limiting-detail/rate-limiting-detail)
- [Logs: RackAttack and LabKit rate limiter](https://log.gprd.gitlab.net/app/discover#/view/0026cc97-6b9a-445a-a364-7197e04053a2?_g=())
- [Logs: ApplicationRateLimiter](https://log.gprd.gitlab.net/app/discover#/view/2d2cf10e-b22a-4c07-bbda-45bb665c31ee?_g=())
- [Logs: Rate Limit Dashboard](https://log.gprd.gitlab.net/app/r/s/AJDZC)
- [Runbook: Find the source of a 429](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md#find-the-source-of-a-429)

### LabKit rate limiter

The LabKit rate limiter enforces the request throttles by default.
When it blocks a request, the response contains `RateLimit-*` response headers, and the request never reaches a controller or API endpoint, so there is no `production_json` or `api_json` log line for it.
Instead, GitLab logs a `Rate_Limit_Block` line in the Rails logs, with `json.subcomponent: auth_json`.

LabKit logs only some blocked requests: in each rate limit window, the first request over the limit of a rule, and then the requests at each power of two times the limit (2, 4, 8, and so on).
The count is separate for each client the rule counts.
So the number of lines is not the number of `429` responses, and a Workhorse `correlation_id` usually has no match.

The [RackAttack/LabKit logs](https://log.gprd.gitlab.net/app/discover#/view/0026cc97-6b9a-445a-a364-7197e04053a2?_g=()) show both `Rack_Attack` and `Rate_Limit_Block` lines.
Filter on `json.message: Rate_Limit_Block`, then filter by:

- IP address using `json.remote_ip`
- The client that the rule counted using `json.counted_by.ip`, or `json.counted_by.requester_type` and `json.counted_by.requester_id` for a rule that counts by authenticated requester (`requester_type` is `user` or `deploy_token`)
- Throttle using `json.matched`, or the LabKit rule using `json.rule`
- Path using `json.path`

`json.limit`, `json.period_s`, and `json.count` show the limit of the rule and how far over it the client was.
`json.remote_ip`, `json.matched`, and `json.path` have the same names as in the `Rack_Attack` lines, so one filter finds both lines.
`json.path` has no query string.

On GitLab.com, tier-aware rules have no throttle, so `json.matched` is the rule name, for example `unauthenticated_traffic_per_ip`.
The `unauthenticated_paid_namespace_traffic_per_ip` rule sends `RateLimit-Name: unauthenticated_traffic_per_ip`, but logs its own name in `json.matched`, so filter on both names.

{{% alert title="Note" color="primary" %}}
Up to and including 2026-11-05, `Rate_Limit_Block` lines had an `applies_to` field whose shape differed between rules, and Elasticsearch rejected lines that did not match the index mapping.
In GitLab.com indices that cover 2026-11-05 or earlier, Kibana can miss the `Rate_Limit_Block` lines of some rules.
For those dates, use the `RateLimit-Name` header from the customer instead.
{{% /alert %}}

For requests that were counted but not blocked, the `json.rate_limit_state` field in the Rails request logs (`production_json` and `api_json`) names the LabKit rules that counted the request, for example `rack_request:authenticated_api:allow`.
This helps when a customer is close to a limit, or to find out which throttle counts a type of request.

When the `rate_limiter_endpoint_block_summary` feature flag is enabled, each Puma worker also logs a `rate_limit_block_summary` line to `auth_json.log` about every 15 minutes.
It has the number of blocked requests for each endpoint and rule (`json.endpoint_id`, `json.rate_limit_rule`, `json.block_count`), for up to five pairs for each worker. A worker adds the blocks of any more pairs to one line with `endpoint_id` and `rate_limit_rule` set to `other`.
Add the `json.block_count` values of all workers to get the real number of blocks, which the sampled `Rate_Limit_Block` lines cannot give.
For the fields, see [`rate_limit_block_summary` messages](https://docs.gitlab.com/administration/logs/#rate_limit_block_summary-messages).

For all the fields, see [Find the source of a 429](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md#find-the-source-of-a-429) in the runbooks, and [`Rate_Limit_Block` messages](https://docs.gitlab.com/administration/logs/#rate_limit_block-messages) in the docs.

### RackAttack

Rack::Attack only throttles requests when one of the six LabKit cohort feature flags is disabled.
When all six are enabled, which is the default, Rack::Attack safelists every request.
It then writes no `Rack_Attack` throttle lines and no `gitlab_rack_attack_*` metrics, so empty Rack::Attack panels and searches are expected.
For the flags, see [LabKit cohort flags](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md).

If the fallback is active, a request throttled by Rack::Attack contains `RateLimit-*` response headers, and you can filter the [RackAttack logs](https://log.gprd.gitlab.net/app/discover#/view/0026cc97-6b9a-445a-a364-7197e04053a2?_g=()) on `json.message: Rack_Attack` and `json.env: throttle`, then by:

- IP address using `json.remote_ip`
- User using `json.user_id` or `json.meta.user`, or deploy token using `json.deploy_token_id`
- Throttle using `json.matched`
- Path using `json.path`

`json.env: track` lines come from throttles in dry run mode, and do not affect users.

### Failed authentication ban

The [Git and container registry failed authentication ban](https://docs.gitlab.com/user/gitlab_com/rate_limits/#git-and-container-registry-failed-authentication-ban) returns `403 Forbidden` for 15 minutes to an IP address that sends 300 failed authentication requests in a one-minute period.
A successful authentication resets the count.
For an IPv6 address, the ban can apply to the network of the client instead of its exact address.

A banned client receives `403 Forbidden`, even with valid credentials, until the ban expires.
For Git over HTTPS, the body is `Too many failed authentication attempts from this IP`.
For the container registry, the response is a `DENIED` error with the message `Access denied: too many failed authentication attempts from this network`.
The ban writes two kinds of lines to the [RackAttack/LabKit logs](https://log.gprd.gitlab.net/app/discover#/view/0026cc97-6b9a-445a-a364-7197e04053a2?_g=()), both with `json.env: blocklist`:

- One line when the ban starts, with a `json.message` of `Rack_Attack: Git auth failures has exceeded the threshold. IP has been temporarily banned from Git auth.` This line also has `json.login`, the username that failed to authenticate.
- One line with a `json.message` of `Rack_Attack` for each request that is rejected while the ban is active.

On GitLab.com, the `use_labkit_git_basic_auth_ban` feature flag is enabled, so the ban-start line is logged when the ban starts.
Without that flag, the Rack::Attack implementation of the ban rarely writes the ban-start line. Use the per-request lines to confirm a ban instead.

Filter by:

- IP address using `json.remote_ip`
- Path using `json.path`
- HTTP method using `json.request_method`. These lines use `request_method`, not `method`.

Before the ban, the failed requests appear in the Rails request logs with `json.status: 401`, for example on `Repositories::GitHttpController` or `JwtController`.

### ApplicationRateLimiter

You can filter the [ApplicationRateLimiter logs](https://log.gprd.gitlab.net/app/discover#/view/2d2cf10e-b22a-4c07-bbda-45bb665c31ee?_g=()) (`json.message: Application_Rate_Limiter_Request`) by:

- IP using `json.remote_ip` or `json.meta.remote_ip`
- User using `json.username`, `json.user_id`, `json.meta.user`, or `json.meta.client_id`
- Project using `json.meta.project`
- Throttle using `json.env`, which is the rate limit key with a `_request_limit` suffix, for example `project_download_export_request_limit`
- Path using `json.path`

### Workhorse

If you have not found the request in Cloudflare, RackAttack, the LabKit rate limiter, or ApplicationRateLimiter,
then you can search for rate limited responses in the [Workhorse logs](https://log.gprd.gitlab.net/app/discover#/view/7b6dc396-5b27-4e86-b150-72b476255faf?_g=()) by:

- IP using `json.remote_ip`
- Path using `json.uri`
- Status using `json.status`

Because LabKit logs only some blocked requests, a `429` in the Workhorse logs with no matching `Rate_Limit_Block` line was most likely still blocked by the LabKit rate limiter.
Check the `Rate_Limit_Block` lines for the same IP address or user earlier in the same rate limit window.

## Requesting further assistance

If you have followed this troubleshooting guidance
and have not found the results you were looking for,
you can request further assistance
using one of these confidential issue templates:

- [Cloudflare Troubleshooting](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=Cloudflare%20Troubleshooting)
- [User Application Rate Limiting Settings](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=request-application-rate-limiting)
- [User Cloudflare or HAProxy Rate Limiting Settings](https://gitlab.com/gitlab-com/gl-infra/production-engineering/-/issues/new?issuable_template=request-rate-limiting)

## Additional Resources

- [Support Workflows: IP Blocks](/handbook/support/workflows/ip-blocks/)
- [Runbooks: Rate Limiting](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/rate-limiting)
- [Runbooks: Cloudflare](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/cloudflare)
- [Docs: Identify the rate limit that counted or blocked a request](https://docs.gitlab.com/rate_limits/precedence/#identify-the-rate-limit-that-counted-or-blocked-a-request)
- [Runbooks: LabKit cohort flags](https://gitlab.com/gitlab-com/runbooks/-/blob/master/docs/rate-limiting/labkit-cohort-flags.md)

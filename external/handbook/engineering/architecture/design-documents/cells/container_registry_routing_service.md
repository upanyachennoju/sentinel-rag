---
title: "Container Registry Routing Service"
status: proposed
creation-date: "2025-07-17"
authors: [ "@sangwoo_han_gitlab", "@ayufan" ]
toc_hide: true
---

{{< engineering/design-document-header >}}

This document outlines the design goals and architecture of Container Registry Routing Service.

## Overview

Container Registry traffic reaches GitLab over two hostnames: `gitlab.com/jwt/auth`, where a client exchanges its
credential for a registry token, and `registry.gitlab.com`, where it pushes and pulls with that token. Under Cells,
both have to arrive at the cell that holds the repository. This document describes how the HTTP Router decides which
cell that is — from the `scope` parameters on a token request, and from the repository in the path on a registry
request — and what the Topology Service, GitLab Rails and the router each have to add for that to work.

## Scoping decisions

- A request that carries no repository to route on is token-routed: the Bearer token decides, and only a
  request without one — such as the first anonymous `GET /v2/` probe — falls back to the Legacy Cell. This
  covers the version checks (`GET /v2/`, `GET /gitlab/v1/`) and the registry-wide endpoints (`GET /v2/_catalog`,
  statistics, background migrations), which therefore answer for the cell that issued the token rather than
  for the fleet.
- A `/jwt/auth` request whose deciding scopes resolve to different cells is rejected, rather than
  partially served. See [*The un-routable response*](#the-un-routable-response) for more information.

## API shapes

### gitlab.com/jwt/auth

The token endpoint the registry sends clients to. A request carries zero or more `scope` parameters — always in the query string — and an optional `Authorization: Basic` credential.

| Method | Path | Operation | How it routes |
| --- | --- | --- | --- |
| GET | `/jwt/auth?scope=repository:{name}:{actions}`, with more than one scope arriving as repeated parameters or space-delimited in one parameter (`?scope=A+B`) per [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) | Mint a token for one or more repositories. | Routable by the repository scopes |
| GET | `/jwt/auth` with no repository scope (for example, `offline_token=true`) | Authenticate only, as in `docker login` | 1) Route by the Basic token<br>2) Fall back to the Legacy Cell |
| POST | `/jwt/auth` | The [OAuth2 token endpoint](https://distribution.github.io/distribution/spec/auth/oauth/), which carries `scope` in an `application/x-www-form-urlencoded` body | Never reached: [`config/routes.rb`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/config/routes.rb) answers a hard `404`, and GitLab does not advertise OAuth2 in its `WWW-Authenticate` challenge |

#### Basic token: `username:password`

Password is one of these:

- CI job token
- OAuth access token
- Personal access token
- Deploy token
- Stateless access token (`glsat-`), issued to Duo Workflow behind the `duo_workflow_use_token_issuer` feature flag
- Plain password
  - The password itself is not routable, but the login passed with it is. The router looks the login up as a
    `username`, then as an `email`, the same claims `/users/sign_in` routes by, and a login the Topology Service does
    not know reaches the Legacy Cell. A password that starts with a known token prefix, or with `eyJ` (an unprefixed
    JWT, such as a Git LFS token), is never treated as plain.
  - On GitLab.com a plain password no longer authenticates, so this branch routes a request that is going to
    `401`. [Mandatory MFA](https://about.gitlab.com/blog/strengthening-gitlab-com-security-mandatory-multi-factor-authentication)
    enrolls every password-authenticating user in Email OTP, and
    [`Gitlab::Auth#user_with_password_for_git`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/gitlab/auth.rb)
    builds its `TwoFactorAuthVerifier` with `treat_email_otp_as_2fa: true` — the flag
    [documented](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/gitlab/auth/two_factor_auth_verifier.rb) as the
    way to "block things like password-authenticatable endpoints" — so it raises `MissingPersonalAccessTokenError`,
    which `JwtController` renders as `401 UNAUTHORIZED`.
  - Routing it by its login anyway is still the right call, for two reasons. The `401` has to be rendered *somewhere*,
    and the user's home cell is the only cell holding the user record, the authentication log entry, and the per-user
    rate-limit counters — the Legacy Cell would answer for a user it does not know. And the branch is not dead outside
    GitLab.com: Email OTP is an instance setting that is off by default, and LDAP passwords authenticate through this
    same path, so self-managed and Dedicated installs still route successful plain-password logins here.

`/jwt/auth` authenticates through the same `Gitlab::Auth.find_for_git_client` check chain as Git over HTTP, but it
passes no project. The CI service integration token needs one, and the LFS token is only accepted on Git LFS paths,
so neither can authenticate here. Both fall through to the password check and fail with `401` on any cell. They
authenticate Git over HTTP instead, where the project path in the URL already routes the request.

### registry.gitlab.com

#### Docker / OCI Distribution API V2 — prefix `/v2/`

The standard image push/pull/delete protocol.

| Method(s) | Path | Operation | How it routes |
| --- | --- | --- | --- |
| GET | `/v2/` | Version check / auth validation (returns `Gitlab-Container-Registry-Version`, `-Features`, `-Database-Enabled` headers) | Token-routed |
| GET, HEAD | `/v2/{name}/manifests/{reference}` | Fetch/check a manifest by tag or digest | Routable by name |
| PUT | `/v2/{name}/manifests/{reference}` | Push a manifest | Routable by name |
| DELETE | `/v2/{name}/manifests/{reference}` | Delete a manifest | Routable by name |
| GET | `/v2/{name}/tags/list` | List tags (`n`/`last` pagination) | Routable by name |
| GET, HEAD | `/v2/{name}/blobs/{digest}` | Pull/check a blob (layer) | Routable by name |
| DELETE | `/v2/{name}/blobs/{digest}` | Delete a blob | Routable by name |
| POST | `/v2/{name}/blobs/uploads/` | Start a blob upload | Routable by name |
| GET, PATCH, PUT, DELETE | `/v2/{name}/blobs/uploads/{uuid}` | Upload progress / chunk / complete / cancel | Routable by name |
| GET | `/v2/_catalog` | List repositories | Token-routed |

#### GitLab Container Registry API V1 — prefix `/gitlab/v1/`

GitLab-specific extensions. Requires the metadata database (returns 404 if the DB is disabled). Auth convention: GET/HEAD→`pull`, POST/PUT/PATCH→`push`, DELETE→`delete`.

| Method(s) | Path | Operation | How it routes |
| --- | --- | --- | --- |
| GET | `/gitlab/v1/` | Compliance/version check | Token-routed |
| GET | `/gitlab/v1/repositories/{name}/` | Get repository details (size, etc.) | Routable by name |
| PATCH | `/gitlab/v1/repositories/{name}/` | Rename/move a repository and its sub-repositories | Routable by name |
| GET | `/gitlab/v1/repositories/{name}/tags/list/` | List tags (`last`/`before` pagination, sorting) | Routable by name |
| GET | `/gitlab/v1/repositories/{name}/tags/detail/{tagName}/` | Single-tag detail (image/manifest/config/platform) | Routable by name |
| GET | `/gitlab/v1/repository-paths/{name}/repositories/list/` | List sub-repositories under a base path | Routable by name |
| GET | `/gitlab/v1/statistics/` | Registry statistics (release, database, import info) | Token-routed |
| GET | `/gitlab/v1/background-migrations/` | List all background migrations (administrative) | Token-routed |
| GET | `/gitlab/v1/background-migrations/{bbmId}/` | Get one background migration (administrative) | Token-routed |
| POST | `/gitlab/v1/background-migrations/pause/` | Pause all background migrations (administrative) | Token-routed |
| POST | `/gitlab/v1/background-migrations/resume/` | Resume all background migrations (administrative) | Token-routed |
| POST | `/gitlab/v1/restart/{bbmId}/` | Restart one background migration (administrative) | Token-routed |

Through `registry.gitlab.com` these administrative endpoints reach one cell only, so pausing background migrations
there pauses them on one cell, not the fleet. Rails and operators call them on each cell's internal registry address
instead (`api_url` in the [GitLab Rails configuration](#gitlab-rails-configuration)). The Legacy Cell's registry is
still addressed as `registry.gitlab.com`, which goes through the router, so it needs to move to an internal address of
its own.

## Routing algorithm for /jwt/auth

Every `/jwt/auth` request is classified by its `scope` parameters first, and only falls back to the
credential when the scopes cannot decide.

**Write scopes decide when the request has any; otherwise the pull scopes decide.** Only those scopes — the
*deciding scopes* — are resolved and compared against each other, and the rest are never consulted. Write scopes
take priority because a write scope names the repository the client's *next* request is going to, while the pull
scopes that accompany it are context for that operation, not destinations of their own.

```mermaid
flowchart TD
  Start([Request to /jwt/auth]) --> HasRepo{"At least one<br>repository scope?"}
  Basic{"Routable by the<br>Basic token?"}

  HasRepo -- no --> Basic
  HasRepo -- yes --> HasWrite{"At least one write scope?<br>push, delete or *"}

  HasWrite -- yes --> WriteDecide[The write scopes decide]
  HasWrite -- no --> HasPull{"At least one<br>pull scope?"}
  HasPull -- yes --> PullDecide[The pull scopes decide]
  HasPull -- no --> Basic

  WriteDecide --> Cap{"More distinct routes<br>than the cap?"}
  PullDecide --> Cap
  Cap -- yes --> ErrCap([Return 400 UNSUPPORTED])
  Cap -- no --> AllResolved{"Does every deciding route<br>resolve to a cell?"}
  AllResolved -- "no, or a lookup failed" --> Basic
  AllResolved -- yes --> Same{"Do they all resolve<br>to the same cell?"}
  Same -- yes --> RouteScope[Route to that cell]
  Same -- no --> ErrMixed([Return 400 UNSUPPORTED])

  Basic -- yes --> RouteBasic[Route to that cell]
  Basic -- no --> Legacy[Fall back to the Legacy Cell]
```

Only a route the Topology Service places on a cell names that cell. A deciding route that resolves to no cell
leaves the request undecided, even when the other deciding routes agree, and so does a failed lookup: neither is
ever substituted with an address, such as the Legacy Cell's. Both fall through to the Basic token, which then routes
the request just as it routes one with no repository scope.

### The un-routable response

When the deciding scopes resolve to more than one cell the request cannot be served at all, and the router answers
`400 UNSUPPORTED`. Exceeding the cap on distinct routes answers the same way, carrying its own message: both are the
scope set asking for something the router cannot do.

The response is `400 Bad Request` with an
[OCI-shaped error body](https://github.com/opencontainers/distribution-spec/blob/main/spec.md#error-codes):

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json

{
  "errors": [
    {
      "code": "UNSUPPORTED",
      "message": "a single token cannot cover repositories on different cells",
      "detail": {
        "scopes": ["repository:group-a/image:push", "repository:group-b/image:push"]
      }
    }
  ]
}
```

`UNSUPPORTED` names the actual condition: it is the *scope set* that cannot be served. Nothing is wrong with the
credential or with the user's permissions, which is what rules out the alternatives:

| Status | Why not |
| --- | --- |
| `401 UNAUTHORIZED` | Reserved by the token spec for invalid credentials; invites a re-authentication that cannot help. |
| `403 DENIED` | Claims an authorization decision the router never made, and hides these responses among genuine permission failures. |
| `5xx` | Advertises a transient fault, inviting retries that can never succeed. |

Two requirements on the response itself:

- Send `Content-Type: application/json` with a non-empty `errors` array, or the message will not reach the user.
- Do not attach a `WWW-Authenticate` header — on a `4xx` it reads as an authentication challenge rather than an error.

## Flows

The flows below are adapted from the Container Registry's
[upstream flows](https://gitlab.com/gitlab-org/container-registry/-/tree/master/docs), with the HTTP Router and cells
added. They focus on routing, so some details behind the registry may be stale.

### Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker login registry.gitlab.com
  Note over Client,Cell2: Ask user for credentials and encode them in base64, using the format `username:password`
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer realm="https://gitlab.com/jwt/auth",service="container_registry"
  Client->>RouterAll: GET /jwt/auth?account=<username>&client_id=docker&offline_token=true&service=container_registry<br>Authorization:    Basic amR... (base64-encoded `username:password`)
  RouterAll->>RouterAll: No repository scope, so route by the Basic token: by its login when the<br>password is plain, by what the token encodes when it is a routable token.<br>A token that is not routable falls back to the Legacy Cell.
  RouterAll->>Cell2: GET /jwt/auth?account=<username>&client_id=docker&offline_token=true&service=container_registry<br>Authorization:    Basic amR... (base64-encoded `username:password`)
  Note over Client,Cell2: This is only for authentication, not authorization (note `offline_token=true`)
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."}
  Client->>RouterRegistry: GET /v2/<br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Token-routed: classify by the Bearer token
  RouterRegistry->>Cell2: GET /v2/<br>Authorization: Bearer eyJ...
  Cell2->>Client: 200 OK
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?account=<username>&client_id=docker&offline_token=true&service=container_registry` | `Basic amR...` | No repository scope: route by the Basic token — by its login for a plain password, by the token's contents for a routable token, else the Legacy Cell |
| 10 | `GET /v2/` | `Bearer eyJ...` | Token-routed: classify by the Bearer token |

### Pull - Private Repository - Without Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker pull registry.gitlab.com/mygroup/myproj:latest
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer realm="https://gitlab.com/jwt/auth",service="container_registry"
  Client->>RouterAll: GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry
  RouterAll->>RouterAll: Classify by scope: no write scopes, so the pull scopes decide.<br>`mygroup/myproj` resolves to Cell 2.
  RouterAll->>Cell2: GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry
  Note over Client,Cell2: The `Authorization` header is not set in this request,<br>nor is there an `account=<username>` query parameter
  Cell2->>Client: 403 Forbidden<br>{"errors":[{"code":"DENIED","message":"access forbidden"}]}
  Client->>Client: Error response from daemon: denied: access forbidden
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry` | None | Classify by scope: no write scopes, so the pull scopes decide |

### Pull - Private Repository - With Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  participant D as Metadata Database
  participant S as GCS
  Client->>Client: docker pull registry.gitlab.com/mygroup/myproj:latest
  Client->>RouterRegistry: GET /v2/
  Note over Client,S: The `Authorization` header is not set in this request
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized
  Note over Client,S: The client asks for authorization to pull from the target repository
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:pull&service=container_registry<br>Authorization:    Basic amR... (base64-encoded `username:password`)
  RouterAll->>RouterAll: Classify by scope: no write scopes, so the pull scopes decide.<br>The Basic token is not consulted.
  RouterAll->>Cell2: GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:pull&service=container_registry<br>Authorization:    Basic amR...
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."}
  Client->>RouterRegistry: GET registry.gitlab.com/v2/mygroup/myproj/manifests/latest<br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route
  RouterRegistry->>Cell2: GET /v2/mygroup/myproj/manifests/latest<br>Authorization: Bearer eyJ...
  Cell2->>D: Look up the manifest for tag `latest` in `mygroup/myproj`
  D->>Cell2: Manifest payload
  Note over Client,S: Unlike configs and layers, manifests are served directly by the registry for content negotiation.<br>The payload is stored in the metadata database, so object storage is not involved.
  Cell2->>Client: 200 OK<br>{"schemaVersion": ...}
  Client->>RouterRegistry: GET registry.gitlab.com/v2/mygroup/myproj/blobs/<config digest><br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route
  RouterRegistry->>Cell2: GET /v2/mygroup/myproj/blobs/<config digest><br>Authorization: Bearer eyJ...
  Cell2->>S: HEAD /<bucket>/docker/registry/v2/blobs/sha256/<config digest>
  Cell2->>Cell2: Build pre-signed URL
  Cell2->>Client: 307 Temporary Redirect<br>Location: https://storage.googleapis.com/<bucket>/docker/registry/v2/blobs/sha256/<config digest>
  Client->>S: GET https://storage.googleapis.com/<bucket>/docker/registry/v2/blobs/sha256/<config digest>
  loop For each layer in manifest
    Client->>RouterRegistry: GET registry.gitlab.com/v2/mygroup/myproj/blobs/<layer digest><br>Authorization: Bearer eyJ...
    RouterRegistry->>RouterRegistry: Classify by route
    RouterRegistry->>Cell2: GET /v2/mygroup/myproj/blobs/<layer digest><br>Authorization: Bearer eyJ...
    Cell2->>S: HEAD /<bucket>/docker/registry/v2/blobs/sha256/<layer digest>
    Cell2->>Cell2: Build pre-signed URL
    Cell2->>Client: 307 Temporary Redirect<br>Location: https://storage.googleapis.com/<bucket>/docker/registry/v2/blobs/sha256/<layer digest>
    Client->>S: GET https://storage.googleapis.com/<bucket>/docker/registry/v2/blobs/sha256/<layer digest>
  end
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:pull&service=container_registry` | `Basic amR...` | Classify by scope: no write scopes, so the pull scopes decide. The Basic token is never consulted |
| 10 | `GET /v2/mygroup/myproj/manifests/latest` | `Bearer eyJ...` | Classify by route |
| 16 | `GET /v2/mygroup/myproj/blobs/<config digest>` | `Bearer eyJ...` | Classify by route |
| 23 | `GET /v2/mygroup/myproj/blobs/<layer digest>` (once per layer, in loop) | `Bearer eyJ...` | Classify by route |

### Pull - Public Repository - Without Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker pull registry.gitlab.com/mygroup/myproj:latest
  Client->>RouterRegistry: GET /v2/
  Note over Client,Cell2: The `Authorization` header is not set in this request
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer realm="https://gitlab.com/jwt/auth",service="container_registry"
  Client->>RouterAll: GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry
  RouterAll->>RouterAll: Classify by scope: no write scopes, so the pull scopes decide.<br>`mygroup/myproj` resolves to Cell 2.
  RouterAll->>Cell2: GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry
  Note over Client,Cell2: The `Authorization` header is not set in this request,<br>nor is there an `account=<username>` query parameter
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."}
  Note over Client,Cell2: Same as the manifest/blob steps for pulling private images with login
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?scope=repository:mygroup/myproj:pull&service=container_registry` | None | Classify by scope: no write scopes, so the pull scopes decide |

### Pull - Public Repository - With Login

Same steps as without login, but here step 6 includes the authorization header with the Basic token and an
`account=<username>` query parameter.

The classification is unchanged: the pull scopes decide, and the Basic token is never consulted. Per the
[routing algorithm](#routing-algorithm-for-jwtauth), the credential is only reached when no repository scope can
decide, which is never the case for a `docker pull`.

### Push - Private Repository - Without Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker push registry.gitlab.com/mygroup/myproj:2.0.0
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized
  Client->>RouterAll: GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry
  RouterAll->>RouterAll: Classify by scope: `push` is a write scope, so the write scopes<br>decide. `mygroup/myproj` resolves to Cell 2.
  RouterAll->>Cell2: GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry
  Note over Client,Cell2: The `Authorization` header is not set in this request,<br>nor is there an `account=<username>` query parameter
  Cell2->>Client: 403 Forbidden
  Client->>RouterAll: Retry
  RouterAll->>RouterAll: Classify by scope: the write scopes decide, as before
  RouterAll->>Cell2: Retry
  Cell2->>Client: 403 Forbidden
  Client->>Client: denied: access forbidden
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry` | None | Classify by scope: the write scopes decide (`push` is the write action), and the `pull` action on the same scope is context, not a second destination |
| 10 | `GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry` (retry) | None | Classify by scope: the write scopes decide, as at step 6 |

### Push - Private Repository - With Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker push registry.gitlab.com/mygroup/myproj:2.0.0
  Client->>RouterRegistry: GET /v2/
  Note over Client,Cell2: The `Authorization` header is not set in this request
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:push,pull&service=container_registry<br>Authorization:    Basic amR... (base64-encoded `username:password`)
  Note over Client,Cell2: Now the client asks for authorization to push to the target repository
  RouterAll->>RouterAll: Classify by scope: the write scopes decide.<br>The Basic token is not consulted.
  RouterAll->>Cell2: GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:push,pull&service=container_registry<br>Authorization:    Basic amR...
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."}
  Note over Client,Cell2: Requests continue as described in *. All requests to the registry go through the HTTP Router (registry.gitlab.com),<br>which classifies by the repository in the path, and include an `Authorization` header with the token received in step 9.
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?account=<username>&scope=repository:mygroup/myproj:push,pull&service=container_registry` | `Basic amR...` | Classify by scope: the write scopes decide (`push` is the write action). The Basic token is never consulted |

`*` See [*Uploading the image*](#uploading-the-image).

### Push - Public Repository - Without Login

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2
  Client->>Client: docker push registry.gitlab.com/mygroup/myproj:2.0.0
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized
  Client->>RouterAll: GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry
  RouterAll->>RouterAll: Classify by scope: the write scopes decide.<br>`mygroup/myproj` resolves to Cell 2.
  RouterAll->>Cell2: GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry
  Note over Client,Cell2: The `Authorization` header is not set in this request,<br>nor is there an `account=<username>` query parameter
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."} (granting `pull` only)
  Note over Client,Cell2: Requests continue as described in *. All requests to the registry go through the HTTP Router (registry.gitlab.com),<br>which classifies by the repository in the path, and include an `Authorization` header with the token received in step 9.<br>The blob `HEAD` requests succeed on the granted `pull` scope. The first upload request,<br>`POST /v2/mygroup/myproj/blobs/uploads/`, fails with `401 Unauthorized` and `error="insufficient_scope"`.
  Client->>Client: denied: requested access to the resource is denied
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?scope=repository:mygroup/myproj:push,pull&service=container_registry` | None | Classify by scope: the write scopes decide (`push` is the write action) |

The write scopes decide the routing even though Cell 2 goes on to refuse the write. Routing reads the scope the
client *asked* for; whether that scope is granted is the cell's decision, one layer down.

### Push - Public Repository - With Login

Same steps as for pushing to a private repository with login, and the same classification: the write scopes decide.

### Uploading the image

Where the push flows stop — at the token in step 9 — the upload begins. Blobs go up first and the manifest last.
Every request names `mygroup/myproj` in its path, so the registry router classifies all of them by route and never
consults the token.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant Cell2 as Cell 2
  participant D as Metadata Database
  participant S as GCS
  Note over Client,S: The client holds the token from *Push*, scoped `repository:mygroup/myproj:push,pull`
  loop For each layer and the config blob
    Client->>RouterRegistry: HEAD /v2/mygroup/myproj/blobs/<digest><br>Authorization: Bearer eyJ...
    RouterRegistry->>RouterRegistry: Classify by route
    RouterRegistry->>Cell2: HEAD /v2/mygroup/myproj/blobs/<digest><br>Authorization: Bearer eyJ...
    Cell2->>Client: 404 Not Found<br>The blob is not in this repository yet
    Client->>RouterRegistry: POST /v2/mygroup/myproj/blobs/uploads/<br>Authorization: Bearer eyJ...
    RouterRegistry->>RouterRegistry: Classify by route — the upload start carries the repository
    RouterRegistry->>Cell2: POST /v2/mygroup/myproj/blobs/uploads/<br>Authorization: Bearer eyJ...
    Cell2->>Client: 202 Accepted<br>Location: /v2/mygroup/myproj/blobs/uploads/<uuid>
    Client->>RouterRegistry: PATCH /v2/mygroup/myproj/blobs/uploads/<uuid><br>Authorization: Bearer eyJ... (chunked uploads only)
    RouterRegistry->>RouterRegistry: Classify by route — the upload session URL carries the repository
    RouterRegistry->>Cell2: PATCH /v2/mygroup/myproj/blobs/uploads/<uuid><br>Authorization: Bearer eyJ...
    Cell2->>Client: 202 Accepted<br>Range: 0-<offset>
    Client->>RouterRegistry: PUT /v2/mygroup/myproj/blobs/uploads/<uuid>?digest=<digest><br>Authorization: Bearer eyJ...
    RouterRegistry->>RouterRegistry: Classify by route — the upload session URL carries the repository
    RouterRegistry->>Cell2: PUT /v2/mygroup/myproj/blobs/uploads/<uuid>?digest=<digest><br>Authorization: Bearer eyJ...
    Cell2->>S: Write the blob
    Cell2->>Client: 201 Created
  end
  Note over Client,S: The manifest is pushed last, once every blob it references is in place
  Client->>RouterRegistry: PUT /v2/mygroup/myproj/manifests/2.0.0<br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route
  RouterRegistry->>Cell2: PUT /v2/mygroup/myproj/manifests/2.0.0<br>Authorization: Bearer eyJ...
  Cell2->>D: Write the manifest
  Cell2->>Client: 201 Created
```

### Cross-repository blob mounting when the repositories are on the same cell

Instead of re-uploading a layer's bytes, a client can ask the registry to link it in from another repository: `POST /v2/<target>/blobs/uploads/?mount=<digest>&from=<source>`. The client must name `from=` itself — there is no registry-side lookup by digest — so this only happens when the client has seen the blob before and recorded where (Docker and `containerd` track it in the local content store). A client without that record just uploads.

A mount needs `mygroup/target:push,pull` plus `mygroup/source:pull`, so the client requests **two** `scope=repository` parameters at once. That is what matters for routing: the HTTP Router (gitlab.com) must classify a request naming two repositories. The [routing algorithm](#routing-algorithm-for-jwtauth) decides on the write scopes alone — `mygroup/target:push,pull` is the only write scope, so the pull-only scope is never consulted. Both repositories live on Cell 2 here, so the mount can be served.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant Cell2 as Cell 2
  Client->>Client: docker push registry.gitlab.com/mygroup/target:2.0.0
  Note over Client,Cell2: The client already knows `mygroup/source` as a mount candidate, so it asks for<br>both scopes in its initial token request (see *Push - Private Repository - With Login*)
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:mygroup/source:pull<br>Authorization:    Basic amR...
  RouterAll->>RouterAll: The write scopes decide: `mygroup/target:push,pull` is the only one, and the<br>Topology Service resolves it to Cell 2. The pull-only scope is not consulted.
  RouterAll->>Cell2: GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:mygroup/source:pull<br>Authorization:    Basic amR...
  Note over Client,Cell2: Rails grants `mygroup/source:pull` only if the user may actually read it
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."} (covering both repositories)
  Client->>RouterRegistry: HEAD /v2/mygroup/target/blobs/<layer digest><br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route
  RouterRegistry->>Cell2: HEAD /v2/mygroup/target/blobs/<layer digest><br>Authorization: Bearer eyJ...
  Cell2->>Client: 404 Not Found
  Note over Client,Cell2: The layer is missing in the target repository, but the client remembers having<br>seen it in `mygroup/source`, so it offers that repository as a mount candidate
  Client->>RouterRegistry: POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=mygroup/source<br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route, by `mygroup/target` only<br>(the `from=` repository is not used for routing)
  RouterRegistry->>Cell2: POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=mygroup/source<br>Authorization: Bearer eyJ...
  Note over Client,Cell2: Auth middleware adds a pull requirement on `mygroup/source` and checks the token,<br>before the mount handler runs
  alt Blob resolvable in mygroup/source
    Cell2->>Client: 201 Created
    Note over Client,Cell2: Mounted within Cell 2. Zero bytes transferred.
  else Blob absent or unmountable in mygroup/source
    Cell2->>Client: 202 Accepted
    Note over Client,Cell2: A normal upload session is opened, and the client falls through<br>to uploading the blob into `mygroup/target`
  end
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:mygroup/source:pull` | `Basic amR...` | Classify by scope: the write scopes decide, and `mygroup/target:push,pull` is the only one, which the Topology Service resolves to Cell 2. The pull-only `mygroup/source` scope is not consulted |
| 6 | `HEAD /v2/mygroup/target/blobs/<layer digest>` | `Bearer eyJ...` | Classify by route |
| 10 | `POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=mygroup/source` | `Bearer eyJ...` | Classify by route, using `mygroup/target` only |

Notes:

- If Rails withholds `mygroup/source:pull` from the token — the user genuinely has no read access to the source — the mount receives `401`; the client abandons the mount and uploads the blob normally.
- A client that only discovers the mount candidate mid-push takes an extra round trip: the mount is rejected with `401` and a `WWW-Authenticate` scope list naming both repositories, and the client re-requests the token with exactly the two scopes in step 2. The router classification is the same either way.
- Two scopes naming two cells does **not** produce [the un-routable response](#the-un-routable-response) here, because that check runs only *among* the deciding scopes. Both the mount `POST` and the `/jwt/auth` request are routed by the target repository, and the source repository influences neither — which is invisible while both live on Cell 2. See the next section, where they diverge.

### Cross-repository blob mounting when the repositories are on different cells

Here the target `mygroup/target` lives on Cell 2 and the source `othergroup/source` on Cell 3. The mount can never succeed — Cell 2 has no record of the source repository and no access to Cell 3 object storage — and we accept that limitation within the scope of this project. What matters is *how* it fails.

Routing is unchanged from the same-cell case: only `mygroup/target:push,pull` is a write scope, so the write scopes decide alone and the cross-cell source never enters the decision. The mismatch surfaces one layer down, in Rails: Cell 2 drops the scope it cannot resolve and mints a token covering only `mygroup/target`, so the mount fails its auth check. The client gives up on mounting and uploads the blob normally — **the push still succeeds**, only the byte-saving optimization is lost.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant Cell2 as Cell 2<br>(mygroup/target)
  participant Cell3 as Cell 3<br>(othergroup/source)
  Client->>Client: docker push registry.gitlab.com/mygroup/target:2.0.0
  Note over Client,Cell3: Same starting point as the same-cell case: the client knows `othergroup/source`<br>as a mount candidate and asks for both scopes in its initial token request
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:othergroup/source:pull<br>Authorization:    Basic amR...
  RouterAll->>RouterAll: The write scopes decide: `mygroup/target:push,pull` is the only one, and the<br>Topology Service resolves it to Cell 2. The pull-only `othergroup/source` scope<br>is not consulted, so the cross-cell split never reaches the routing decision.
  RouterAll->>Cell2: GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:othergroup/source:pull<br>Authorization:    Basic amR...
  Note over Client,Cell3: Rails on Cell 2 cannot find `othergroup/source` in its own database, so it grants<br>no access for that scope and simply drops it. The request still succeeds.
  Cell2->>Client: 200 OK<br>{"token": "eyJ..."} (covering only `mygroup/target:push,pull`)
  Client->>RouterRegistry: POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=othergroup/source<br>Authorization: Bearer eyJ...
  RouterRegistry->>RouterRegistry: Classify by route, by `mygroup/target` only<br>(the `from=` repository is not used for routing)
  RouterRegistry->>Cell2: POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=othergroup/source<br>Authorization: Bearer eyJ...
  Note over Client,Cell3: Cell 2 knows nothing about `othergroup/source` and cannot read Cell 3 storage,<br>so the mount could never succeed. Auth middleware runs first and rejects the request.
  Cell2->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer ...,error="insufficient_scope"
  Client->>Client: The requested scope was not granted, so abandon the mount
  Client->>RouterRegistry: POST /v2/mygroup/target/blobs/uploads/<br>Authorization: Bearer eyJ... (plain upload, no mount parameters)
  RouterRegistry->>RouterRegistry: Classify by route
  RouterRegistry->>Cell2: POST /v2/mygroup/target/blobs/uploads/<br>Authorization: Bearer eyJ...
  Cell2->>Client: 202 Accepted<br>Location: /v2/mygroup/target/blobs/uploads/<uuid>
  Note over Client,Cell3: The push completes by uploading the blob, as in *Uploading the image*. Cell 3 is never contacted.
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /jwt/auth?account=<username>&scope=repository:mygroup/target:push,pull&scope=repository:othergroup/source:pull` | `Basic amR...` | Classify by scope: the write scopes decide, and `mygroup/target:push,pull` is the only one, which resolves to Cell 2. The pull-only `othergroup/source` scope is not consulted, so the request stays routable despite naming two cells |
| 6 | `POST /v2/mygroup/target/blobs/uploads/?mount=<digest>&from=othergroup/source` | `Bearer eyJ...` | Classify by route, using `mygroup/target` only. The `from=` repository is invisible to the router |
| 11 | `POST /v2/mygroup/target/blobs/uploads/` | `Bearer eyJ...` | Classify by route |

Notes:

- The router behaves identically here and in the previous section, and never has to know that the source repository lives elsewhere. Only the outcome differs, and it differs inside Rails.
- Dropping the unresolvable scope is ordinary Rails behavior, not something Cells adds. [`Auth::ContainerRegistryAuthenticationService#process_repository_access`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/services/auth/container_registry_authentication_service.rb) resolves each scope through [`ContainerRegistry::Path#repository_project`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/container_registry/path.rb) — a plain `Project.where_full_path_in` query against the cell's own database — and `#scopes` `compact`s away the `nil`s, so the response is still `200` with a token for whichever scopes did resolve.
- A client that reacts to the `401` by re-requesting the token gets the same token back — Rails drops the unresolvable scope for the same reason — and abandons the mount one round trip later.
- This is why the mixed-cell check runs only among the deciding scopes, never across both kinds: [an un-routable response](#the-un-routable-response) here would turn a degraded-but-working push into a failed one.
- From the client's point of view the failure is indistinguishable from the same-cell case where the user lacks read access to the source repository.

### User from Cell 2 pulling an image from a private repository on Cell 3

Authentication runs before authorization
in [`JwtController#authenticate_project_or_user`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/controllers/jwt_controller.rb),
so Cell 3 rejects the unknown credential with `401 UNAUTHORIZED` before the repository is looked at, where an
anonymous client asking for the same repository gets `403 DENIED` from
`Auth::ContainerRegistryAuthenticationService`.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2<br>(user)
  participant Cell3 as Cell 3<br>(othergroup/private)
  Client->>Client: docker pull registry.gitlab.com/othergroup/private:latest
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer realm="https://gitlab.com/jwt/auth",service="container_registry"
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:othergroup/private:pull&service=container_registry<br>Authorization:    Basic amR... (cell-2 credential)
  RouterAll->>RouterAll: Classify by scope. `othergroup/private` resolves to Cell 3.<br>The user's home cell plays no part in the decision.
  RouterAll->>Cell3: GET /jwt/auth?account=<username>&scope=repository:othergroup/private:pull&service=container_registry<br>Authorization:    Basic amR...
  Note over Client,Cell3: Cell 3 has no record of this user or this credential, and authentication runs<br>before authorization, so the request is rejected before visibility is considered
  Cell3->>Client: 401 Unauthorized<br>{"errors":[{"code":"UNAUTHORIZED","message":"HTTP Basic: Access denied..."}]}
  Client->>Client: Error response from daemon: unauthorized: HTTP Basic: Access denied
  Note over Client,Cell3: Cell 2 is never contacted at any point
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?account=<username>&scope=repository:othergroup/private:pull&service=container_registry` | `Basic amR...` | Classify by scope: the pull scopes decide, and `othergroup/private` resolves to Cell 3, not to the user's home cell |

### User from Cell 2 pulling an image from a public repository on Cell 3

The same cross-cell shape with the repository made public. Logged out it behaves exactly as
[*Pull - Public Repository - Without Login*](#pull---public-repository---without-login), so this section is only
about the logged-in client: Cell 3 receives a Cell 2 credential it cannot verify.

In the current implementation, authentication runs first, so it returns a `401` before visibility is ever
consulted — meaning **logging in breaks a public pull that works logged out**. This is a known limitation of this
design.

The [*GitLab - Anonymous fallback for publicly readable repositories*](#gitlab---anonymous-fallback-for-publicly-readable-repositories)
proposal would lift it, but that proposal is tentative and not part of this design's commitments. The diagram shows
both outcomes: the `401` that is returned today, and the anonymous grant the proposal would enable.

```mermaid
sequenceDiagram
  autonumber
  participant Client as Docker Client
  participant RouterAll as HTTP Router<br>(gitlab.com)
  participant RouterRegistry as HTTP Router<br>(registry.gitlab.com)
  participant CellLegacy as Legacy Cell
  participant Cell2 as Cell 2<br>(user)
  participant Cell3 as Cell 3<br>(othergroup/public)
  Client->>Client: docker pull registry.gitlab.com/othergroup/public:latest
  Client->>RouterRegistry: GET /v2/
  RouterRegistry->>RouterRegistry: Token-routed, and there is no Bearer token to route on,<br>so proxy to the Legacy Cell
  RouterRegistry->>CellLegacy: GET /v2/
  CellLegacy->>Client: 401 Unauthorized<br>WWW-Authenticate: Bearer realm="https://gitlab.com/jwt/auth",service="container_registry"
  Client->>RouterAll: GET /jwt/auth?account=<username>&scope=repository:othergroup/public:pull&service=container_registry<br>Authorization:    Basic amR... (cell-2 credential)
  RouterAll->>RouterAll: Classify by scope. `othergroup/public` resolves to Cell 3.<br>The Basic token is not consulted.
  RouterAll->>Cell3: GET /jwt/auth?account=<username>&scope=repository:othergroup/public:pull&service=container_registry<br>Authorization:    Basic amR...
  alt Today
    Cell3->>Cell3: Cannot verify a cell-2 credential, so authentication fails.<br>Authorization never runs.
    Cell3->>Client: 401 Unauthorized<br>{"errors":[{"code":"UNAUTHORIZED","message":"HTTP Basic: Access denied..."}]}
    Client->>Client: Error response from daemon: unauthorized: HTTP Basic: Access denied
  else With the proposed anonymous fallback (tentative)
    Cell3->>Cell3: Cannot verify a cell-2 credential, so authentication fails.<br>Keep the anonymous result and let authorization run. The failure is still logged.
    Note over Client,Cell3: Authorization then asks whether an anonymous actor may read `othergroup/public`.<br>For a publicly readable registry the answer is yes.
    Cell3->>Client: 200 OK<br>{"token": "eyJ..."} (pull scope, granted anonymously)
    Note over Client,Cell3: The pull proceeds as in *Pull - Private Repository - With Login* from step 10 on,<br>against Cell 3.
  end
  Note over Client,Cell3: Cell 2 is never contacted in either case
```

| Step # | Method & Path | Auth Header | How to classify |
| --- | --- | --- | --- |
| 2 | `GET /v2/` | None | Token-routed, with no token to route on, so fall back to the Legacy Cell |
| 6 | `GET /jwt/auth?account=<username>&scope=repository:othergroup/public:pull&service=container_registry` | `Basic amR...` | Classify by scope: the pull scopes decide, and `othergroup/public` resolves to Cell 3, not to the user's home cell |

## Implementation

### Routable tokens

The credential is the router's last resort before the Legacy Cell. It decides every `/jwt/auth` request whose
scopes cannot decide — see the [routing algorithm](#routing-algorithm-for-jwtauth) — and every
`registry.gitlab.com` endpoint that carries no repository in its path. A credential that does not have a routable
token's shape produces no error: it silently falls back to the Legacy Cell. That includes a Basic header that is not
valid base64 or has no `username:password` separator. A credential that has a routable token's shape but a corrupt
payload is rejected instead, with `400`, or `500` for a CI job token whose payload is not JSON. This matches how the
router already treats the same token in a `Bearer`, `PRIVATE-TOKEN`, or `JOB-TOKEN` header. All these tokens need to
be routable:

| Credential | Routable today |
| --- | --- |
| CI job token | No |
| OAuth access token | No |
| Personal access token | Yes |
| Deploy token | No |
| Registry Bearer token | No |
| Stateless access token | No |

The flows above are drawn against that target state: every step that routes by a Basic or Bearer token
assumes the credential is already routable. Until a row reads *Yes*, the router cannot decode that
credential and the request falls back to the Legacy Cell instead. The Legacy Cell cannot verify a credential
issued by another cell, so that request fails with `401`: every row is a prerequisite for serving users outside the
Legacy Cell, not an optimization.

A plain password has no row because it is exempt: the router never decodes it, and routes by the login
sent alongside it instead (see [*Basic token: `username:password`*](#basic-token-usernamepassword)). That branch
does not wait on this table.

A routable token is routable only once the HTTP Router has a rule that decodes it. A token that carries a cell id
but has no rule falls back to the Legacy Cell exactly like one that carries nothing. The stateless access token
reads *No* for that reason: it carries `c`, but the router has no `glsat-` rule yet. It is issued only while
`duo_workflow_use_token_issuer` is enabled, so the gap opens when that flag rolls out. Any new credential that can
authenticate on `/jwt/auth` adds a row here and ships with its HTTP Router rule. Until it is routable, its prefix
also belongs in the plain-password guard, so the router does not look up the login sent with it.

### A separate HTTP Router instance for registry.gitlab.com

`registry.gitlab.com` and `gitlab.com` carry different traffic classified by different algorithms, and the sequence
diagrams above show them as two separate routers for that reason.

The HTTP Router already supports this: it is deployed as several
[Workers](https://gitlab.com/gitlab-org/cells/http-router/-/blob/main/docs/workers.md), independently deployed
Cloudflare Workers running the same codebase, differing only in their Wrangler config and the Cloudflare routes
pointing at them. Each Worker serves one traffic scope in one environment. A new `registry` scope gets one Worker per
environment, bound to `registry.gitlab.com/*` in production. It takes that traffic while the `catchall` Workers keep
everything else, which gives the registry its own deployments, error budget and dashboards.

Note that the split is by hostname, not by concern: `/jwt/auth` lives on `gitlab.com` and so stays with the `catchall`
Workers, even though it is part of the registry flow.

### What the HTTP Router must add

The [routing algorithm](#routing-algorithm-for-jwtauth) asks for more than the declarative rulesets can express today:
a rule matches a single `scope` parameter with a regex and classifies on it, while the algorithm has to read every
scope a request carries, pick the deciding ones and resolve each of them. Implementing it on top of the rulesets is
part of this project.

It also asks the router for something it has never done: the router classifies and proxies today, while
[the un-routable response](#the-un-routable-response) has it answer a request itself, returning `400` with a JSON
body without contacting a cell at all.

Resolving the deciding scopes, though, needs nothing new from the Topology Service. `Classify` does take a list of
claims, but treats the list as an ordered fallback chain and returns the first claim that matches, so one call
cannot resolve several scopes independently of each other. The router therefore issues one single-claim `Classify`
per deciding scope and fans the calls out concurrently: the wall-clock cost stays one round trip however many
scopes the request carries, and a scope that resolves to no cell is simply that call's own answer.

Two limits keep that fan-out from becoming an amplification vector. `/jwt/auth` is unauthenticated — it is where a
client goes to *get* a token — so anyone can send a request carrying as many `scope` parameters as they like, and
left alone each one becomes a claim lookup against the Topology Service that the whole fleet routes through.

- **Deduplicate first.** Scopes classify by the top-level route of their repository path, so
  `repository:group-a/img1:pull` and `repository:group-a/img2:pull` are one lookup rather than two. The router
  resolves the *distinct* routes among the deciding scopes, which collapses the ordinary multi-scope request — a
  build pulling several images from one group — to a single call.
- **Then cap the distinct routes**, answering [`400 UNSUPPORTED`](#the-un-routable-response) above the cap. The
  Topology Service already bounds every multi-claim entry point it exposes for this reason: `Classify` rejects a
  fallback chain longer than five claims, and `ListRecords` bounds its claim types the same way.

The cap belongs in router configuration rather than in a constant. Distinct routes that all live on one cell are a
legitimately routable request, so a cap set too low rejects real traffic, and nothing in today's registry traffic
says where the ceiling sits. Ship it at ten, export the distinct-route count per request as a metric, and tighten
on the evidence.

The fan-out also reads the topology once per route instead of once per request, so routes resolved either side of a
cell move can disagree and produce a `400 UNSUPPORTED` that a retry clears. `Classify` already resolves its whole
fallback chain in a single batched claim-store read and applies the first-match rule afterwards, so an RPC
returning one result per claim would be a thin addition on top of what the store does today — it would close that
window and collapse the fan-out to one read. Deduplicated, the realistic request carries one or two distinct
routes, which does not earn the permanent API surface; revisit it if either the races or the fan-out volume turn
out to matter.

### Topology Service

#### Registry address configuration

`registry_address` is a new key. Each cell entry in the Topology Service configuration gains the address of the
registry local to that cell, alongside the `address` it already carries:

```toml
[[cells]]
id = 1
address = "my.cell-1.example.com"
registry_address = "registry.my.cell-1.example.com"
```

The key is optional, and a cell without a registry leaves it unset. Like `address`, the value is a host with an
optional `:port`, returned to callers exactly as configured. Configuration validation rejects two cells sharing a
`registry_address`, skipping unset values. Unlike `address`, it is **not** indexed for reverse lookup: the mTLS
decoder maps a client certificate's CN to a cell's role through `address`, and that role carries write authority
over the cell's slice of the claims namespace, so a certificate naming the registry hostname must not inherit it.
`CellInfo` gains the same field, so `GetCells` exposes it too.

#### Classify RPC response

`Classify` answers a `PROXY` action with a `proxy` message carrying the address of the cell it resolved. This project
adds a **second address field** to that message, rather than a way to ask for one address or the other: `ProxyInfo`
gains a `registry_address`, filled from the cell's new configuration key, and each caller reads the field it needs.
The `registry` Workers read `proxy.registry_address`; everything that routes web traffic keeps reading `proxy.address`.
`ClassifyRequest` does not change. Every `Classify` path fills the field — the claims chain, session prefix, cell ID
and `FIRST_CELL` — so a registry address comes back however the `registry` Workers resolve the cell, token-routed requests
included.

```proto
// The network endpoints of the target cell.
message ProxyInfo {
  // Existing field, unchanged. The address of the target cell, as a host with
  // an optional :port.
  string address = 1;

  // New. The address serving the container registry for the target cell, as
  // a host with an optional :port. Empty when the cell has no registry
  // configured — callers resolving a registry endpoint must treat an empty
  // value as a miss and must not fall back to `address`, which serves web
  // traffic on a different endpoint.
  string registry_address = 2;
}
```

The registry needs no new lookup, only a different address projected out of a cell that a lookup has already matched.
The [fan-out above](#what-the-http-router-must-add) resolves each deciding scope with a single-claim `Classify` — the
same claim lookup the `catchall` Workers already issue for `/jwt/auth` — so a `ClassifyRegistry` RPC would duplicate the
entire input surface, `type`/`value` and the claims chain both, to express nothing new. That leaves two ways to get
the second address out of the call that already exists: a `target` argument on `ClassifyRequest` — `web` or
`registry` — selecting which address `proxy.address` carries, or a second field carrying it alongside. Two things
decide for the second field:

- **One field projecting two endpoints cannot fail closed.** A new router asking an old server for the registry
  target has the argument dropped as an unknown field and gets a *web* address back under the name of a registry
  one, with nothing logged anywhere. That misroute is undetectable unless the response also echoes the target it
  honored, so the argument drags a second field in behind it regardless. Disjoint fields delete the hazard instead
  of detecting it: against an old server `proxy.registry_address` is simply absent, the router reads an empty
  string, and the request fails closed.
- **`target` would carry no per-request information.** The registry gets
  [its own HTTP Router Workers](#a-separate-http-router-instance-for-registrygitlabcom), bound to `registry.gitlab.com/*`,
  so every `Classify` call those Workers make wants the registry address and every call the `catchall` Workers make
  wants the web address. A value that is constant for a whole deployment is configuration, not a request parameter.

What a response field gives up is a server-side miss. `Classify` cannot know which address its caller is after, so a
cell with no `registry_address` answers `PROXY` with the field empty rather than `NotFound` — and a success stays
cached roughly an order of magnitude longer than a `NotFound` does. `ClassifyPages` does answer a matched cell without a
`pages_address` as a miss, but it can afford to: a dedicated RPC knows which address its caller wants, and one
serving both cannot. The caller owns the miss instead, which is why the contract sits in the proto comment where
every generated client carries it. Configuring `registry_address` on every cell **before** anything reads it keeps
the case from arising at all, so that rollout step lands ahead of the field itself.

`ClassifyPages` otherwise stays as it is. It resolves a claims-only fallback chain and returns a flat
`pages_address`, so it is not merely a projection of `Classify` over the same inputs, and it is already serving
traffic; reworking it onto `ProxyInfo` is churn this project does not need. The precedent set here is for what comes
after: a further cell-local address is another field on `ProxyInfo` rather than a third RPC.

### GitLab - Anonymous fallback for publicly readable repositories

> **Status: tentative.** This section is a proposal, not a commitment of this design. It will be revisited once a
> proof of concept against `JwtController` confirms the approach. Until then, a logged-in user pulling a public image
> from another cell receives `401`.

Routing by repository scope means a cell regularly receives `/jwt/auth` requests carrying a credential it cannot
verify, because the credential belongs to the user's home cell. `JwtController` authenticates before it authorizes,
so left alone it answers `401` before the repository's visibility is ever consulted. A logged-in user would then
fail to pull a public image that a logged-out user gets without trouble — **logging in breaks a public pull**. See
[*User from Cell 2 pulling an image from a public repository on Cell 3*](#user-from-cell-2-pulling-an-image-from-a-public-repository-on-cell-3).

The proposal is for GitLab Rails to let an unverifiable credential fall back to the anonymous outcome, so that a
publicly readable repository grants `pull` regardless of the credential presented. The anonymous path itself already
exists and already returns the right answer for both visibilities — `pull` for a public repository, `403 DENIED` for a
private one. It is only never reached, because authentication renders `401` first.

Key implementation details to watch for:

- **Narrow the fallback to credentials that belong to another cell.** Degrading *every* authentication failure to
  anonymous changes behavior for every GitLab install: a mistyped password would return a working anonymous token on a
  public repository, and `403` in place of today's `401` on a private one. A routable credential already carries its
  home cell id in its payload, so the cell can fall back only when the credential is well-formed but minted
  elsewhere — and single-cell installs, which have no cell id to carry, keep today's behavior untouched. This depends
  on [routable tokens](#routable-tokens) covering the credential in question.
- **Rate limiting must keep applying.** `/jwt/auth` must not become a way to guess credentials without limit, and the
  existing IP ban and failure accounting must still win over the fallback.
- **There is more than one way out of authentication.** The failure branch is the obvious one, but a missing personal
  access token raises an exception instead, and the controller turns that into the same `401`.
- **No write scope can widen.** Anonymous abilities are read-only, so the fallback can grant `pull` at most. This
  falls out of the existing authorization code rather than needing to be enforced.
- **Failures stay in the authentication log.** A cross-cell fallback should remain visible rather than silently
  succeeding.

### Cell configuration requirements

#### Container Registry configuration

Each cell's Container Registry must be configured with:

1. **Public Endpoint**: All cells use `registry.gitlab.com` as the public host
2. **Internal Communication**: Each cell uses internal URLs (`api_url`) for cell-to-registry communication
3. **Cell-Specific Keys**: Each cell has its own signing keys for JWT token validation
4. **Internal Notifications**: Registry pushes notifications to cell Rails using internal networking

#### GitLab Rails configuration

GitLab Rails requires minimal configuration changes:

```yaml
# GitLab Rails configuration for Cell
gitlab:
  registry:
    enabled: true
    host: registry.gitlab.com  # Public endpoint
    port: 443
    api_url: http://registry-cell-1.internal:5000/  # Internal registry URL
    key: /path/to/cell-1-registry.key  # Same key as registry for JWT validation
    issuer: cell-1-gitlab-issuer  # Cell-specific issuer
```

### Network architecture

The HTTP Router handles all external routing, while Cells use internal networking:

```mermaid
graph TB
    subgraph "External Traffic"
        User[Docker Client]
        Router[HTTP Router<br>registry.gitlab.com]
    end

    subgraph "Cell 1 Internal Network"
        Rails1[GitLab Rails<br>cell-1-rails.internal]
        Registry1[Container Registry<br>registry-cell-1.internal]
        Registry1 -->|Notifications| Rails1
        Rails1 -->|JWT Validation| Registry1
    end

    subgraph "Cell 2 Internal Network"
        Rails2[GitLab Rails<br>cell-2-rails.internal]
        Registry2[Container Registry<br>registry-cell-2.internal]
        Registry2 -->|Notifications| Rails2
        Rails2 -->|JWT Validation| Registry2
    end

    User --> Router
    Router -->|Routed Traffic| Registry1
    Router -->|Routed Traffic| Registry2

    style Router fill:#ff9900
    style Registry1 fill:#6699ff
    style Registry2 fill:#6699ff
```

## Related documents

- [GitLab Cells Infrastructure Architecture](infrastructure/_index.md)
- [HTTP Router Routes (`routes.ts`)](https://gitlab.com/gitlab-org/cells/http-router/-/blob/main/src/routes.ts)
- [HTTP Router Configuration](https://gitlab.com/gitlab-org/cells/http-router/-/blob/main/docs/config.md)
- [HTTP Router Rulesets](https://gitlab.com/gitlab-org/cells/http-router/-/tree/main/config/ruleset)
- [Topology Service Implementation](https://gitlab.com/gitlab-org/cells/topology-service)
- [Container Registry Auth Request Flow](https://gitlab.com/gitlab-org/container-registry/-/blob/master/docs/auth-request-flow.md) - Most accurate Docker flows documentation
- [Container Registry Cross Repository Blob Mount](https://gitlab.com/gitlab-org/container-registry/-/blob/master/docs/cross-repository-blob-mount.md)

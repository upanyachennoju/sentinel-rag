---
layout: handbook-page-toc
title: "ADR 009: Verifying LOCAL_CA attestations"
description: "This ADR records how users and the GitLab CLI verify LOCAL_CA attestations: which component checks the certificate and the identity, the cosign commands, and what verifiers need from GitLab."
---

## Context

[ADR 007](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/007_attestations_private_dedicated_self_hosted/)
decided that attestations which can't use public Sigstore infrastructure are
signed by a certificate authority (CA) whose key is stored in PostgreSQL. We
call this the `LOCAL_CA` attest method. Each project has its own CA.
[ADR 008](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/008_signing_local_ca_attestations/)
records how we sign: each attestation gets a leaf certificate issued by the
project's CA, and its Sigstore bundle embeds the certificate.

This ADR records how we verify `LOCAL_CA` attestations, and which component
checks the certificate and the identity. ADR 007 planned for `glab` to:

1. Fetch the leaf's public key from the Attestations API.
1. Run `cosign verify-blob-attestation --key` to check the signature.
1. Check, in its own code, that the certificate was issued by a trusted CA and
   that its subject matches the repository.

Since then, ADR 008 moved the identity from the certificate's Common Name (CN)
to a URI Subject Alternative Name (SAN), which cosign reads natively. cosign
can now perform all of these checks itself, as it already does for Sigstore
attestations.

## Options considered

### Option A: check the certificate in `glab`, then give cosign the public key

`glab` validates the leaf certificate against the project's CA, checks its
validity and key usage, and compares its URI SAN with the expected identity,
using Go's X.509 APIs. It then extracts the public key from that certificate
and runs `cosign verify-blob-attestation --key`, which checks the signature,
the artifact digest and the predicate type.

Pros:

- Follows the original ADR 007 design.
- Doesn't need the Fulcio issuer extension in the certificate.
- Smaller bundles, because they don't embed the certificate.

Cons:

- Certificate validation and SAN matching become `glab` code that we own and
  test.
- The leaf certificate has to be stored and served separately from the bundle.
- The cosign command alone doesn't check the certificate or the identity, so
  users who verify without `glab` need extra steps.

### Option B: let cosign check the certificate and identity

The signer embeds the leaf certificate in the bundle. `glab` passes the
project's CA to cosign as a trusted root, together with the expected identity
and issuer. cosign checks the certificate chain, the identity, the signature,
the artifact digest and the predicate type.

Pros:

- Reuses cosign's certificate verification instead of adding our own.
- cosign alone reproduces the verification, including offline.
- Matches how `glab` already verifies Sigstore attestations.

Cons:

- The CA must be provided in Sigstore's trusted root format.
- Bundles are larger, because they embed the leaf certificate.

Neither option is more secure by itself. Both need the expected identity and
the trusted CA to come from a trusted source.

## Decision

**We chose Option B: cosign checks the certificate, the identity and the
signature.** `glab` only gives cosign the inputs for those checks: a trusted
root built from the project's CA certificates, the expected identity and the
expected issuer. The sections below go through each part of that.

This reuses the checks that cosign already performs for Sigstore attestations,
instead of adding our own to `glab`. It also means anyone can reproduce a
`glab` verification with cosign alone, including offline.

As of December 2026:

- The signing side is built, behind the `slsa_provenance_statement` feature
  flag. GitLab 19.6 embeds the leaf certificate in the bundle, and the
  Attestations API returns the signing method and the CA certificates.
- The cosign commands below work. They were tested with cosign v3.1.3 and v3.1.6.
- `glab` support for `LOCAL_CA` is in development.

### Verification command

Given the bundle, the artifact and the project's CA certificate
(`ca.crt.pem`), verification is:

```shell
cosign trusted-root create \
  --fulcio 'url=https://gitlab.example.com,certificate-chain=ca.crt.pem' \
  --no-default-fulcio --no-default-rekor --no-default-ctfe --no-default-tsa \
  --out trusted-root.json

cosign verify-blob-attestation \
  --bundle attestation.bundle \
  --trusted-root trusted-root.json \
  --type slsaprovenance1 \
  --certificate-identity 'https://gitlab.example.com/my-group/my-project//.gitlab-ci.yml@refs/heads/main' \
  --certificate-oidc-issuer 'https://gitlab.example.com' \
  --insecure-ignore-tlog \
  --insecure-ignore-sct \
  -- artifact.txt
```

The first command builds the trusted root in the same way as signing does
([ADR 008](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/008_signing_local_ca_attestations/#certificate-chain-check-at-signing-time)).
The second command checks the attestation:

| Flag | Why |
|---|---|
| `--bundle` | The attestation's Sigstore bundle, which embeds the leaf certificate. |
| `--trusted-root` | Trusts the project's CA instead of public Sigstore's trust root. |
| `--type slsaprovenance1` | Accepts only SLSA provenance v1. |
| `--certificate-identity` | The identity that the leaf certificate's URI SAN must equal. |
| `--certificate-oidc-issuer` | The instance URL, which the leaf certificate's issuer extension must equal. |
| `--insecure-ignore-tlog`, `--insecure-ignore-sct` | Skip the two transparency log checks, which `LOCAL_CA` bundles can't pass. See below. |
| `-- artifact.txt` | The artifact, whose digest the provenance must name. The `--` stops a file name from being read as a flag. |

Compared with verifying a Sigstore attestation, `LOCAL_CA` verification adds
`--trusted-root`, `--insecure-ignore-tlog` and `--insecure-ignore-sct`. The
other flags are the same.

A successful run shows that:

- The leaf certificate chains to the project's CA.
- Its URI SAN equals the expected identity, and its issuer extension equals the
  instance URL.
- The leaf key signed SLSA provenance v1 for this artifact's digest.

`--insecure-ignore-tlog` and `--insecure-ignore-sct` are required because
`LOCAL_CA` bundles have no Rekor entry and no signed certificate timestamp
(SCT). ADR 007 disables Rekor for them, and their certificates don't come from
Fulcio, so they're not in a certificate transparency log. The two flags don't
turn off the certificate chain, identity or signature checks. Trust rests on
the project's CA in the trusted root rather than on a public log. Verification
therefore shows that a certificate issued by the project's CA signed the
attestation, not that the signature was publicly recorded.

cosign is replacing `--insecure-ignore-tlog` with `--rekor-threshold=0`. The
plan is to deprecate the old flag in cosign v3 and remove it in v4
([cosign issue 5229](https://github.com/sigstore/cosign/issues/5229)). When
that happens, the flag we pass changes, and this decision doesn't.

### One trusted root entry for each CA certificate

GitLab creates one CA for each project and doesn't rotate it yet. The
Attestations API still returns a list of CA certificates, so that attestations
signed by an earlier CA stay verifiable once rotation exists. Verifiers trust
every certificate in the list, including the ones marked inactive.

Each CA certificate goes in its own file, with one `--fulcio` option for each
file:

```shell
cosign trusted-root create \
  --fulcio 'url=https://gitlab.example.com,certificate-chain=ca-1.crt.pem' \
  --fulcio 'url=https://gitlab.example.com,certificate-chain=ca-2.crt.pem' \
  --no-default-fulcio --no-default-rekor --no-default-ctfe --no-default-tsa \
  --out trusted-root.json
```

We don't join the certificates into one file. cosign reads a
`certificate-chain` file as a single chain: the last certificate is the root,
and the others are its intermediates. A leaf issued by any CA except the last
one then fails the chain check. Each project CA is a separate root, so each one
needs its own entry. cosign accepts a leaf certificate when any CA in the
trusted root issued it.

### Inspecting the leaf certificate

To see what a bundle's leaf certificate contains, including its identity,
issuer extension and validity period, decode it from the bundle:

```shell
jq -r '.verificationMaterial.certificate.rawBytes' attestation.bundle \
  | base64 -d \
  | openssl x509 -inform DER -noout -text
```

### Why the signature can't be forged

Without the project's CA private key, an attacker can't produce a certificate
that chains to that CA. Each project has its own CA, so a certificate issued
for another project fails the chain check, even if its identity matched.

The identity is the pipeline's `ci_config_ref_uri`, prefixed with the
instance's protocol. It names the project, the CI configuration file and the
ref:

```plaintext
<instance URL>/<project path>//<CI configuration file>@<ref>
```

GitLab generates this value, not the job, and it has the same format as the
`ci_config_ref_uri` claim in
[CI/CD ID tokens](https://docs.gitlab.com/ci/secrets/id_token_authentication/).
A project with a custom CI/CD configuration path has that path in the
identity. A verifier that passes the full identity accepts only attestations
whose certificate carries exactly that identity.

This relies on the CA private key staying secret. Anyone who can read it, which
needs database access and the instance's encryption keys, can issue valid
certificates for the project. This includes instance administrators, and
anyone who has a backup together with its secrets. Online verification also
trusts the instance that serves both the CA certificates and the bundle.
Pinning a CA certificate fetched earlier protects against the instance serving
a different CA later, but not against theft of the CA key.

### What verifiers need from GitLab

To verify online, `glab` gets three things from the
[Attestations API](https://docs.gitlab.com/api/attestations/):

1. **The signing method** of each attestation. `glab` uses the Sigstore path
   for `sigstore` and the `LOCAL_CA` path for `local_ca`. It never falls back
   to the other path.
1. **The project's CA certificates.** `glab` trusts every certificate that the
   API returns, with one `--fulcio` entry for each.
1. **The bundle.**

`glab` works out the expected identity and issuer itself, never from the
certificate:

- The issuer is the instance URL.
- The identity is any pipeline of the project. `glab` passes
  `--certificate-identity-regexp '^<project URL>//'`, with the project URL
  escaped. The `//` is the separator that GitLab writes after the project
  path, so the expression matches this project only.

Online, both values come from the project's `web_url`. A user who wants to
accept only one CI configuration file and ref pins the full identity by
running cosign with `--certificate-identity`, as in the example above.

### Offline verification

A user who has the bundle, the artifact and the project's CA certificate can
verify without access to GitLab, with the two commands above. The CA
certificate must come from a trusted source, for example fetched from GitLab in
advance and pinned.

## Consequences

### Positive

- No X.509 validation code in `glab`.
- Users can reproduce the checks that `glab` performs with cosign alone.
- Sigstore and `LOCAL_CA` verification have the same shape, and differ mainly
  in the flags passed to cosign.
- A certificate issued by another project's CA fails the chain check. This
  also means a new project that reuses an old path can't produce attestations
  that verify against a pinned copy of the old project's CA.

### Negative

- Verifiers must build or download a trusted root in Sigstore format.
- Bundles are larger, because they embed the leaf certificate.
- Verification fails once the leaf certificate expires, because cosign checks
  it against the current time.
- Attestations name the project's path at signing time. After a project is
  renamed or transferred, `glab` builds the identity from the new path, so it
  rejects older attestations. To verify those, the user runs cosign with the
  identity that names the old path.

## References

- [ADR 007: Attestations for private repositories, GitLab dedicated and self-managed instances](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/007_attestations_private_dedicated_self_hosted/)
- [ADR 008: Signing LOCAL_CA attestations](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/008_signing_local_ca_attestations/)
- [Attestations API](https://docs.gitlab.com/api/attestations/)
- [cosign certificate identity options](https://github.com/sigstore/cosign/blob/main/cmd/cosign/cli/options/certificate.go)
- [cosign trusted-root create](https://github.com/sigstore/cosign/blob/main/doc/cosign_trusted-root_create.md)
- [cosign verify-blob-attestation](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify-blob-attestation.md)
- [Fulcio certificate specification](https://github.com/sigstore/fulcio/blob/main/docs/certificate-specification.md)

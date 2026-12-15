---
layout: handbook-page-toc
title: "ADR 007: Attestations for private repositories, GitLab dedicated and self-managed instances"
description: "This ADR establishes the mechanisms through which software attestations can be achieved in situations where public Sigstore infrastructure cannot be used."
---

## Background

The ~"group::build security" group, part of the SSCS stage, is working towards
providing users with
[SLSA Level 3 Provenance Attestations](/handbook/engineering/architecture/design-documents/slsa_level_3/).
As a simplified summary, in the [context of GitLab](/handbook/engineering/architecture/design-documents/slsa_level_3/),
a provenance statement is a JSON document that correlates the SHA-256 sum of an
artifact or an OCI container with the build information. A worker then performs a
[digital signature](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/004_attestation_in_sidekiq/),
called a provenance attestation, stored as a "Sigstore Bundle" blob.

These digital signatures are kicked off by the background worker, but they
leverage what is known as the "public-good" Sigstore infrastructure. More
information is available in the [Sigstore Overview](https://docs.sigstore.dev/about/overview/)
page. This "public-good" infrastructure is not suitable for private
repositories, and self-managed and dedicated deployments for reasons highlighted
below.

This ADR captures our decision to perform signatures using a per-project
certificate authority (CA) whose key is stored within PostgreSQL, and documents
our rationale for doing so. Additionally, this ADR contains information
regarding our decision to not use Rekor, or any other transparency log or
timestamp authority, in these cases, while a permanent decision is made
regarding its usage.

Additionally, it highlights the new UX our users will leverage in order to use
this functionality, as well as what technical mechanisms will be used in this
integration.

### Why this change is required

The points highlighted below, specifically the disclosure of information to
Rekor and the difficulty of the integration with Sigstore for self-managed and
Dedicated deployments, show that our current implementation is not viable for
these kinds of customers.

By implementing the changes in this ADR, we are able to sign attestations in
the control plane for every repository type and deployment type, by leveraging
already existing infrastructure in a cost-effective way. By using the proposed
solution our users are able to easily configure their pipelines to generate
attestations which can then be verified before consumption, preventing supply
chain attacks for our most security conscious users.

### References

- [[Discussion] UX to enable SLSA provenance generation (#547903)](https://gitlab.com/gitlab-org/gitlab/-/work_items/547903#note_2748278333)
- [ADR 002: Generate SLSA Provenance in GitLab Rails backend](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/002_provenance_generation_location/)
- [ADR 004: Bundle cosign with GitLab Rails, perform attestation in GitLab Rails backend](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/004_attestation_in_sidekiq/)
- [ADR 006: Enable the creation of SLSA Level 3 Attestations for OCI images](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/006_signing_with_sbom_and_provenance_in_oci/)
- [Cosign Image Signatures. The protocol format explained!](https://medium.com/sigstore/cosign-image-signatures-77bab238a93)
- [Phase 5: OCI Containers Attestation (#20683) · Epic · gitlab-org](https://gitlab.com/groups/gitlab-org/-/work_items/20683)
- [Signing artifacts, attesting builds, and why you should do both](https://some-natalie.dev/blog/signing-attesting-builds/)
- [SLSA • Build: Requirements for producing artifacts](https://slsa.dev/spec/v1.2/build-requirements)
- [SLSA • Provenance](https://slsa.dev/spec/v1.1/provenance)
- [SLSA Level 3 Provenance Attestations](/handbook/engineering/architecture/design-documents/slsa_level_3/)
- [OpenBao chart | GitLab Docs](https://docs.gitlab.com/charts/charts/openbao/)
- [GitLab Secrets Manager (OpenBao) | GitLab Docs](https://docs.gitlab.com/administration/secrets_manager/#openbao-architecture)

## Desired user experience (UX)

Changes will be required to the UX specified in the [SLSA level 3 provenance attestations](https://docs.gitlab.com/ci/pipeline_security/slsa/level_3/)
page.

A new CI/CD variable controls whether to use a local CA. This optional
variable, `ATTEST_METHOD`, accepts two possible values: `SIGSTORE`, or
`LOCAL_CA`. This value defaults to `SIGSTORE` for public projects in GitLab.com,
and `LOCAL_CA` for private repositories, GitLab dedicated and self-managed.

`ATTEST_METHOD` applies to both `ATTEST_BUILD_ARTIFACTS` and
`ATTEST_CONTAINER_IMAGES`. Like those variables, it's read only from the
`variables` keyword in `.gitlab-ci.yml`. Variables set anywhere else, such as
project, group, instance or pipeline variables, are ignored. The value is
case-insensitive and surrounding whitespace is ignored. Any other value falls
back to the default.

GitLab creates a project's CA the first time the project produces a `LOCAL_CA`
attestation.

Specifically, the new UX will look as follows:

```yaml
build-job:
  stage: build
  variables:
    ATTEST_BUILD_ARTIFACTS: true
    ATTEST_METHOD: LOCAL_CA
  script:
    - echo "Hello, $GITLAB_USER_LOGIN!"
    - echo "Hello, $GITLAB_USER_LOGIN!" > test.txt
  artifacts:
    paths:
      - test.txt
```

Here's an example of the UX with the optional value not included. In this case
the behavior will be to use the default value.

```yaml
build-job:
  stage: build
  variables:
    ATTEST_BUILD_ARTIFACTS: true
  script:
    - echo "Hello, $GITLAB_USER_LOGIN!"
    - echo "Hello, $GITLAB_USER_LOGIN!" > test.txt
  artifacts:
    paths:
      - test.txt
```

Users of this feature can override this default value. The rationale for
allowing users to override this value is twofold. Firstly, this gives users who
are able to use Sigstore in a self-managed instance the choice to use Sigstore.
Secondly, making this value explicit allows us to add other values, such as
other BYOK providers.

Our current behavior is to disallow `SIGSTORE` for private projects, which is
preserved: a non-public (private or internal) project that sets
`ATTEST_METHOD: SIGSTORE` is not attested. Public projects can choose
`LOCAL_CA`.

## Technical background

Largely, the Sigstore public good infrastructure authenticates with OIDC, and
then if the authentication is successful, performs a signature. The identity of
the signature, will be dependent on what identity is used to authenticate
against that OIDC server. An example of an identity would be a username or
email, although in this process we authenticate as a repository/branch
combination.

The threat model clarifies what the signature means:

> Under normal operation (no Sigstore compromise), verifying a "keyless" signature from `user@example.com` using the ExampleIdP identity provider at a given timestamp guarantees that the signature was created by a signer who successfully authenticated to Sigstore using that identity at that time.

### On the usage of the above mechanism for private repositories on GitLab.com

While this is suitable for public projects, where the artifacts and container
images are known to the public and not sensitive, private projects within
GitLab.com may not wish to disclose this information publicly. Here is an
example attestation for a container: [Rekor Search](https://search.sigstore.dev/?uuid=108e9186e8c5677a23c91a821a2732ffad83e22d730c98dee8af822aaaaac5fe512fdc8eabebc6fd).
Information disclosed is: hash of the binary, name of the organization, name of
the project, name of the repository and builder, among other details.

As of this point, the assumption is that disclosure of information is acceptable
for public projects, but unacceptable for private projects. Due to this,
`SIGSTORE` attestations are only allowed for public projects. `LOCAL_CA`
attestations are never sent to public infrastructure, so they're allowed for
every project.

### On the usage of the above mechanism for self-managed and dedicated deployments

In addition to the point above about information disclosure for private
projects, there is an additional constraint that prevents the usage of
"public-good" Sigstore infrastructure for self-managed and dedicated
deployments.

In the explanation above, there is a mention of the "OpenID Provider". These are
restricted by default, and Fulcio maintains an allowlist. In the case of
GitLab.com, we've performed specific work to ensure our OIDC provider is added
to the list, as tracked in the "[Use GitLab.com as an OIDC provider for cosign (#10254)](https://gitlab.com/groups/gitlab-org/-/work_items/10254)"
ticket.

In the case of self-managed and dedicated deployments, each of our customers
would need to create an MR similar to [this one](https://github.com/sigstore/fulcio/pull/1327)
in order for their instance to be allowed. This is not practical or advisable to
do, and the changes highlighted in this ADR would prevent our customers from
having to go through this process.

### On Rekor

#### What is Rekor

From: [An Introduction to Rekor — Chainguard Academy](https://edu.chainguard.dev/open-source/sigstore/rekor/an-introduction-to-rekor/):

> Rekor stores records of artifact metadata, providing transparency for
> signatures and therefore helping the open source software community monitor
> and detect any tampering of the software supply chain. On a technical level,
> it is an append-only (sometimes called "immutable") data log that stores
> signed metadata about a software artifact, allowing software consumers to
> verify that a software artifact is what it claims to be. You could think of
> Rekor as a bulletin board where anyone can post, and the posts cannot be
> removed, but it's up to the viewer to make informed judgements about what to
> believe.
> [...]
> Users of Rekor also have an offline method for determining whether a
> particular entry exists in a Rekor log by leveraging inclusion proofs, which
> are enabled through Merkle trees. Merkle trees are a data structure that
> enable a party to use cryptographic hash functions — a way of mapping
> potentially large values to relatively short digests — to prove that a piece
> of data is contained within a much larger data structure. This proof is
> accomplished by providing a series of hashes to the user, hashes that if
> recombined prove to the user that an entry is indeed in the Rekor log.
> Sigstore users can "staple" such an inclusion proof to an artifact, attaching
> the inclusion proof next to an artifact in a repository, and therefore proving
> that the artifact is indeed included in Rekor. For a detailed description of
> Merkle trees and inclusion proofs, refer to the helpful resources section at
> the end of this chapter.

Key characteristics of Rekor are:

- Immutable
- Tamper-resistant

More information on the role that Rekor plays in public infrastructure is
available in the [Threat Model](https://docs.sigstore.dev/about/threat-model/)
page. Additional research into Rekor, and how to potentially replicate that behavior
in-house, can be found in the [Explore designs for multi-tenant attestations (#21881)](https://gitlab.com/groups/gitlab-org/-/work_items/21881)
page.

#### Is use of an immutable, tamper-resistant log a requirement for SLSA L3?

There is an additional [potential requirement around a replacement for Rekor](https://gitlab.com/gitlab-org/gitlab/-/work_items/590549#note_3326516370).
Fundamentally though, the use of Rekor is associated with the usage of Sigstore
and not a requirement under SLSA L3. The only two requirements exclusive to L3
are "Unforgeable", and "Isolated":

- **Unforgeable**: Provenance MUST be strongly resistant to forgery by tenants.
- **Isolated**: The build platform ensured that the build steps ran in an isolated environment, free of unintended external influence.

More discussion in https://gitlab.com/gitlab-org/gitlab/-/work_items/590549#note_3326516370

## Decision: Perform signing using a key stored in PostgreSQL

A full discussion of the options reviewed can be found on the "[Investigate Options for self-managed/customer owned Sigstore. (#590549)](https://gitlab.com/gitlab-org/gitlab/-/work_items/590549)"
ticket.

After carefully reviewing our options, considering aspects such as complexity of
implementation, ease of use for our customers, as well as security and other
aspects, we've decided to:

- Perform signing using a per-project root CA whose key is stored in
  PostgreSQL, and a new leaf certificate and key for every attestation. More
  detail below.
- Hold off on the decision to implement a tamper-resistant log of attestations,
  based on the discussion [in this comment](https://gitlab.com/gitlab-org/gitlab/-/work_items/590549#note_3326516370).
  In the meantime, `LOCAL_CA` attestations do not use Rekor or a timestamp
  authority (TSA) until a decision is made on the issue.

### Disabling Rekor and timestamp authorities

`LOCAL_CA` signing is configured so that cosign doesn't contact any
transparency log or timestamp authority.

Without a transparency log or TSA, there is no trusted record of when an
attestation was signed. Verifiers check the signing certificate against the
current time, so the certificate has to stay valid for as long as the
attestation needs to be verifiable. This is why leaf certificates are
long-lived.

### Key generation and storage

At a high-level, there are two types of keys in this solution:

- A root certificate authority (CA) key for each project.
- A leaf key and certificate for each attestation. The leaf certificate is
  issued by the project's CA, and its private key is discarded after signing.
  See [Generation of ephemeral keys for signing](#generation-of-ephemeral-keys-for-signing).

Each project's CA is stored in PostgreSQL, with the private key encrypted at
rest. Handling of these keys is done in accordance with the
[Secure coding development guidelines](https://docs.gitlab.com/development/secure_coding_guidelines/#handling-credentials),
specifically the "Handling Credentials" section, as private keys are explicitly
mentioned there. Also relevant to this decision are the
[GitLab Cryptography Standard](/handbook/security/policies_and_standards/cryptographic-standard/) and
the [Encryption Standard](https://internal.gitlab.com/handbook/security/policies_and_standards/standards/encryption-standard/).

Keys use ECDSA on the P-256 curve, and certificates are signed with SHA-256.
RSA was also viable, but we chose ECDSA for its security and performance
characteristics. Both meet the policies linked above.

The following example creates a CA certificate with these algorithms and
the extensions a CA needs. It runs as plain Ruby, for example in `irb`, and
its validity periods are examples. See the
[CA Certificate section of the OpenSSL documentation](https://ruby.github.io/openssl/OpenSSL.html#module-openssl-ca-certificate)
for background.

```ruby
require 'openssl'
require 'securerandom'

# Example values, in seconds. The CA must outlive every leaf certificate it issues.
ca_validity = 5 * 365 * 24 * 60 * 60 # 5 years
clock_skew = 5 * 60 # 5 minutes, backdates not_before

ca_key = OpenSSL::PKey::EC.generate('prime256v1')
ca_name = OpenSSL::X509::Name.new([%w[CN ca], %w[DC gitlab]])

ca_cert = OpenSSL::X509::Certificate.new
ca_cert.version = 2 # X.509 v3
ca_cert.serial = SecureRandom.random_number(1...(2**159))
ca_cert.not_before = Time.now - clock_skew
ca_cert.not_after = Time.now + ca_validity
ca_cert.public_key = ca_key
ca_cert.subject = ca_name
ca_cert.issuer = ca_name

extension_factory = OpenSSL::X509::ExtensionFactory.new
extension_factory.subject_certificate = ca_cert
extension_factory.issuer_certificate = ca_cert

ca_cert.add_extension(extension_factory.create_extension('basicConstraints', 'CA:TRUE', true))
ca_cert.add_extension(extension_factory.create_extension('keyUsage', 'keyCertSign,cRLSign', true))
ca_cert.add_extension(extension_factory.create_extension('subjectKeyIdentifier', 'hash'))

ca_cert.sign(ca_key, OpenSSL::Digest.new('SHA256'))
```

CA operations sit behind an abstraction, so that a different key store, such
as a cloud KMS, can be added later to support BYOK without changing how leaf
certificates are built.

Each attestation records which method signed it, so the method stays known
even if the CA that signed it is later removed.

Key rotation and revocation are out of scope for this ADR.

### Generation of ephemeral keys for signing

This section is superseded by
[ADR 008: Signing LOCAL_CA attestations](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/008_signing_local_ca_attestations/).

In summary, each attestation is signed with a new ECDSA P-256 key. The
project's CA issues a leaf certificate for that key, with the identity in a URI
Subject Alternative Name, for example
`https://gitlab.example.com/my-group/my-project//.gitlab-ci.yml@refs/heads/main`.
The certificate is long-lived and stored in the attestation's bundle, and the
private key is discarded after signing.

ADR 008 also records how cosign is configured to sign offline, how signing
material is kept private, and what each attestation records about how it was
signed.

### Signature verification

This section is superseded by
[ADR 009: Verifying LOCAL_CA attestations](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/009_verifying_local_ca_attestations/).

In summary, the attestation's bundle embeds the leaf certificate, and
`cosign verify-blob-attestation` checks the certificate chain, the identity and
the signature. `glab` gives cosign a trusted root built from the project's CA
certificates, the expected identity for the project, and the instance URL as
the expected issuer.

ADR 009 also records how to verify with cosign alone, including offline, what
a successful verification shows, and why the signature can't be forged.

### Positive Consequences

- No external services for this feature, it is entirely self-contained.
  `LOCAL_CA` signing contacts no Sigstore, Rekor or TSA service, and uses the
  `cosign` binary that GitLab already ships for Sigstore attestations
  ([ADR 004](/handbook/engineering/architecture/design-documents/slsa_level_3/decisions/004_attestation_in_sidekiq/)).
- Would work well in combination with
  [BYOK](https://gitlab.com/gitlab-org/gitlab/-/work_items/590549#note_3326459572)
  in a future iteration, through the abstraction described above.
- Relatively small engineering footprint and cost.
- Does not require any new services to be created or maintained.
- Supports all environments and all repository types.
- Each project has its own CA, so one project's CA can't issue certificates
  that verify for another project.
- No instance or project configuration is required.

### Negative Consequences

- Does not include a solution in terms of a tamper-proof, immutable record of
  signatures, such as Rekor, or a trusted signing time. This is a temporary
  situation until a permanent solution is found. See [this comment](https://gitlab.com/gitlab-org/gitlab/-/work_items/590549#note_3326516370)
  for more information.
- CA private keys are encrypted with the instance's encryption keys. As with
  other encrypted data, backups must include the instance's secrets.
- Signing relies on a recent version of `cosign` being available wherever
  attestations are signed.

## Testing, Performance and Availability

To ensure high-levels of availability and robust performance, several
measures will be put in place by the SSCS stage's Build Security team:

- Manual testing of the attestation process in production behind a feature flag,
  to prevent accidental impacts to other GitLab users.
- End-to-end tests for our `cosign` integration will provide assurance
  for our `cosign` upgrade.
- We will implement extensive test coverage, particularly for failure scenarios.
  This will ensure the appropriate measures are in place to allow for the
  graceful handling of outages.
- Sidekiq jobs will be configured to retry as appropriate to ensure that sporadic
  outages do not lead to persistent failures in SLSA attestation generation.
- This feature will only be enabled for users who specifically opt-in.
- We will use Sidekiq's default [retry configuration](https://docs.gitlab.com/development/sidekiq/#retries) for
  dealing with transient failures. We have also flagged our worker as having
  [external dependencies](https://docs.gitlab.com/development/sidekiq/worker_attributes/#jobs-with-external-dependencies).
  This applies to `SIGSTORE` attestations. `LOCAL_CA` attestations don't depend
  on Sigstore services.

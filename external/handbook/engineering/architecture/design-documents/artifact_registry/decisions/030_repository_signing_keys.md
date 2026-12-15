---
title: "Artifact Registry ADR 030: Repository Signing Keys"
status: accepted
owning-stage: "~devops::package"
description: "One OpenPGP key design signs Debian and RPM repository metadata: an encrypted, namespace-scoped credential in a per-format table, behind a signer"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Summary

Debian and RPM clients trust a repository only when its metadata carries an OpenPGP signature from a key they already
hold. This ADR gives both formats one key design. A key belongs to a
namespace and to one format, and each hosted repository, and each virtual repository with only hosted members, selects a
key of its format. The private key is an encrypted credential, and code reaches it only through a signer. The key is RSA
with no expiry, so every supported client accepts it. The registry signs only metadata built from hosted content, never
a package, and a rotation gives clients both keys so they can move at their own pace.

## Motivation

The Debian and RPM repository formats both need a key that signs repository metadata. apt verifies the signature on the
`Release` file, which lists a hash for each index, and each index lists a hash for each package. `dnf` verifies the
signature on `repomd.xml`, which lists the checksums of the other metadata files. Both clients accept only OpenPGP.

Without one decision, each format spec designs its own key, with its own encryption, encryption-key rotation and shred
code. Three properties make a wrong design costly:

1. **The key becomes the customer's trust root.** Each client keeps its own copy of the public key. The registry cannot
   change that copy, so every change of key touches every client.
1. **The clients choose the algorithm.** apt, rpm and `dnf` each accept a different set of key types, and the set
   changes between releases. A key that one supported release rejects is a key that some customers cannot use.
1. **It is a signing secret under FIPS.** A leaked key lets anyone sign metadata that the customer's clients trust, and
   the signing must still run inside the Go FIPS module.

### Goals

- One key design serves Debian and RPM, with the same encryption, encryption-key rotation and shred mechanisms.
- Every supported client release verifies the signature, in FIPS mode too.
- A customer can rotate a key without breaking clients that follow the published keys, apart from one confirmation of
  the new key on each RPM host.
- Crypto-shredding a namespace destroys its signing keys.

### Non-Goals

- Signing packages. Package signatures stay the publisher's job.
- Customer key import and private-key export.
- A KMS or HSM backend.
- Format detail: the key endpoint, the length of a rotation overlap, the `Valid-Until` window, and the customer notice
  for a key switch. The Debian and RPM specs decide these.

## Proposal

**One OpenPGP key design serves Debian and RPM. A key is a namespace resource of one format, in that format's own
table, and a hosted repository, or a virtual repository with only hosted members, selects it. The key is an encrypted
credential that code reaches only through a signer, and the registry signs only metadata built from hosted content.**

The decision sets these constraints:

| Constraint | Machine-checkable |
|---|---|
| A signing key belongs to a namespace and to one format. Each signing Debian or RPM repository selects a key of its own format, and a second during a rotation. | Yes: the schema refuses a selection of a key from another format. |
| Keys are managed through namespace-level routes. Changing the key a repository selects needs `create_repository` on the namespace, authorized as [ADR-021](021_authorization.md#permissions) sets. They add no permission. | Yes: a principal with only repository-level roles cannot create a key or change a selection. |
| The private key is stored only as an encrypted credential, so encryption-key rotation and shredding cover it. Only the signer reads it. | Yes: every key table is covered by encryption-key rotation, and no code but the signer reads the private key. |
| No route accepts a private key or returns one. | Yes: no request or response in the management API carries a private key. |
| The key is RSA of 3072 or 4096 bits in OpenPGP v4, every signature uses SHA-256 or better, and the key has no expiry. | Yes: a generated key has these properties, and every supported client release verifies its signature. |
| The Go standard library generates the RSA key and computes the signature, inside the FIPS module. The signing code sits outside the gate that forbids SHA-1, because the v4 key fingerprint uses SHA-1. | Yes: with the FIPS module enabled, the signing code generates RSA of the requested size, and its signature verifies. |
| The registry uses only the RSA paths of [`ProtonMail/go-crypto`](https://github.com/ProtonMail/go-crypto). | Yes: no code imports any other part of it. |
| The registry signs only metadata built from hosted content, and never changes the bytes of a package. A remote repository relays upstream metadata and its signature unchanged. A virtual repository selects a key only while all its members are hosted, and adding a remote member to it is refused. | Yes: a package keeps its uploaded hash, a relayed upstream signature verifies against the upstream key, and a virtual repository with a key refuses a remote member. |
| Once audit logging exists, creating, rotating or deleting a key emits an audit event, because each changes a customer's trust root. | Yes: once audit logging exists, each key management route emits its audit event. |
| A hosted Debian or RPM repository create names a key of its format or takes the namespace's default key, the one key of that format that a key management operation marks as default. It never generates a key. A create with no key to select fails. Any other repository create needs no key. | Yes: per format, a create takes the named key, else the default key, fails when neither exists, and generates none. |

Pros:

- Debian and RPM share one encryption path, one encryption-key rotation tool and one shred path. Only the key tables
  differ.
- A key of one format cannot be selected by a repository of the other, so a compromise stays inside one format.
- The key reuses the shipped column-level encryption, and needs no new storage dependency.
- A KMS can replace the stored key behind the signer later, with no schema change.
- RSA-3072 with SHA-256 passes apt, `dnf` and FIPS mode on every supported release.
- Packages keep their uploaded bytes and their content hash.

Cons:

- The private key is in registry memory during signing. Its wrapped copies stay in backups until they age out.
- `go-crypto` is the first cryptography library outside the standard library. It links `circl` code that RSA signing
  never calls.
- The SHA-1 key fingerprint panics under the FIPS gate, so the signing code needs a CI job of its own.
- A shared key shares a compromise within its format. A repository that needs isolation selects its own key.
- One key cannot serve both formats. A namespace that wants one trust root across Debian and RPM creates and rotates
  the key twice.
- A `dnf` host can come to trust the registry key for packages, so a leaked key could sign packages for that host. The
  RPM spec tells customers to import their publisher keys first, so that import never runs.
- A virtual repository with a remote member cannot be signed under this ADR, because it merges upstream indexes. Its
  spec decides how clients verify it.
- Monolith users must trust a new key. Each client adds it when it moves to the new repository URL.

## Design and implementation details

### The key is a namespace resource

A namespace can give all its signing repositories of a format one trust root, or give one repository its own key. The
key sits beside the other namespace-level resources ([ADR-009](009_api_design.md)). Creating, rotating and deleting a
key change a customer's trust root, so once audit logging exists, each emits an audit event, which
[ADR-010](010_data_retention.md#audit-log-retention) retains as an administrative operation.

Debian and RPM keys live in separate per-format tables, as [ADR-007](007_database_schema.md#data-organization) sets for
format data. A repository cannot select a key of the other format, so a compromise stays inside one format. The
encryption, encryption-key rotation and shred code is shared. A key that a repository selects cannot be deleted.

Selecting a key is authorized as key management on the namespace, though the selection is a field of the repository's
settings. A repository's Manager therefore cannot point it at a key that a production repository chose for isolation. A
create that names a key, or takes the default, selects under the same rule and needs `create_repository` on the
namespace.

### The key is a credential behind a signer

The private key is a credential in the key row, under the registry's column-level encryption: a namespace key wraps the
row's data key. Crypto-shredding a namespace destroys the key with the namespace key. A suspended namespace still serves
pulls ([ADR-022](022_namespace_decoupling.md)), so the registry keeps signing until the shred.

Code asks a signer for a signature, and the stored key is the first signer. A KMS or HSM signer can follow, so that the
private key never enters the registry. A KMS computes the signature inside its own validated boundary, which the
registry's Go module claim does not cover. A KMS signer therefore ships only when the chosen KMS holds a FIPS 140-3
certificate on the CMVP Active list.

### The clients choose the algorithm

RSA is the one key type that every supported client release accepts without a warning, in FIPS mode too. ECDSA P-256
draws a warning on Ubuntu 24.04 as released, and Ed25519 fails on RHEL 8 and on FIPS-mode RHEL 10. The apt 3 default
policy accepts RSA-2048 until 2030, so RSA-3072 stays acceptable beyond it, and it costs less than RSA-4096 to sign on a
KMS. RSA-4096 is a setting for customers who expect the
monolith's key size. An expired key stops apt and `dnf` from verifying, so the key has no expiry, and a rotation
replaces it instead.

### A library writes the OpenPGP framing

The clients fix the OpenPGP format, but not the cryptography. The Go standard library computes the RSA signature inside
the FIPS module. `go-crypto` writes the framing around it: packets, the key fingerprint, armor and clear-signing.
Debian and RPM both call the signing code, so it lives in shared code, not in a format package
([ADR-023](023_code_structure_and_enforcement.md)).

The v4 format fixes the fingerprint as SHA-1, which panics under the FIPS gate, so the signing code sits outside the
gated package and has its own FIPS-mode check. This is an exception to the FIPS posture rule that new
security-sensitive cryptography lives in the gated package. The registry computes the
fingerprint only over keys it generates, so no attacker-chosen key material reaches it, and the security of a signature
rests on the RSA signature, not on the fingerprint. Unused `circl` code sits outside the validated module boundary, so
it does not affect the validation.

Security accepts `go-crypto` for the framing on these conditions: the standard library computes both the digest and the
signature, the import check keeps the `circl` surface dead, vulnerability scanning covers the dependency, and each
client's own `gpg` verifies the output as an independent check of the encoding.

The registry only generates keys and signs. It never parses a key or a message that someone else supplied, which is the
riskiest part of OpenPGP. If key import ever ships, Security reviews `go-crypto` and the SHA-1 fingerprint again,
because an imported key is attacker-chosen.

### The registry signs only metadata built from hosted content

- A hosted repository signs its `Release` files and its `repomd.xml`.
- A virtual repository whose members are all hosted signs the merged metadata with the key it selects, because the
  registry builds that metadata. Adding a remote member to it is refused, so a signed repository never turns unsigned.
- A remote repository relays the upstream metadata and signature unchanged, so the client verifies against the
  upstream publisher's key.
- The registry never signs a package. A new signature would change the blob's hash
  ([ADR-008](008_content_addressable_storage.md)), and each signature carries its own creation time, so two signings of
  one upload would never deduplicate.

### A rotation gives clients both keys

A signing repository selects a second key for the rotation, and clients can get both public keys. How the registry signs
depends on the client:

- **Debian signs with both keys.** apt cannot fetch a key, so a client keeps its key until its user changes it. On every
  supported release, apt accepts two signatures when it trusts only one of the keys, as its own
  [integration test](https://github.com/Debian/apt/blob/3.0.3/test/integration/test-releasefile-verification#L163-L170)
  shows.
- **RPM signs with one key and publishes both.** `dnf5` rejects a double signature, so the registry switches the
  signature to the new key and publishes both public keys. A `dnf` client that fails to verify fetches the keys again
  and asks to import the new one. Each RPM host therefore confirms the new key once, whatever the overlap length.

## Alternative Solutions

### Do nothing

Each format spec designs its own key. Each format needs less agreement up front.

**Why rejected.** Two designs give two sets of encryption, encryption-key rotation and shred code. Each spec must also
repeat the client and FIPS research.

### Copy the monolith's design

The monolith's Debian registry generates an RSA-4096 key with no expiry for each distribution. It encrypts the key and a
random passphrase with one instance secret, and it signs through GnuPG. The design is proven.

**Why rejected.** The registry has no distribution object, and a key is a namespace resource. One instance secret gives
no per-namespace shredding, and the stored passphrase adds nothing, because the same secret opens it. GnuPG signs
outside the Go FIPS module. The monolith has no rotation, so a change of key breaks every client at once.

### One key per repository

The model is simple, and a leak touches one repository.

**Why rejected.** A customer with ten repositories distributes ten keys and rotates ten times. A repository can still
select its own key, so the namespace resource keeps this option without its cost.

### One key table for both formats

One table holds Debian and RPM keys. One key can sign a Debian `Release` file and an RPM `repomd.xml`, so a namespace
can give both formats one trust root, and the key is stored, encrypted and rotated once.

**Why rejected.** Product has not seen a customer ask for one key across both formats, and Product's must-have, one key
shared by the repositories of a format, holds with a table for each. A shared key also shares a compromise across
formats.

### Re-sign upstream metadata

A remote repository, or a virtual repository with a remote member, verifies the upstream signature, then signs with the
customer's key. Clients get one key to trust, and architecture filtering and merged indexes stay possible.

**Why not chosen.** For apt and `dnf`, the upstream signature is the client's only check against the publisher. Signing
without verifying lets a bad mirror come out signed with the customer's key. Verifying first needs a place to configure
upstream keys, which no spec has designed. A later ADR can amend the relay constraint to allow it.

### A KMS or HSM key from the start

The private key never enters the registry.

**Why rejected.** Each cloud needs its own provider, and each signature becomes a metered network call. A KMS signer
also needs a FIPS 140-3 certificate, as the signer section sets. The signer keeps this option open.

### A hand-written OpenPGP encoder

The registry takes no new dependency, and it already keeps a hand-written signer for Cloud CDN URLs.

**Why not chosen.** OpenPGP framing is much larger than a URL signature, and it needs its own security review. This is
the fallback if `go-crypto` fails review.

### ECDSA P-256 or Ed25519 keys

The signatures are smaller.

**Why rejected.** Ed25519 fails on a supported client release, and P-256 draws a warning on one. `go-crypto` also signs
Ed25519 with `circl`, outside the FIPS module.

### The registry signs RPM packages

Customers need no signing step.

**Why rejected.** The blob hash changes with each signing, each package costs two signer calls, and upload latency
grows. A later opt-in stays possible, with that cost written down.

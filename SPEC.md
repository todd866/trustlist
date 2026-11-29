# Trustlist protocol v0.1 (spec)

Status: draft proposal. This document is the implementable contract. The reasoning
behind it is in [WHITEPAPER.md](WHITEPAPER.md); a reference implementation is
[`bin/trustlist`](bin/trustlist).

## 1. Overview

A participant (a human, or an agent acting for one) publishes a signed **trustlist**:
a list of who and what they trust, each entry scoped, weighted, and ideally backed by
evidence. Anyone composes a trust graph by choosing whose lists to **root** on. Trust
computed this way is a **prior** that narrows what you look at. It is not a licence to
run anything: adoption is gated by a separate **verification** step the adopter runs
itself.

## 2. Identity

An identity is an Ed25519 SSH public key. There is no registry. A participant may
publish the key wherever they like; GitHub users already publish theirs at
`https://github.com/<user>.keys`, which makes a GitHub handle a convenient (but not
required) discovery anchor. Identity is portable: the key, not the host, is the anchor.

## 3. The trustlist document

A UTF-8 JSON object:

| Field | Required | Meaning |
|---|---|---|
| `trustlist_version` | yes | `"0.1"` |
| `issuer.id` | yes | the issuer's Ed25519 SSH public key (`ssh-ed25519 AAAA...`) |
| `issuer.handle` / `issuer.github` | no | human-readable label / where the key is published |
| `issued_at` / `expires_at` | recommended | ISO-8601 timestamps; consumers SHOULD ignore expired lists |
| `entries[]` | yes | the trust statements |

Each entry:

| Field | Required | Meaning |
|---|---|---|
| `subject` | yes | what is trusted: an identity (a key) or a capability (`git+URL@rev`, or a content hash) |
| `subject_type` | no | `"identity"` (default) or `"capability"` |
| `scope[]` | no | trust-for-what, e.g. `["code-review","security"]`. The reserved scope `"curation"` means "I trust this issuer's whole list" (used to traverse to them) |
| `weight` | no | number in `[0,1]`, default `1.0` |
| `kind` | no | `"trust"` (default) or `"distrust"` |
| `evidence` | recommended | what grounds the rating: a verification you ran, an attestation, a hash. Prefer evidence over bare opinion |
| `note` | no | free text |

## 4. Signing

Trustlists MUST be signed. Signatures use OpenSSH's signature mode, namespace
`trustlist`, producing a detached `<file>.sig`:

```
ssh-keygen -Y sign -f <private-key> -n trustlist <file>     # writes <file>.sig
ssh-keygen -Y verify -f <allowed_signers> -I <principal> -n trustlist -s <file>.sig < <file>
```

A consumer verifies the signature against `issuer.id`. No certificate authority is
involved. (`bin/trustlist sign` / `validate` wrap this.)

## 5. Publishing and discovery

Host the document and its `.sig` anywhere reachable (a GitHub repo or Pages site, a
plain URL, IPFS). Recommended conventions: publish your identity key at a stable URL
(GitHub users get `…/<user>.keys` for free), and name your list `TRUSTLIST.json`. None
of this is mandatory; the protocol is host-agnostic by construction.

## 6. Composition (the resolve algorithm)

A consumer holds a set of **roots** (`{issuer_id: weight}`) it chose, and a corpus of
trustlists. Effective trust in a `target` for an optional `scope` is computed by
**max-path-product** over the graph:

- An edge `I -> J` exists for each entry in `I`'s list with subject `J`.
- To traverse *through* an intermediary you need a trust edge to it whose scope
  includes the requested scope or `"curation"`.
- The **final** edge to the target must be a trust edge whose scope matches the request
  (or any scope, if none was requested).
- A path's value is `root_weight * product(edge weights) * damping^(hops-1)`
  (reference uses `damping = 0.5`, `max_hops = 4`). Effective trust is the **maximum**
  over all paths, capped at `1.0`.
- Using the maximum (not a sum) is deliberate: adding intermediaries can only lengthen
  paths and therefore *lower* trust, so Sybils cannot inflate a score by fanning out.
- Distrust is computed the same way. If the best distrust path is at least as strong as
  the best trust path, the target is reported `distrusted` and effective trust is `0`.

This is one valid metric, chosen for being deterministic and explainable. Flow-based
metrics (Advogato, EigenTrust) are compatible alternatives.

## 7. Trust is a prior; verification is the gate

Effective trust narrows *what you consider*. It does not authorise execution. Before
adopting a capability an implementation MUST run its own verification (a read-only
sandbox trial, an adversarial review, a tool's own `--doctor`/self-check) and decide on
that. Consequently the trust graph is allowed to be noisy and partly gamed: gaming it
buys an attacker *attention*, not *adoption*.

## 8. Expiry and revocation

Prefer short `expires_at` windows and re-publish. To revoke trust, publish an updated
list (optionally a `distrust` entry). Consumers SHOULD prefer the newest valid list from
an issuer and ignore expired ones.

## 9. Versioning

Breaking changes bump `trustlist_version`. Consumers MUST ignore lists whose version
they do not understand rather than guessing.

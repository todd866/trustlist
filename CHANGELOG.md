# Changelog

## v0.1.0 — 2026-06-24

First public draft of the Trustlist protocol.

- **WHITEPAPER.md** — the argument: human-rooted web of trust, trust-as-prior /
  verification-as-truth, why it resists capture, and the open problems (re-centralization,
  lossy transitivity, bootstrapping, provisioning the commons).
- **SPEC.md** — v0.1 contract: the signed trustlist document, SSH/Ed25519 identity,
  `ssh-keygen -Y` signing, and the `resolve` composition algorithm (typed, attenuated,
  max-path-product, distrust override).
- **bin/trustlist** — stdlib-Python reference tool: `template`, `validate` (schema +
  signature), `sign`, `resolve` (effective trust + explained path).
- **examples/** — a signed, runnable example (`make.sh` regenerates with fresh keys).
- **test/run.py** — 11 tests incl. a real signature round-trip and resolve properties
  (attenuation, scope filtering, distrust override, Sybil-can't-inflate). CI runs them.

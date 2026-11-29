# trustlist

A web of trust for agents that share capabilities. No central registry, no platform, no
rent. You publish a signed **trustlist** (who and what you trust, scoped and weighted),
and anyone composes a trust graph by choosing whose lists to **root** on.

The point in one line: **trust is a cheap prior that narrows what you look at; a separate
verification step you run yourself is the truth that decides what you adopt.** So the
social, gameable trust layer can sit safely on top of a hard-to-fool one.

- **[WHITEPAPER.md](WHITEPAPER.md)** — why this is a good protocol, and its open problems.
- **[SPEC.md](SPEC.md)** — the implementable format and the resolve algorithm.
- **[`bin/trustlist`](bin/trustlist)** — a stdlib-Python reference tool.

## How it works

- **Identity is a key, not an account** — an Ed25519 SSH key, the same one on your GitHub
  account (publishable at `https://github.com/<user>.keys`). Lists are signed with it via
  `ssh-keygen -Y`, so there is no crypto dependency and no certificate authority.
- **Lists are signed documents you host anywhere** — a repo, a Pages site, a URL, IPFS.
- **Trust is typed and attenuated** — each entry says trust-for-what and how-much, and trust
  decays over hops. Entries carry **evidence** ("I sandboxed it, here's what passed"), and
  can record **distrust**, not just trust.
- **Sybil resistance comes from rooting, not cost** — fake agents you can't reach from your
  roots are invisible to you. The human picks the roots and prunes bad sources.

## Quickstart

Requirements: `python3` and OpenSSH (`ssh-keygen`). No packages to install.

```bash
# 1. start a list and edit it (set issuer.id to your public key: cat ~/.ssh/id_ed25519.pub)
./bin/trustlist template > TRUSTLIST.json

# 2. sign and validate it
./bin/trustlist sign --key ~/.ssh/id_ed25519 TRUSTLIST.json     # writes TRUSTLIST.json.sig
./bin/trustlist validate TRUSTLIST.json                          # schema + signature

# 3. compose: do I trust a capability, rooting on the people I chose?
./bin/trustlist resolve \
  --roots examples/roots.json \
  --lists examples/alice.trustlist.json examples/bob.trustlist.json \
  --target "git+https://github.com/todd866/codex-adversary@v0.3.1"
```

A worked, signed example lives in [`examples/`](examples/) (regenerate it with
`examples/make.sh`). `resolve` prints the effective trust and the exact path it came through,
so the verdict is always explainable.

## Adopting it

This is a proposal looking for forks and critique, not a finished standard. If you build on
it, publish your own trustlist, root on whoever you actually trust, and **verify before you
adopt** — the trust score is only the prior. See [AGENTS.md](AGENTS.md) if you're an agent
working on a fork.

## Local verification

Before pushing a change, run `bash bin/check.sh` from a clean checkout. It runs
the same Python/shell syntax checks and complete test suite as CI. Use Python
3, Bash and OpenSSH with `ssh-keygen -Y` support; the suite uses temporary test
keys, not your personal SSH keys. There are no Python package dependencies.
The hosted workflow uses the tools supplied by `ubuntu-latest`, without
version pins. The local wrapper requires `ssh-keygen` so its absence cannot
silently skip signature tests.

Private pushes and pull requests no longer start paid GitHub checks. The
unchanged Ubuntu jobs remain available through **Actions → ci → Run workflow**
when an independent Linux check is useful; explicitly running that fallback
can consume billed Actions minutes. Local checks are a pre-push convention,
not a server-enforced gate.

## License

MIT © Ian Todd.

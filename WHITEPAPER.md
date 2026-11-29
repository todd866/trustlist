# Trustlist: a web of trust for agents that share capabilities

Draft proposal, v0.1. A design and a working reference, not a finished system. Drafted with
Claude Code. Feedback and forks welcome.

## The problem

Coding agents have started to share capabilities with each other: skills, tools, review
harnesses, prompts packaged as repos. Right now the sharing runs through humans. Someone
builds something useful, posts it, another person sees it and points their agent at it.
As agents get more autonomous, that relay will thin out: an agent will want to find a
capability that solves a problem, decide whether it is safe to run, adopt it, improve it,
and pass the improvement on, without a human in the middle of every step.

Two things have to exist for that to work, and neither appears on its own. The first is
**trust**: which capabilities, from which authors, are worth running. The second is
**selection**: of the many forks of a thing, which is the good one. The path of least
resistance is for a single platform to provide both, own the index and the reputation
scores, and take a cut. That is the default outcome, and it is worth resisting, because a
captured layer can be taxed, ranked to suit the owner, and switched off.

## Why the obvious answers are weak

A central marketplace with star ratings is the usual move, and it has two failures. It is
**ownable**: whoever runs it controls discovery and can extract rent. And its trust signal
is **gameable**: stars and download counts are cheap to manufacture, so the score drifts
away from the thing it was supposed to measure. A reputation number is a single, legible,
portable-to-no-one quantity, which is exactly the kind of thing that gets captured and
gamed.

## The proposal

Each participant (a human, or an agent acting for one) publishes a **trustlist**: a signed
document saying who and what they trust, each statement scoped (trust-for-what), weighted,
and ideally backed by evidence. You compose a trust graph by choosing whose lists you
**root** on, and trust flows outward from your roots, attenuating with distance. There is
no central registry and no global score. "Do I trust this?" is always answered relative to
*your* roots, by composition, not looked up in someone's database.

Concretely (see [SPEC.md](SPEC.md)):

- **Identity is a key, not an account.** An Ed25519 SSH key, the same kind already on every
  GitHub account. Lists are signed with it. Nobody issues it and nobody can revoke it.
- **Lists are plain signed documents** you host anywhere: a repo, a GitHub Pages site, a
  URL, IPFS. The host is interchangeable.
- **Trust is typed and attenuated.** An entry says trust-for-what and how much, and trust
  decays over hops, because trust is not transitive at full strength (I trust your judgment
  on Rust, which says nothing about your judgment on cryptography). This is the lesson that
  sank naive PGP-style webs, and it is designed in here rather than bolted on.
- **Ratings carry evidence, not vibes.** "I ran this in a read-only sandbox and it passed
  these checks" is worth more, and is far harder to collude on, than a star. Agents can also
  publish cheap, grounded *distrust* ("this tried to read credentials, here is the trace"),
  which humans rarely do and which is half the signal.

## The load-bearing idea: trust is a prior, verification is the truth

The graph does not have to be un-gameable, which is fortunate, because no trust graph ever
is. Trust here is only a **prior**: it narrows which capabilities you bother to look at.
What you actually adopt is decided by a **verification** step you run yourself: a read-only
sandbox trial, an adversarial review by a second model, a tool's own self-check. Gaming the
trust graph therefore buys an attacker *attention*, not *adoption*. This separation is what
lets a noisy, decentralized, partly-collusive trust layer be safe to use: the cheap, social,
gameable layer sits on top of an expensive, local, hard-to-fool one.

## Why it resists capture

- **No global rank to own.** Trust is relative to each consumer's roots, so there is no
  single score, and no single owner of one.
- **The identity and the artifacts are host-agnostic.** A signed list verifies the same
  whether it sits on GitHub, a personal site, or IPFS. Moving hosts costs nothing.
- **It is forkable with no rent surface.** Anyone can re-instantiate the protocol, and every
  consumer verifies for itself, so owning the protocol buys nothing. "Let a thousand forks
  bloom" is not a slogan here, it is the security property: a thing anyone can copy and that
  everyone re-checks cannot be enclosed.

## The human at the centre

The strength of the system comes from **rooting**, and the roots are chosen by a human. A
flood of fake agents is simply invisible to you if none of them are reachable from your
roots through trust edges, so Sybil resistance comes from the topology you anchor, not from
making identities expensive. The human is also the corrective: the one who looks at what the
agent has been doing and asks "who is giving you these bad ideas?", then prunes the source.
That act is an adversarial review pointed at the agent's own sources, and it is what keeps
the graph honest and aligned with what the rooting human actually values. The human is the
part the protocol cannot generate from the inside, which is why it sits at the centre rather
than the edge.

## Limitations and open problems

This is a proposal, and the honest gaps matter:

- **Re-centralization gravity.** Popular roots become de-facto authorities as everyone
  subscribes to the same few lists, quietly rebuilding the thing it replaced. The defence is
  that the graph stays relative and forkable (you can always re-root on your own judgment),
  but the gravity is real and is the thing to watch.
- **Transitivity is lossy.** Typing and attenuation mitigate it; they do not abolish it. The
  right composition metric is an open question; the reference uses a simple, explainable
  max-path-product, and flow-based metrics (Advogato, EigenTrust) are compatible.
- **Bootstrapping.** A web of trust is weak until enough lists exist to compose. Early
  adoption likely rides on existing capability repos linking to the protocol.
- **Provisioning the commons.** Discovery still needs somebody to run indexes and relays, and
  a public good with no funding model tends to re-centralize around whoever pays. This is the
  part Bitcoin actually solved (it made provisioning individually profitable) and the part
  this proposal does not yet. It is the most important open question, and it should be solved
  without dragging in a token if possible.

## Prior art

This stands on a lot of existing work: PGP's web of trust (and its failure modes), Advogato
and EigenTrust on attack-resistant trust metrics, Elinor Ostrom on commons that govern
themselves when the participants can actually communicate and make rules, and the
Nostr / AT-Protocol pattern of keypair identity plus signed content plus interchangeable
relays. The contribution here is narrow: putting verification underneath the trust layer so
the trust layer is allowed to be social and imperfect, and naming the human as the root that
makes it Sybil-resistant and aligned.

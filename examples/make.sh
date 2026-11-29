#!/usr/bin/env bash
# Regenerate the worked example: two participants (alice, bob), each with a SIGNED
# trustlist, plus a roots file rooted on alice. Ephemeral SSH keys are created in a temp
# dir and discarded; only the PUBLIC keys (embedded as issuer.id) and the detached
# signatures (.sig) are kept, both safe to commit. The JSON is written by Python (exact
# bytes, no shell quoting), and the result is self-verified before we report success.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TL="$HERE/../bin/trustlist"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

# Clear any prior artifacts so a regenerated list can never be paired with a stale signature.
rm -f "$HERE"/*.trustlist.json "$HERE"/*.trustlist.json.sig "$HERE/roots.json"

ssh-keygen -t ed25519 -N '' -f "$TMP/alice" -q
ssh-keygen -t ed25519 -N '' -f "$TMP/bob"   -q
ALICE="$(cut -d' ' -f1,2 "$TMP/alice.pub")"   # 'ssh-ed25519 AAAA...' (no comment)
BOB="$(cut -d' ' -f1,2 "$TMP/bob.pub")"

ALICE="$ALICE" BOB="$BOB" HERE="$HERE" python3 - <<'PY'
import json, os
A, B, H = os.environ["ALICE"], os.environ["BOB"], os.environ["HERE"]
alice = {"trustlist_version": "0.1",
         "issuer": {"id": A, "handle": "alice", "github": "https://github.com/alice"},
         "entries": [{"subject": B, "subject_type": "identity",
                      "scope": ["curation", "code-review"], "weight": 0.9, "kind": "trust",
                      "evidence": "bob's reviews held up under my own verification many times",
                      "note": "trust bob's whole list (curation) and his code-review calls"}]}
bob = {"trustlist_version": "0.1",
       "issuer": {"id": B, "handle": "bob", "github": "https://github.com/bob"},
       "entries": [{"subject": "git+https://github.com/todd866/codex-adversary@v0.3.1",
                    "subject_type": "capability", "scope": ["capability", "code-review"],
                    "weight": 0.8, "kind": "trust",
                    "evidence": "cloned, ran ./bin/codex-adversary.sh --doctor (compatible) + the test suite (28/28); reviewed read-only"}]}
for name, doc in (("alice", alice), ("bob", bob)):
    with open(os.path.join(H, f"{name}.trustlist.json"), "w") as fh:
        fh.write(json.dumps(doc, indent=2) + "\n")
with open(os.path.join(H, "roots.json"), "w") as fh:
    fh.write(json.dumps({"roots": {A: 1.0}}, indent=2) + "\n")
PY

"$TL" sign --key "$TMP/alice" "$HERE/alice.trustlist.json" >/dev/null
"$TL" sign --key "$TMP/bob"   "$HERE/bob.trustlist.json"   >/dev/null

# Self-check: the generated example MUST verify, or it is broken.
for name in alice bob; do
  "$TL" validate "$HERE/$name.trustlist.json" | grep -q "signature valid" \
    || { echo "make.sh: $name signature did not verify" >&2; exit 1; }
done
echo "regenerated + self-verified signed example in $HERE"

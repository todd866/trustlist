#!/usr/bin/env python3
"""Tests for the trustlist reference tool. Stdlib only. Run: python3 test/run.py
Signature tests use a real ephemeral SSH key via ssh-keygen (skipped if absent)."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from shutil import which

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "trustlist")
_loader = SourceFileLoader("trustlist", BIN)          # bin/trustlist has no .py extension
_spec = importlib.util.spec_from_loader("trustlist", _loader)
tl = importlib.util.module_from_spec(_spec)
_loader.exec_module(tl)


class Schema(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(tl.validate_schema(
            {"trustlist_version": "0.1", "issuer": {"id": "ssh-ed25519 X"}, "entries": []}), [])

    def test_bad_version(self):
        self.assertTrue(tl.validate_schema(
            {"trustlist_version": "9", "issuer": {"id": "x"}, "entries": []}))

    def test_missing_issuer(self):
        self.assertTrue(tl.validate_schema({"trustlist_version": "0.1", "entries": []}))

    def test_bad_weight(self):
        self.assertTrue(tl.validate_schema(
            {"trustlist_version": "0.1", "issuer": {"id": "x"},
             "entries": [{"subject": "y", "weight": 2}]}))


class Resolve(unittest.TestCase):
    def graph(self):
        alice = {"issuer": {"id": "ALICE"}, "entries": [
            {"subject": "BOB", "subject_type": "identity",
             "scope": ["curation", "code-review"], "weight": 0.9, "kind": "trust"}]}
        bob = {"issuer": {"id": "BOB"}, "entries": [
            {"subject": "CAP", "subject_type": "capability",
             "scope": ["capability"], "weight": 0.8, "kind": "trust"}]}
        return tl.build_graph([alice, bob])

    def test_attenuated_path(self):
        r = tl.resolve(self.graph(), {"ALICE": 1.0}, "CAP")
        self.assertGreater(r["trust"], 0.0)
        self.assertLess(r["trust"], 0.9)          # attenuated over the hop
        self.assertFalse(r["distrusted"])

    def test_unknown_target(self):
        self.assertEqual(tl.resolve(self.graph(), {"ALICE": 1.0}, "NOBODY")["trust"], 0.0)

    def test_scope_filter(self):
        # CAP is vouched only for scope 'capability'; asking 'security' must yield 0
        self.assertEqual(tl.resolve(self.graph(), {"ALICE": 1.0}, "CAP", scope="security")["trust"], 0.0)

    def test_distrust_override(self):
        g = self.graph()
        g["BOB"].append({"subject": "CAP", "subject_type": "capability",
                         "scope": ["capability"], "weight": 1.0, "kind": "distrust"})
        r = tl.resolve(g, {"ALICE": 1.0}, "CAP")
        self.assertTrue(r["distrusted"])
        self.assertEqual(r["effective"], 0.0)

    def test_sybil_cannot_inflate(self):
        direct = tl.resolve(tl.build_graph([{"issuer": {"id": "ALICE"}, "entries": [
            {"subject": "CAP", "subject_type": "capability",
             "scope": ["capability"], "weight": 0.8, "kind": "trust"}]}]),
            {"ALICE": 1.0}, "CAP")["trust"]
        via_hop = tl.resolve(self.graph(), {"ALICE": 1.0}, "CAP")["trust"]
        self.assertGreaterEqual(direct, via_hop)   # extra intermediaries only attenuate

    def test_damping_applied_once(self):
        # ROOT -> A -> B -> CAP, all weights 1.0: trust must be damping^2 (=0.25), not ^3
        g = tl.build_graph([
            {"issuer": {"id": "ROOT"}, "entries": [{"subject": "A", "subject_type": "identity", "scope": ["curation"], "weight": 1.0, "kind": "trust"}]},
            {"issuer": {"id": "A"}, "entries": [{"subject": "B", "subject_type": "identity", "scope": ["curation"], "weight": 1.0, "kind": "trust"}]},
            {"issuer": {"id": "B"}, "entries": [{"subject": "CAP", "subject_type": "capability", "scope": ["capability"], "weight": 1.0, "kind": "trust"}]},
        ])
        self.assertAlmostEqual(tl.resolve(g, {"ROOT": 1.0}, "CAP")["trust"], 0.25, places=4)

    def test_distrust_blocks_traversal(self):
        # ROOT distrusts A but trusts B for curation; B trusts A; A trusts CAP.
        # A is net-distrusted, so traversal through A is blocked and CAP is unreachable.
        g = tl.build_graph([
            {"issuer": {"id": "ROOT"}, "entries": [
                {"subject": "A", "subject_type": "identity", "scope": ["curation"], "weight": 1.0, "kind": "distrust"},
                {"subject": "B", "subject_type": "identity", "scope": ["curation"], "weight": 0.9, "kind": "trust"}]},
            {"issuer": {"id": "B"}, "entries": [{"subject": "A", "subject_type": "identity", "scope": ["curation"], "weight": 0.9, "kind": "trust"}]},
            {"issuer": {"id": "A"}, "entries": [{"subject": "CAP", "subject_type": "capability", "scope": ["capability"], "weight": 1.0, "kind": "trust"}]},
        ])
        r = tl.resolve(g, {"ROOT": 1.0}, "CAP")
        self.assertEqual(r["trust"], 0.0)
        self.assertIn("A", r["blocked_curators"])


class CLI(unittest.TestCase):
    def test_template_is_versioned(self):
        out = subprocess.check_output([sys.executable, BIN, "template"], text=True)
        self.assertEqual(json.loads(out)["trustlist_version"], "0.1")

    def test_sign_validate_roundtrip(self):
        if not which("ssh-keygen"):
            self.skipTest("ssh-keygen absent")
        with tempfile.TemporaryDirectory() as w:
            subprocess.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-f", os.path.join(w, "k"), "-q"], check=True)
            pub = Path(w, "k.pub").read_text().strip()
            doc = {"trustlist_version": "0.1", "issuer": {"id": pub, "handle": "a"},
                   "entries": [{"subject": "X", "subject_type": "identity",
                                "scope": ["curation"], "weight": 0.5, "kind": "trust"}]}
            f = os.path.join(w, "l.json")
            Path(f).write_text(json.dumps(doc))
            subprocess.run([sys.executable, BIN, "sign", "--key", os.path.join(w, "k"), f],
                           check=True, capture_output=True)
            r = subprocess.run([sys.executable, BIN, "validate", f], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("signature valid", r.stdout)
            Path(f).write_text(json.dumps({**doc, "entries": []}))   # tamper
            r = subprocess.run([sys.executable, BIN, "validate", f], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)        # signature must now fail

    def test_resolve_requires_signature(self):
        if not which("ssh-keygen"):
            self.skipTest("ssh-keygen absent")
        with tempfile.TemporaryDirectory() as w:
            subprocess.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-f", os.path.join(w, "k"), "-q"], check=True)
            pub = " ".join(Path(w, "k.pub").read_text().split()[0:2])   # keytype + blob, no comment
            target = "git+https://example.com/x@1"
            listf, roots = os.path.join(w, "l.json"), os.path.join(w, "roots.json")
            Path(listf).write_text(json.dumps({"trustlist_version": "0.1", "issuer": {"id": pub},
                "entries": [{"subject": target, "subject_type": "capability", "scope": ["capability"], "weight": 0.9, "kind": "trust"}]}))
            Path(roots).write_text(json.dumps({"roots": {pub: 1.0}}))
            # unsigned -> resolve must refuse to use the list
            r = subprocess.run([sys.executable, BIN, "resolve", "--roots", roots, "--lists", listf, "--target", target], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("unverified", (r.stdout + r.stderr).lower())
            # signed -> resolve works
            subprocess.run([sys.executable, BIN, "sign", "--key", os.path.join(w, "k"), listf], check=True, capture_output=True)
            r = subprocess.run([sys.executable, BIN, "resolve", "--roots", roots, "--lists", listf, "--target", target], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('"trust"', r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

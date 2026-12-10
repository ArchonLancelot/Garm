"""v0.2.14: recall surfaces the machine-checkable layer (2026-12-10).

Covers: `machine_layer` parsing (claims + trigger, guidance skipped,
absent sections empty), `build_index_entry` carrying claims/trigger for
MCP recall, and CLI `garm recall` printing the top hit's claims and
trigger — and printing nothing extra when the top hit has none.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from garm import dossier as D  # noqa: E402


def garm(*args, cwd):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", "garm", *args],
        cwd=cwd, capture_output=True, text=True, env=env,
    )


SECTIONS = {
    "what was tried": "Did A, then B.",
    "root cause": "C.",
    "failure signature": "sig-key: split prime gcd filter.",
    "blocking constraint": "D.",
    "what retrieval would have changed": "Check gcd first; skip the search.",
    "confidence": "High.",
}

GOOD_CLAIMS = """- [C1] (constraint) A split prime needs gcd in {1, 2}. — status: verified — evidence: Pass 28 lemma
- [C2] (fact) Below 10^7, 0 of 332,136 split primes have gcd = 1. — status: verified — evidence: Pass 28 census"""

GOOD_TRIGGER = """when: your construction needs a split prime
then: check gcd first; do not start the search"""


def write_dossier(tmpdir, filename, task, extra_sections=None):
    sections = dict(SECTIONS)
    if extra_sections:
        sections.update(extra_sections)
    d = Path(tmpdir) / "dossiers"
    d.mkdir(exist_ok=True)
    text = D.render_template(task=task, agent="hsin",
                             failure_class="reasoning-error",
                             sections=sections)
    p = d / filename
    p.write_text(text, encoding="utf-8")
    return p


class MachineLayerTest(unittest.TestCase):
    def test_parses_claims_and_trigger(self):
        layer = D.machine_layer({
            "machine-checkable claims": GOOD_CLAIMS,
            "trigger": GOOD_TRIGGER,
        })
        self.assertEqual(len(layer["claims"]), 2)
        self.assertEqual(layer["claims"][0]["id"], "C1")
        self.assertEqual(layer["claims"][0]["kind"], "constraint")
        self.assertEqual(layer["claims"][0]["status"], "verified")
        self.assertEqual(layer["claims"][1]["kind"], "fact")
        self.assertEqual(layer["trigger"]["when"],
                         ["your construction needs a split prime"])
        self.assertEqual(layer["trigger"]["then"],
                         ["check gcd first; do not start the search"])

    def test_absent_sections_empty(self):
        layer = D.machine_layer({})
        self.assertEqual(layer["claims"], [])
        self.assertEqual(layer["trigger"], {"when": [], "then": []})

    def test_guidance_text_skipped(self):
        # A fresh scaffold carries guidance text, not real claims.
        text = D.render_template(task="T", agent="hsin",
                                 failure_class="reasoning-error")
        sections = D.get_sections(text.split("---", 2)[2])
        layer = D.machine_layer(sections)
        self.assertEqual(layer["claims"], [])
        self.assertEqual(layer["trigger"], {"when": [], "then": []})


class IndexLayerTest(unittest.TestCase):
    def test_index_entry_carries_claims_and_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, "a.md", "Split prime search", {
                "machine-checkable claims": GOOD_CLAIMS,
                "trigger": GOOD_TRIGGER,
            })
            entry = D.build_index_entry(p, Path(tmp) / "dossiers")
            self.assertEqual(len(entry["claims"]), 2)
            self.assertEqual(entry["claims"][0]["id"], "C1")
            self.assertEqual(entry["trigger"]["when"],
                             ["your construction needs a split prime"])

    def test_index_entry_empty_layer_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, "a.md", "Split prime search")
            entry = D.build_index_entry(p, Path(tmp) / "dossiers")
            self.assertEqual(entry["claims"], [])
            self.assertEqual(entry["trigger"], {"when": [], "then": []})


class RecallSurfacesLayerTest(unittest.TestCase):
    def _recall(self, tmp, task):
        r = garm("index", "--dir", "dossiers", cwd=tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = garm("recall", "--task", task, "--dir", "dossiers", cwd=tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_recall_prints_claims_and_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_dossier(tmp, "a.md", "Split prime search", {
                "machine-checkable claims": GOOD_CLAIMS,
                "trigger": GOOD_TRIGGER,
            })
            out = self._recall(tmp, "split prime search gcd")
            self.assertIn("--- Machine-checkable claims", out)
            self.assertIn("[C1] (constraint)", out)
            self.assertIn("status: verified", out)
            self.assertIn("--- Trigger", out)
            self.assertIn("when: your construction needs a split prime",
                          out)
            self.assertIn("then: check gcd first", out)

    def test_recall_prints_nothing_extra_without_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_dossier(tmp, "a.md", "Split prime search")
            out = self._recall(tmp, "split prime search gcd")
            self.assertNotIn("Machine-checkable claims", out)
            self.assertNotIn("--- Trigger", out)
            # The actionable section still appears (v0.2.11 behavior).
            self.assertIn("What retrieval would have changed", out)


if __name__ == "__main__":
    unittest.main()

"""The HDD baseline comparison (benchmarks/hdd_baseline.py) pinned as a
regression test. picireny and the YAML HDD are both deterministic, so the
sizes, call counts, and fidelity outcomes reported in conjdd-paper's
manuscript.tex (RQ5, HDD comparison) are pinned exactly.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "benchmarks"))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tests"))

from test_representational_ablation import _okf_missing, _toml_missing  # noqa: E402

PICIRENY = REPO / ".tools" / "reducers-venv" / "bin" / "picireny"
GRAMMARS = REPO / ".tools" / "grammars" / "toml"
_picireny_missing = [
    name
    for name, present in [
        ("picireny (.tools/reducers-venv)", PICIRENY.exists()),
        ("TOML grammar (.tools/grammars/toml)", (GRAMMARS / "TomlParser.g4").exists()),
    ]
    if not present
]


@unittest.skipIf(_toml_missing + _picireny_missing, f"requires: {', '.join(_toml_missing + _picireny_missing)}")
class TomlPicirenyTests(unittest.TestCase):
    def test_picireny_variants(self):
        """Plain HDD beats the tree-based 37 characters only by replacing
        the real key with the grammar's minimal replacement '-'; coarse
        HDD stays faithful but ends at 38 characters (a leading newline)
        with more calls than the tree-based 16."""
        from hdd_baseline import toml_case

        rows = toml_case()["rows"]
        for phase in ("prune", "prune+hoist"):
            r = rows[f"picireny {phase}"]
            self.assertEqual((r["chars"], r["calls"]), (24, 33))
            self.assertEqual(r["fidelity"]["invented_keys"], ["-"])
        for phase in ("coarse-prune", "coarse-prune+hoist"):
            r = rows[f"picireny {phase}"]
            self.assertEqual((r["chars"], r["calls"]), (38, 22))
            self.assertTrue(r["fidelity"]["faithful"])


@unittest.skipIf(_okf_missing, f"requires: {', '.join(_okf_missing)}")
class OkfYamlHddTests(unittest.TestCase):
    def test_hdd_alone_and_with_flat_post_pass(self):
        """HDD alone stays faithful but cannot shrink inside the scalar
        that carries the defect (472 chars); adding a flat ddmin pass
        reaches 19 chars only by splicing a fabricated key 's'."""
        from hdd_baseline import okf_case

        rows = okf_case()["rows"]
        hdd = rows["HDD* (YAML node tree)"]
        self.assertEqual((hdd["chars"], hdd["calls"]), (472, 25))
        self.assertTrue(hdd["fidelity"]["faithful"])
        flat = rows["HDD* + flat ddmin"]
        self.assertEqual((flat["chars"], flat["calls"]), (19, 342))
        self.assertEqual(flat["fidelity"]["invented_keys"], ["s"])


if __name__ == "__main__":
    unittest.main()

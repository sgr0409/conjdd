"""Closes this project's one standing verification gap, tracked and
flagged repeatedly throughout docs/research-plan.md: every real-corpus
result before this test used a verified source port
(PortedNodeConformanceOracle) of the Node.js okf-conformance validator,
never the real binary, since no Node runtime was available in any
environment this project was developed in. A Node runtime is now
vendored locally (see docs/upstream.md) and this test runs the real
CLI directly, both on the project's own headline hand-picked examples
and across the entire live KEV corpus, not a sample.
"""

from __future__ import annotations

import datetime
import json
import shutil
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"
CONFORMANCE_REPO = UP / "okf-conformance"
NODE_BIN = Path(__file__).resolve().parents[1] / ".tools" / "node" / "bin" / "node"

_missing = [
    name
    for name, present in [
        ("okf-bench KEV data checkout", KEV_CATALOG.exists()),
        ("okf-conformance checkout", (CONFORMANCE_REPO / "validator" / "okf-validate.mjs").exists()),
        ("vendored Node runtime (.tools/node)", NODE_BIN.exists() or shutil.which("node") is not None),
    ]
    if not present
]

_NODE_BIN = str(NODE_BIN) if NODE_BIN.exists() else "node"


def _load_snapshot():
    from okf_bench.kev_portability import Snapshot

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    return records, Snapshot(
        commit="local",
        blob="local",
        source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(),
        records=tuple(records),
    )


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class RealNodeValidatorTests(unittest.TestCase):
    def test_headline_examples_confirmed_against_real_binary(self):
        """The paper's own two headline results, checked against the
        actual Node.js CLI, not just the port: the 19-character
        single-oracle-minimal result (invalid against the true
        conjunction, per test_conjunctive_oracle.py) and the 29-character
        true conjunctive minimum both genuinely trigger the real
        validator's M2 rule, exactly as the port always claimed."""
        from conjdd.oracles import RealNodeConformanceOracle

        real = RealNodeConformanceOracle(CONFORMANCE_REPO, node_bin=_NODE_BIN)

        single_oracle_minimal = "notes: '\n\n  F:\n\n  '"
        true_conjunctive_minimum = "type: 'd'\nnotes: '\n\n  F:\n\n  '"
        not_a_trigger = "type: d\nnotes: 2,"

        self.assertTrue(real.triggers(single_oracle_minimal))
        self.assertTrue(real.triggers(true_conjunctive_minimum))
        self.assertFalse(real.triggers(not_a_trigger))

    def test_port_matches_real_binary_across_full_live_corpus(self):
        """Not a sample: every one of the 1,713 real documents, under
        every one of the 5 real styles Question 2 (Table 1) reports on,
        checked against the real binary in one batched pass per style.
        Zero mismatches confirms the port's fidelity is not an assumption
        anywhere a number in this project is reported."""
        from conjdd.oracles import PortedNodeConformanceOracle
        from conjdd.node_verification import verify_port_against_real_binary
        from okf_bench.kev_portability import frontmatter

        records, snap = _load_snapshot()
        ported = PortedNodeConformanceOracle()

        mismatches = verify_port_against_real_binary(
            records,
            lambda r: frontmatter(r, snap),
            ported,
            styles=["plain", "single_quoted", "double_quoted", "literal", "folded"],
            conformance_repo=CONFORMANCE_REPO,
            node_bin=_NODE_BIN,
        )

        for style, style_mismatches in mismatches.items():
            with self.subTest(style=style):
                self.assertEqual(
                    style_mismatches, [],
                    f"{len(style_mismatches)} mismatch(es) for {style}: {style_mismatches[:5]}"
                )


if __name__ == "__main__":
    unittest.main()

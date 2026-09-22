"""Question 2: cross-profile characterization (docs/research-plan.md
Section 3b/9), run for real against the live KEV corpus -- the true
global per-style floor for the M2 bug, not one hand-picked document's
floor, plus a full-corpus spot check of Trace D's literal/folded
immunity proof against every genuinely-rendered real document, not just
adversarial synthetic content.

Uses PortedNodeConformanceOracle (no subprocess overhead -- this sweep
touches every record in the live KEV catalog, once per style), same
caveat as elsewhere in this project: not a substitute for the real Node
binary in a final evaluation, but faithful enough for this characterization.
"""

from __future__ import annotations

import datetime
import json
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"

_missing = [] if KEV_CATALOG.exists() else ["okf-bench KEV data checkout"]


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class CrossProfileCharacterizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from okf_bench.kev_portability import Snapshot, frontmatter
        from conjdd.oracles import PortedNodeConformanceOracle
        from conjdd.cross_profile import characterize

        data = json.loads(KEV_CATALOG.read_text())
        records = data["vulnerabilities"]
        snap = Snapshot(
            commit="local",
            blob="local",
            source_sha256="local",
            catalog_version=data.get("catalogVersion", "1.0"),
            released=datetime.date.today().isoformat(),
            records=tuple(records),
        )
        cls.results = characterize(records, lambda r: frontmatter(r, snap), PortedNodeConformanceOracle())

    def test_plain_and_single_quoted_coincide(self):
        """render_frontmatter's "plain" style doesn't force a PyYAML
        representer style at all -- and PyYAML's own automatic style
        selection can't represent a scalar needing an embedded newline as
        genuine unquoted plain, so it silently emits single-quoted
        instead, at every width (confirmed directly, same methodology as
        Trace D). Since this bug fundamentally requires multi-line
        folding, "plain" and "single_quoted" render identically for any
        document that reaches it at all -- their true global floors must
        coincide, and do: byte-for-byte identical rendered output."""
        plain, single = self.results["plain"], self.results["single_quoted"]
        self.assertFalse(plain.immune)
        self.assertFalse(single.immune)
        self.assertEqual(plain.floor_chars, single.floor_chars)
        self.assertEqual(plain.rendered, single.rendered)

    def test_single_quoted_true_global_floor(self):
        """The true corpus-wide minimum, not Question 1's own
        CVE-2008-4128 result (19 chars) -- as of this KEV catalog
        snapshot, a different, smaller real document (CVE-2026-18577)
        reaches 18 chars via the checker's false-LIST-ITEM path (a bare
        '-' line raises last_struct_indent the same way a false key does,
        per _ITEM_RE in the ported checker) rather than Trace A's
        false-KEY path. Both are real, both are genuine 1-minimal
        counterexamples; Question 2's job is specifically to find the
        smaller one across the whole corpus.

        Bounded rather than pinned exactly: unlike Question 1's own
        tests, which fix one named CVE, this sweeps the LIVE KEV catalog
        (already observed to grow within this project's own development,
        398 -> 1713 records) -- a future run finding an even smaller
        floor from a newly-added record would be a genuine, welcome
        refinement of the characterization, not a regression to guard
        against with an exact pin."""
        single = self.results["single_quoted"]
        self.assertLessEqual(single.floor_chars, 18, f"got {single.floor_chars} chars: {single.rendered!r}")
        self.assertGreaterEqual(single.floor_chars, 10, "suspiciously small -- check for a search regression")

    def test_double_quoted_floor_much_larger_confirmed_at_corpus_scale(self):
        """Trace B/D's finding (double-quoted never folds an embedded '\\n'
        for free, at any width -- its only route to a physical break is
        expensive width-driven auto-wrap) as a corpus-wide search, not
        just one document: still roughly an order of magnitude above
        single-quoted's true floor."""
        double = self.results["double_quoted"]
        single = self.results["single_quoted"]
        self.assertFalse(double.immune)
        self.assertGreater(double.floor_chars, 8 * single.floor_chars)

    def test_literal_and_folded_proven_immune_at_full_corpus_scale(self):
        """Trace D's proof (blockScalarIndent unconditionally skips every
        line more-indented than the declaring line while inside a real
        |/> block, and YAML's own syntax guarantees block-scalar body
        lines are always more indented than their declaring line -- so no
        content shape can reach this bug under genuine literal/folded
        rendering) checked directly against every genuinely-rendered
        document in the live KEV corpus (well over a thousand), not just
        adversarial synthetic content: zero triggers among the genuine
        renders. All 4 real "literal"-requested documents that do trigger
        are confirmed to be double-quoted in disguise (Trace B's
        downgrade), not counterexamples to the proof."""
        for style in ("literal", "folded"):
            with self.subTest(style=style):
                sf = self.results[style]
                self.assertTrue(sf.immune)
                self.assertGreater(sf.genuine_renders, 0)
                self.assertGreater(sf.downgraded_renders, 0)
                self.assertEqual(sf.downgraded_triggers, sf.trigger_documents)


if __name__ == "__main__":
    unittest.main()

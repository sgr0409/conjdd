"""Per-document distributional statistics as a pinned regression test
(docs/research-plan.md; benchmarks/efficiency_distribution.py has the
full methodology docstring), answering the EMSE review point asking for
mean/median/stdev/min/max of oracle calls and runtime across the 198
real, live-corpus documents that trigger under single-quoted -- not just
the aggregate 11.6%/94.5% cost-concentration figure already reported.

Same determinism guarantee as the rest of this project: oracle_calls per
document is an exact, deterministic count (PortedNodeConformanceOracle is
pure Python, no subprocess, no timing dependence), so those numbers are
pinned tightly. Wall-clock elapsed_s is inherently machine- and
session-specific, so only sanity-bounded (positive, small), never pinned
to an exact value.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"

_missing = [] if KEV_CATALOG.exists() else ["okf-bench KEV data checkout"]


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class EfficiencyDistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
        from efficiency_distribution import sweep

        cls.stats = sweep()

    def test_reproduces_the_published_cost_concentration_figure_exactly(self):
        """This is the built-in correctness check for the new
        instrumentation: summing this script's own per-document
        oracle_calls (plus each triggering document's own pre-check
        call) must reproduce the already-published 94.5%/11.6% figures
        (benchmarks/efficiency.py, build_efficiency_figures.py) exactly,
        not approximately -- confirming the new per-document breakdown
        is counting the same things the aggregate figure already
        counts, not a subtly different quantity."""
        s = self.stats
        self.assertEqual(s["n_documents"], 1713)
        self.assertEqual(s["n_triggering"], 198)
        self.assertEqual(s["total_calls_all_documents"], 27409)
        self.assertEqual(s["trigger_calls"], 25894)
        self.assertAlmostEqual(s["calls_share"], 0.9451, places=3)
        self.assertAlmostEqual(s["doc_share"], 0.1156, places=3)

    def test_oracle_call_distribution(self):
        """Exact, deterministic -- pinned tightly, not bounded loosely."""
        oc = self.stats["oracle_calls"]
        self.assertAlmostEqual(oc["mean"], 129.78, places=1)
        self.assertAlmostEqual(oc["median"], 124.0, places=1)
        self.assertAlmostEqual(oc["stdev"], 126.95, places=1)
        self.assertEqual(oc["min"], 87)
        self.assertEqual(oc["max"], 1896)

    def test_elapsed_time_is_positive_and_small(self):
        """Wall-clock timing is inherently machine-specific -- sanity
        bounded, not pinned to an exact value the way oracle_calls is."""
        et = self.stats["elapsed_s"]
        self.assertGreater(et["mean"], 0)
        self.assertLess(et["max"], 5.0, "a single-document minimize() call taking "
                         "multiple seconds would itself be worth investigating")

    def test_the_one_real_outlier_is_explained_not_just_flagged(self):
        """CVE-2026-28318's 1896-call, 168-character floor is ~15x the
        median. Traced to source, not asserted: this document's greedy
        field-drop order retains a different real-prose field
        (x_cisa_kev.shortDescription) than the notes field most other
        documents converge through, consistent with this paper's own
        "1-minimality is a local, not global, property" observation
        (\\S7.3) -- not a new failure mode, the same known one, on a
        document where it happens to bite harder than usual."""
        outlier = next(d for d in self.stats["per_document"] if d["cve_id"] == "CVE-2026-28318")
        self.assertEqual(outlier["oracle_calls"], 1896)
        self.assertEqual(outlier["floor_chars"], 168)

        from okf_bench.kev_portability import Snapshot, frontmatter
        from conjdd.minimize import minimize
        from conjdd.oracles import PortedNodeConformanceOracle

        data = json.loads(KEV_CATALOG.read_text())
        records = data["vulnerabilities"]
        import datetime

        snap = Snapshot(
            commit="local", blob="local", source_sha256="local",
            catalog_version=data.get("catalogVersion", "1.0"),
            released=datetime.date.today().isoformat(), records=tuple(records),
        )
        by_cve = {r["cveID"]: r for r in records}
        tree = frontmatter(by_cve["CVE-2026-28318"], snap)
        oracle = PortedNodeConformanceOracle()
        result = minimize(tree, "single_quoted", 80, oracle, max_oracle_calls=20_000)
        final = result.rendered("single_quoted", 80)
        self.assertTrue(final.startswith("shortDescription:"),
                         "the outlier's floor should be the real-prose field, not notes")


if __name__ == "__main__":
    unittest.main()

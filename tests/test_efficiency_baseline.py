"""Section 5's efficiency baseline (docs/research-plan.md), pinned: ddmin
+ exhaustive_1_minimize (this project's actual pipeline) vs.
naive_1_minimize (one-at-a-time left-to-right removal, no partitioning --
the brute-force baseline ddmin itself is classically compared against),
run through the identical full minimize() pipeline on the same real
document and oracle, differing only in character-shrink strategy.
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
class EfficiencyBaselineTests(unittest.TestCase):
    def test_ddmin_beats_naive_on_calls_and_result_size(self):
        """Not just faster: ddmin+exhaustive_1_minimize's partition-based
        search reaches a SMALLER 1-minimal fixed point (19 chars) than
        naive_1_minimize's strictly-single-element greedy left-to-right
        search (21 chars) on the identical real document, using fewer
        oracle calls to get there. Both results are genuinely 1-minimal
        in their own right (no single further character removal
        preserves the trigger for either) -- 1-minimality is a local, not
        global, property, and greedy left-to-right order can lock in
        early choices a partition-based search avoids. This is stronger
        evidence than a pure call-count comparison would be."""
        from okf_bench.kev_portability import Snapshot, frontmatter
        from conjdd.ddmin import naive_1_minimize
        from conjdd.oracles import PortedNodeConformanceOracle
        from conjdd.minimize import minimize

        data = json.loads(KEV_CATALOG.read_text())
        records = data["vulnerabilities"]
        by_cve = {r["cveID"]: r for r in records}
        snap = Snapshot(
            commit="local",
            blob="local",
            source_sha256="local",
            catalog_version=data.get("catalogVersion", "1.0"),
            released=datetime.date.today().isoformat(),
            records=tuple(records),
        )
        tree = frontmatter(by_cve["CVE-2008-4128"], snap)

        smart = minimize(tree, "single_quoted", 80, PortedNodeConformanceOracle(), max_oracle_calls=200_000)
        naive = minimize(
            tree,
            "single_quoted",
            80,
            PortedNodeConformanceOracle(),
            max_oracle_calls=200_000,
            shrink_strategy=naive_1_minimize,
        )
        smart_final = smart.rendered("single_quoted", 80)
        naive_final = naive.rendered("single_quoted", 80)

        self.assertEqual(len(smart_final), 19, f"got {len(smart_final)} chars: {smart_final!r}")
        self.assertEqual(len(naive_final), 21, f"got {len(naive_final)} chars: {naive_final!r}")
        self.assertLess(len(smart_final), len(naive_final))
        self.assertLess(smart.oracle_calls, naive.oracle_calls)


if __name__ == "__main__":
    unittest.main()

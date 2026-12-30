"""Known-answer test (docs/research-plan.md Section 5, first half): does the
actual search converge to something at or below the hand-found minimal
reproducer, and does it reproduce Trace D's style-dependent floor as real
running code, not just a by-hand trace?

Uses PortedNodeConformanceOracle (see oracles.py's docstring on its
verification status) since this environment has no Node runtime. Before
any of these numbers are reported as evidence in the eventual paper, rerun
against RealNodeConformanceOracle and confirm they match.
"""

from __future__ import annotations

import datetime
import json
import unittest
from pathlib import Path

OKF_BENCH_DATA = Path(__file__).resolve().parents[2] / "okf-bench" / "data" / "upstream" / "kev-data"
KEV_CATALOG = OKF_BENCH_DATA / "known_exploited_vulnerabilities.json"


def _load_snapshot():
    from okf_bench.kev_portability import Snapshot

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    return {r["cveID"]: r for r in records}, Snapshot(
        commit="local",
        blob="local",
        source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(),
        records=tuple(records),
    )


@unittest.skipUnless(
    KEV_CATALOG.exists(), "requires okf-bench's pinned KEV data checkout as a sibling repo"
)
class MinimizeKnownAnswerTests(unittest.TestCase):
    def test_single_quoted_reaches_the_true_floor(self):
        """Trace A found a 15-character floor by hand, but that used a
        synthetic 1-character key name ("n") chosen for illustration -- an
        automated search on a real document correctly can't rename the real
        "notes" field, so the true apples-to-apples floor (verified by hand,
        see docs/research-plan.md Section 9) is 19 characters:
        "notes: '\\n\\n  F:\\n\\n  '". Pinned exactly, not just bounded loosely,
        since hoist_field (closes the wrapper-elimination gap) and
        exhaustive_1_minimize (closes ddmin's grid-alignment gap) together
        were built specifically to reach this number -- a looser assertion
        would silently tolerate either regressing."""
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize
        from conjdd.oracles import PortedNodeConformanceOracle

        by_cve, snap = _load_snapshot()
        tree = frontmatter(by_cve["CVE-2008-4128"], snap)
        oracle = PortedNodeConformanceOracle()

        result = minimize(tree, "single_quoted", 80, oracle, max_oracle_calls=5000)
        final = result.rendered("single_quoted", 80)

        self.assertTrue(oracle.triggers(final), "minimized document must still trigger phi")
        self.assertEqual(len(final), 19, f"expected the verified true floor, got {len(final)} chars: {final!r}")

    def test_double_quoted_floor_is_much_larger(self):
        """Trace D's central finding as running code: double-quoted style
        has no cheap reflow (embedding a literal newline never folds, at
        any width), so its achievable floor should be roughly an order of
        magnitude larger than single-quoted's, not comparable. Bounded
        loosely (unlike the single-quoted test), not pinned exactly: unlike
        that floor, this one wasn't hand-verified as the true minimum, just
        confirmed real and reproducible by the search."""
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize
        from conjdd.oracles import PortedNodeConformanceOracle

        by_cve, snap = _load_snapshot()
        tree = frontmatter(by_cve["CVE-2023-4911"], snap)
        oracle = PortedNodeConformanceOracle()

        result = minimize(tree, "double_quoted", 80, oracle, max_oracle_calls=20000)
        final = result.rendered("double_quoted", 80)

        self.assertTrue(oracle.triggers(final))
        self.assertGreater(
            len(final),
            100,
            f"double-quoted floor should be much larger than single-quoted's "
            f"(Trace D), got {len(final)} chars -- if this shrank a lot, check "
            f"whether reflow seeding leaked into a style it shouldn't",
        )

    def test_minimize_is_deterministic(self):
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize
        from conjdd.oracles import PortedNodeConformanceOracle

        by_cve, snap = _load_snapshot()
        oracle = PortedNodeConformanceOracle()

        results = []
        for _ in range(2):
            tree = frontmatter(by_cve["CVE-2008-4128"], snap)
            result = minimize(tree, "single_quoted", 80, oracle, max_oracle_calls=5000)
            results.append(result.rendered("single_quoted", 80))

        self.assertEqual(results[0], results[1])


if __name__ == "__main__":
    unittest.main()

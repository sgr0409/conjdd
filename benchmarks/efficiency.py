"""Section 5's efficiency comparison, run for real (docs/research-plan.md).

Two separate, deliberately non-comparable-without-caveats measurements,
not one number:

1. ddmin+exhaustive_1_minimize vs. the brute-force baseline it's itself
   measured against (ddmin.naive_1_minimize -- one-at-a-time left-to-right
   removal, no partitioning), on the exact same real document, oracle, and
   full minimize() pipeline (drop_field/hoist_field/simplify_list/
   strip_trailing_whitespace/reflow-seeding all identical -- only the
   character-shrink strategy differs). Apples-to-apples: same oracle type,
   same in-process call cost per query.

2. This project's full Question 2 cross-profile characterization (which
   produces exact 1-minimal counterexamples and a proof of unreachability
   for immune styles) vs. OKF-Bench's own reported brute-force validator
   cost for its envelope experiment (11 conditions x 398 documents x 3
   independent validator CLI invocations = 13,134, verified against the
   actual paper text: "Each of the 4,378 documents is checked for
   reference and Ruby-path mapping equality and decision equality before
   all three independent validators are run"). NOT apples-to-apples: their
   13,134 are real subprocess spawns answering a presence/absence question
   per document per condition; this project's calls are in-process
   (PortedNodeConformanceOracle) and answer a strictly stronger question
   (the exact minimal counterexample, or a proof it doesn't exist) per
   style, not per document. Reported side by side with that caveat stated,
   not collapsed into one ratio.
"""

from __future__ import annotations

import datetime
import json
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"

sys.path.insert(0, str(BENCH / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from okf_bench.kev_portability import Snapshot, frontmatter  # noqa: E402
from conjdd.ddmin import naive_1_minimize  # noqa: E402
from conjdd.oracles import PortedNodeConformanceOracle  # noqa: E402
from conjdd.cross_profile import characterize  # noqa: E402
from conjdd.minimize import minimize, BudgetExceeded  # noqa: E402


def _load():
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
    return records, by_cve, snap


class _CountingOracle:
    """Wraps an oracle to count real .triggers() calls, independent of
    minimize()'s own internal counter -- used here so the naive-strategy
    run's count is measured the same way regardless of which
    shrink_strategy produced it."""

    def __init__(self, inner):
        self.inner = inner
        self.calls = 0

    def triggers(self, frontmatter_block, tree=None):
        self.calls += 1
        return self.inner.triggers(frontmatter_block, tree=tree)


def comparison_1_ddmin_vs_naive(by_cve, snap):
    print("=" * 72)
    print("Comparison 1: ddmin+exhaustive_1_minimize vs. naive_1_minimize")
    print("Same real document (CVE-2008-4128, single_quoted), same oracle,")
    print("same full minimize() pipeline -- only the character-shrink")
    print("strategy for the scalar content differs.")
    print("=" * 72)

    tree = frontmatter(by_cve["CVE-2008-4128"], snap)

    smart_oracle = _CountingOracle(PortedNodeConformanceOracle())
    t0 = time.time()
    smart_result = minimize(tree, "single_quoted", 80, smart_oracle, max_oracle_calls=200_000)
    smart_time = time.time() - t0
    smart_final = smart_result.rendered("single_quoted", 80)

    naive_oracle = _CountingOracle(PortedNodeConformanceOracle())
    t0 = time.time()
    naive_result = minimize(
        tree, "single_quoted", 80, naive_oracle, max_oracle_calls=200_000, shrink_strategy=naive_1_minimize
    )
    naive_time = time.time() - t0
    naive_final = naive_result.rendered("single_quoted", 80)

    print(f"ddmin+exhaustive : {len(smart_final):4d} chars, {smart_oracle.calls:6d} oracle calls, {smart_time:.2f}s")
    print(f"naive_1_minimize : {len(naive_final):4d} chars, {naive_oracle.calls:6d} oracle calls, {naive_time:.2f}s")
    print(f"same final result: {smart_final == naive_final}")
    print(f"call ratio (naive / ddmin): {naive_oracle.calls / smart_oracle.calls:.2f}x")
    return {
        "ddmin_chars": len(smart_final),
        "ddmin_calls": smart_oracle.calls,
        "naive_chars": len(naive_final),
        "naive_calls": naive_oracle.calls,
        "same_result": smart_final == naive_final,
    }


def comparison_2_full_sweep_vs_okf_bench_brute_force(records, snap):
    print()
    print("=" * 72)
    print("Comparison 2: full Question 2 sweep vs. OKF-Bench's own reported")
    print("brute-force envelope-experiment validator-call cost")
    print("=" * 72)

    OKF_BENCH_CONDITIONS = 11
    OKF_BENCH_DOCUMENTS = 398  # the frozen envelope corpus, not the live one
    OKF_BENCH_VALIDATORS_PER_DOC_PER_CONDITION = 3  # Node + Rust + okf-gem CLI, verified against paper text
    okf_bench_calls = OKF_BENCH_CONDITIONS * OKF_BENCH_DOCUMENTS * OKF_BENCH_VALIDATORS_PER_DOC_PER_CONDITION
    print(f"OKF-Bench's own reported brute-force cost: {OKF_BENCH_CONDITIONS} x {OKF_BENCH_DOCUMENTS} x "
          f"{OKF_BENCH_VALIDATORS_PER_DOC_PER_CONDITION} = {okf_bench_calls} external validator CLI invocations")
    print("(answers: does document d trigger under condition c? -- a count, not a minimal example)")
    print()

    oracle = _CountingOracle(PortedNodeConformanceOracle())
    t0 = time.time()
    results = characterize(records, lambda r: frontmatter(r, snap), oracle)
    wall = time.time() - t0

    print(f"This project's full Question 2 sweep (live corpus, {len(records)} documents, "
          f"{len(results)} styles): {oracle.calls} in-process oracle calls, {wall:.1f}s wall time")
    print("(answers: what is the exact 1-minimal counterexample per style, or a proof none exists?)")
    print()
    for style, sf in results.items():
        if sf.immune:
            print(f"  {style:15s}: PROVEN immune ({sf.genuine_renders} genuine renders checked, 0 triggers)")
        else:
            print(f"  {style:15s}: floor={sf.floor_chars} chars, {sf.trigger_documents} trigger docs, "
                  f"{sf.oracle_calls} minimize-internal calls")

    print()
    print("NOT a fair ratio without caveats: OKF-Bench's calls are real subprocess")
    print("spawns (Node/Rust/Ruby CLI, each ~10-100ms); this project's calls are")
    print("in-process port checks (microseconds each) answering a strictly stronger")
    print("question per style. Reported side by side, not collapsed into one number.")
    return {"okf_bench_calls": okf_bench_calls, "this_project_calls": oracle.calls, "wall_time": wall, "results": results}


if __name__ == "__main__":
    records, by_cve, snap = _load()
    comparison_1_ddmin_vs_naive(by_cve, snap)
    comparison_2_full_sweep_vs_okf_bench_brute_force(records, snap)

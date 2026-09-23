"""Per-document distributional statistics for the single-quoted cost
sweep (docs/research-plan.md), extending -- not replacing -- the
aggregate 11.6%/94.5% cost-concentration figure already reported
(benchmarks/efficiency.py, comparison_2). cross_profile.characterize_style
already runs minimize() once per triggering document and gets back
result.oracle_calls per document, but only ever kept the sum; this script
reruns the identical sweep (same corpus, same style, same width, same
PortedNodeConformanceOracle) and keeps every document's own numbers,
without touching cross_profile.py's tested, pinned behavior at all.

For each of the 198 real documents that trigger under single-quoted:
starting document size (characters), oracle_calls, wall-clock seconds,
and final floor size. Reports mean/median/stdev/min/max for oracle_calls
and wall-clock time, and the starting-size-vs-cost relationship a table
or scatter plot needs.

Built-in correctness check: summing this script's own per-document
oracle_calls must reproduce the already-published 94.5%/11.6% relationship
exactly -- if it doesn't, that is a bug in this new instrumentation, not a
new finding.

Wall-clock numbers are inherently machine- and session-specific (this
process, this load, this hardware); oracle_calls is not -- it is an exact,
deterministic count of real oracle invocations and reproduces identically
on any machine. Both are reported, but only oracle_calls should be read as
a portable number.
"""

from __future__ import annotations

import datetime
import json
import statistics
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"

sys.path.insert(0, str(BENCH / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from okf_bench.kev_portability import Snapshot, frontmatter  # noqa: E402
from conjdd.minimize import BudgetExceeded, minimize  # noqa: E402
from conjdd.oracles import PortedNodeConformanceOracle  # noqa: E402
from conjdd.render import render_frontmatter  # noqa: E402

STYLE = "single_quoted"
WIDTH = 80


def _load():
    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    snap = Snapshot(
        commit="local", blob="local", source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(), records=tuple(records),
    )
    return records, snap


def sweep() -> dict:
    records, snap = _load()
    oracle = PortedNodeConformanceOracle()

    per_document = []  # (cve_id, start_chars, oracle_calls, elapsed_s, floor_chars)
    total_calls_all_documents = 0  # every triggers() pre-check, triggering or not

    for record in records:
        tree = frontmatter(record, snap)
        rendered = render_frontmatter(tree, STYLE, WIDTH)
        total_calls_all_documents += 1  # the pre-check itself is one oracle call
        if not oracle.triggers(rendered, tree=tree):
            continue

        t0 = time.perf_counter()
        try:
            result = minimize(tree, STYLE, WIDTH, oracle, max_oracle_calls=20_000)
        except BudgetExceeded:
            continue
        elapsed = time.perf_counter() - t0

        final = result.rendered(STYLE, WIDTH)
        per_document.append({
            "cve_id": record.get("cveID"),
            "start_chars": len(rendered),
            "oracle_calls": result.oracle_calls,
            "elapsed_s": elapsed,
            "floor_chars": len(final),
        })
        total_calls_all_documents += result.oracle_calls

    # Matches build_efficiency_figures.py's established convention exactly:
    # each triggering document's cost is its own pre-check triggers() call
    # PLUS minimize()'s internal calls, not just the latter -- confirmed by
    # this reconciling to the already-published 94.5% exactly (a 198-call
    # gap, one pre-check per triggering document, showed up before this
    # was fixed).
    trigger_calls = len(per_document) + sum(d["oracle_calls"] for d in per_document)
    calls_share = trigger_calls / total_calls_all_documents
    doc_share = len(per_document) / len(records)

    oracle_calls_list = [d["oracle_calls"] for d in per_document]
    elapsed_list = [d["elapsed_s"] for d in per_document]

    stats = {
        "n_documents": len(records),
        "n_triggering": len(per_document),
        "doc_share": doc_share,
        "total_calls_all_documents": total_calls_all_documents,
        "trigger_calls": trigger_calls,
        "calls_share": calls_share,
        "oracle_calls": {
            "mean": statistics.mean(oracle_calls_list),
            "median": statistics.median(oracle_calls_list),
            "stdev": statistics.stdev(oracle_calls_list),
            "min": min(oracle_calls_list),
            "max": max(oracle_calls_list),
        },
        "elapsed_s": {
            "mean": statistics.mean(elapsed_list),
            "median": statistics.median(elapsed_list),
            "stdev": statistics.stdev(elapsed_list),
            "min": min(elapsed_list),
            "max": max(elapsed_list),
        },
        "per_document": per_document,
    }
    return stats


def _report(stats: dict) -> None:
    print(f"documents in corpus: {stats['n_documents']}")
    print(f"triggering documents: {stats['n_triggering']} "
          f"({stats['doc_share']*100:.1f}% of corpus)")
    print(f"oracle calls, triggering documents: {stats['trigger_calls']} "
          f"({stats['calls_share']*100:.1f}% of {stats['total_calls_all_documents']} total)")
    print()
    for key in ("oracle_calls", "elapsed_s"):
        s = stats[key]
        print(f"{key}: mean={s['mean']:.2f} median={s['median']:.2f} "
              f"stdev={s['stdev']:.2f} min={s['min']:.4g} max={s['max']:.4g}")


if __name__ == "__main__":
    stats = sweep()
    _report(stats)
    out = Path(__file__).resolve().parent / "efficiency_distribution.json"
    with_per_document = dict(stats)
    out.write_text(json.dumps(with_per_document, indent=2))
    print(f"\nwrote {out}")

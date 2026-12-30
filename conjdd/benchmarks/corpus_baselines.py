"""Corpus-scale reducer comparison (RQ5 at scale): every KEV document that
triggers the M2 defect under a given style, reduced by four reducers with
the same oracle and the same starting text:

- tree-based: minimize() (this project)
- flat: unmodified character-level ddmin over the rendered text
- hdd: HDD* over PyYAML's node tree (conjdd.hdd_yaml_baseline)
- hdd+flat: HDD* followed by character-level ddmin

Oracle: the full four-oracle Shape-1 conjunction (ported Node validator
rejects; Rust toolkit, Ruby gem, and Python reference parser accept), as
in representational_ablation.py. The target validator alone is not a
usable oracle for text-level reducers: any malformed text is "rejected",
so flat ddmin collapses to a few characters of invalid YAML (checked:
4 characters on CVE-2008-4128). The tree-based reducer only ever renders
valid YAML, which is why the cross-profile sweep can use the target alone.

Per document and reducer: final size, oracle calls, and fidelity (every
key in the result is a key of the original tree). Writes
benchmarks/corpus_baselines.json.
"""

from __future__ import annotations

import datetime
import json
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO.parents[0] / "okf-bench"
KEV_CATALOG = BENCH / "data" / "upstream" / "kev-data" / "known_exploited_vulnerabilities.json"

sys.path.insert(0, str(BENCH / "src"))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "benchmarks"))

STYLES = ("single_quoted", "double_quoted")
WIDTH = 80
REDUCERS = ("tree", "flat", "hdd", "hdd+flat")


def _records():
    from okf_bench.kev_portability import Snapshot

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    snap = Snapshot(
        commit="local", blob="local", source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(), records=tuple(records),
    )
    return records, snap


def _run_one(args) -> dict:
    """All four reducers on one (document, style)."""
    cve, style = args
    import yaml

    from okf_bench.kev_portability import frontmatter
    from conjdd.hdd_yaml_baseline import run_hdd
    from conjdd.minimize import minimize
    from conjdd.naive_flat_baseline import naive_flat_minimize
    from conjdd.render import render_frontmatter
    from representational_ablation import _fidelity, _real_keys

    records, snap = _records()
    record = next(r for r in records if r["cveID"] == cve)
    tree = frontmatter(record, snap)
    text = render_frontmatter(tree, style, WIDTH)
    oracle = _oracle()
    real_keys: set[str] = set()
    _real_keys(tree, real_keys)

    out = {"cve": cve, "style": style, "start_chars": len(text)}
    t0 = time.perf_counter()
    r = minimize(tree, style, WIDTH, oracle, max_oracle_calls=50_000)
    final = r.rendered(style, WIDTH)
    out["tree"] = {"chars": len(final), "calls": r.oracle_calls, "s": time.perf_counter() - t0,
                   "faithful": _fidelity(final, real_keys, yaml.safe_load)["faithful"]}

    t0 = time.perf_counter()
    n = naive_flat_minimize(text, oracle, max_oracle_calls=50_000)
    out["flat"] = {"chars": len(n.text), "calls": n.oracle_calls, "s": time.perf_counter() - t0,
                   "converged": n.converged,
                   "faithful": _fidelity(n.text, real_keys, yaml.safe_load)["faithful"]}

    for label, flat in (("hdd", False), ("hdd+flat", True)):
        h = run_hdd(text, oracle, flat_post_pass=flat)
        out[label] = {"chars": len(h.text), "calls": h.oracle_calls, "s": h.elapsed_seconds,
                      "faithful": _fidelity(h.text, real_keys, yaml.safe_load)["faithful"]}
    return out


def _oracle():
    from conjdd.oracles import (
        ConjunctiveOracle,
        PortedNodeConformanceOracle,
        RealPythonReferenceOracle,
        RealRubyGemOracle,
        RealRustToolkitOracle,
    )
    import representational_ablation as ra

    return ConjunctiveOracle(
        PortedNodeConformanceOracle(),
        {
            "rust": RealRustToolkitOracle(ra.RUST_BIN),
            "ruby": RealRubyGemOracle(ra._gem_lib_dir(), ra.GEM_SCRIPT),
            "python": RealPythonReferenceOracle(ra.SPEC_REPO),
        },
    )


def triggering(style: str) -> list[str]:
    from okf_bench.kev_portability import frontmatter
    from conjdd.render import render_frontmatter

    records, snap = _records()
    oracle = _oracle()
    out = []
    for record in records:
        tree = frontmatter(record, snap)
        if oracle.triggers(render_frontmatter(tree, style, WIDTH), tree=tree):
            out.append(record["cveID"])
    return out


def summarize(rows: list[dict]) -> dict:
    summary = {}
    for style in STYLES:
        srows = [r for r in rows if r["style"] == style]
        s = {"n": len(srows)}
        for red in REDUCERS:
            chars = [r[red]["chars"] for r in srows]
            calls = [r[red]["calls"] for r in srows]
            s[red] = {
                "faithful_rate": sum(r[red]["faithful"] for r in srows) / len(srows),
                "chars_median": statistics.median(chars),
                "chars_mean": statistics.mean(chars),
                "calls_median": statistics.median(calls),
                "calls_mean": statistics.mean(calls),
                "calls_total": sum(calls),
            }
        # head-to-head against the tree-based result, document by document
        for red in ("flat", "hdd", "hdd+flat"):
            s[red]["smaller_than_tree"] = sum(r[red]["chars"] < r["tree"]["chars"] for r in srows)
            s[red]["smaller_and_faithful"] = sum(
                r[red]["chars"] < r["tree"]["chars"] and r[red]["faithful"] for r in srows)
        summary[style] = s
    return summary


if __name__ == "__main__":
    jobs = [(cve, style) for style in STYLES for cve in triggering(style)]
    print(f"{len(jobs)} (document, style) cases")
    rows = []
    with ProcessPoolExecutor() as pool:
        for row in pool.map(_run_one, jobs, chunksize=1):
            rows.append(row)
            print(f"{len(rows)}/{len(jobs)} {row['style']} {row['cve']}", flush=True)
    summary = summarize(rows)
    print(json.dumps(summary, indent=2))
    (REPO / "benchmarks" / "corpus_baselines.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2))

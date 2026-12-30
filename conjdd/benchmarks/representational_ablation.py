"""The representational-claim ablation (conjdd-paper manuscript.tex,
Introduction and Related Work): does "hand the rendered document straight
to unmodified ddmin, testing the exact same compound oracle this project's
own tree-based minimize() uses" actually work as well as the tree-based
pipeline this project builds? Run for real, not argued narratively.

Same oracle, same real starting document, same real search primitive
(conjdd.ddmin.ddmin, completely unmodified) for both targets this
comparison covers -- only whether the search is representation-aware
(field-drop/hoist/list-simplify/reflow-seeded scalar-shrink over a tree,
this project's own minimize()) or representation-blind (character-level
ddmin over the already-rendered text, conjdd.naive_flat_baseline) differs.

Two independent real defects, two independent formats (not one format's
result restated), so this isn't a single cherry-picked case:

- OKF (CVE-2008-4128, single_quoted): the paper's own flagship Shape-1
  result, 29 characters via the tree-based pipeline against the real
  four-oracle conjunction.
- TOML (the billing-service config, canonical style): the Section 7.6
  generalization target's real int64-range bug, 37 characters via the
  tree-based pipeline.

For each, report the naive baseline's final size, oracle-call count, wall
time, and convergence status, AND a structural-fidelity check: are the
keys the naive result's parser recovers actually field names that existed
anywhere in the real original document, or are they byte-level splices
across the boundaries of real tokens -- accidental strings that happen to
still parse and still trigger, not a recognizable reduction of the actual
document at all? This second check is what the raw character-count
comparison alone can hide (docs/research-plan.md Section 9 records a case
where the naive baseline's result is numerically *smaller* than the
tree-based one, yet fails this check completely).
"""

from __future__ import annotations

import datetime
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO.parents[0] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"
RUST_BIN = UP / "okf-toolkit-bin" / "okft-aarch64-apple-darwin" / "okf"
GEM_SCRIPT = BENCH / "tools" / "okf_gem_exact_transport.rb"
SPEC_REPO = UP / "open-knowledge-format"

sys.path.insert(0, str(BENCH / "src"))
sys.path.insert(0, str(REPO / "src"))

from conjdd.naive_flat_baseline import naive_flat_minimize  # noqa: E402


def _real_keys(node, out: set[str]) -> None:
    """Every dict key anywhere in the real tree, at any depth -- the
    vocabulary of field names a faithful reduction is allowed to use."""
    if isinstance(node, dict):
        for key, value in node.items():
            out.add(key)
            _real_keys(value, out)
    elif isinstance(node, list):
        for item in node:
            _real_keys(item, out)


def _parsed_keys(node, out: set[str]) -> None:
    _real_keys(node, out)


def _fidelity(result_text: str, real_key_set: set[str], parse_fn) -> dict:
    """Does the naive result actually reduce the real document, or is it an
    accidental splice? Parse the result with the format's own reference
    parser and check whether every key it contains was a real field name
    somewhere in the original document."""
    try:
        parsed = parse_fn(result_text)
    except Exception as exc:  # noqa: BLE001 -- reporting *why* parsing failed is the point
        return {"parses": False, "parse_error": str(exc), "invented_keys": None, "faithful": False}

    found_keys: set[str] = set()
    _parsed_keys(parsed, found_keys)
    invented = sorted(found_keys - real_key_set)
    return {
        "parses": True,
        "found_keys": sorted(found_keys),
        "invented_keys": invented,
        "faithful": not invented,
    }


def _gem_lib_dir() -> Path | None:
    import shutil
    import subprocess

    if shutil.which("gem") is None:
        return None
    result = subprocess.run(["gem", "which", "okf"], capture_output=True, text=True)
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return Path(result.stdout.strip()).parent


def okf_context() -> dict:
    """The OKF case's starting tree, rendered text, and four-oracle
    conjunction, shared with benchmarks/hdd_baseline.py."""
    from okf_bench.kev_portability import Snapshot, frontmatter
    from conjdd.oracles import (
        ConjunctiveOracle,
        PortedNodeConformanceOracle,
        RealPythonReferenceOracle,
        RealRubyGemOracle,
        RealRustToolkitOracle,
    )
    from conjdd.render import render_frontmatter

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    by_cve = {r["cveID"]: r for r in records}
    snap = Snapshot(
        commit="local", blob="local", source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(), records=tuple(records),
    )
    tree = frontmatter(by_cve["CVE-2008-4128"], snap)
    text = render_frontmatter(tree, "single_quoted", 80)
    oracle = ConjunctiveOracle(
        PortedNodeConformanceOracle(),
        {
            "rust": RealRustToolkitOracle(RUST_BIN),
            "ruby": RealRubyGemOracle(_gem_lib_dir(), GEM_SCRIPT),
            "python": RealPythonReferenceOracle(SPEC_REPO),
        },
    )
    return {"tree": tree, "text": text, "oracle": oracle}


def okf_case(max_oracle_calls: int = 1000) -> dict:
    from okf_bench.kev_portability import Snapshot, frontmatter
    from conjdd.oracles import (
        ConjunctiveOracle,
        PortedNodeConformanceOracle,
        RealPythonReferenceOracle,
        RealRubyGemOracle,
        RealRustToolkitOracle,
    )
    from conjdd.render import render_frontmatter
    from conjdd.minimize import minimize
    import yaml

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    by_cve = {r["cveID"]: r for r in records}
    snap = Snapshot(
        commit="local", blob="local", source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(), records=tuple(records),
    )
    tree = frontmatter(by_cve["CVE-2008-4128"], snap)
    text = render_frontmatter(tree, "single_quoted", 80)

    target = PortedNodeConformanceOracle()
    controls = {
        "rust": RealRustToolkitOracle(RUST_BIN),
        "ruby": RealRubyGemOracle(_gem_lib_dir(), GEM_SCRIPT),
        "python": RealPythonReferenceOracle(SPEC_REPO),
    }
    oracle = ConjunctiveOracle(target, controls)

    tree_based = minimize(tree, "single_quoted", 80, oracle, max_oracle_calls=20_000)
    tree_based_final = tree_based.rendered("single_quoted", 80)

    naive = naive_flat_minimize(text, oracle, max_oracle_calls=max_oracle_calls)

    real_keys: set[str] = set()
    _real_keys(tree, real_keys)
    fidelity = _fidelity(naive.text, real_keys, lambda t: yaml.safe_load(t))

    return {
        "name": "OKF (CVE-2008-4128, single_quoted, real 4-oracle conjunction)",
        "starting_chars": len(text),
        "tree_based_chars": len(tree_based_final),
        "tree_based_calls": tree_based.oracle_calls,
        "tree_based_text": tree_based_final,
        "naive_chars": len(naive.text),
        "naive_calls": naive.oracle_calls,
        "naive_converged": naive.converged,
        "naive_elapsed_s": naive.elapsed_seconds,
        "naive_text": naive.text,
        "naive_fidelity": fidelity,
    }


def toml_case(max_oracle_calls: int = 2000) -> dict:
    import tomllib

    from conjdd.oracles import ConjunctiveOracle
    from conjdd.toml_oracles import NodeSmolTomlOracle, PythonTomllibOracle, RubyTomlrbOracle
    from conjdd.toml_render import render_toml
    from conjdd.minimize import minimize

    node_bin = REPO / ".tools" / "node" / "bin" / "node"
    node_modules_dir = REPO / ".tools" / "toml-node"

    tree = {
        "title": "billing-service config",
        "owner": "platform-team",
        "environment": "production",
        "server": {"host": "0.0.0.0", "port": 8443, "max_connections": 10000},
        "billing": {"currency": "USD", "last_invoice_id": 9223372036854775807, "tax_rate": 0.0825},
        "features": {"enabled": ["invoicing", "refunds", "webhooks"]},
    }
    text = render_toml(tree, "canonical", 80)

    target = NodeSmolTomlOracle(str(node_bin), str(node_modules_dir))
    controls = {
        "python_tomllib": PythonTomllibOracle(),
        "ruby_tomlrb": RubyTomlrbOracle(),
    }
    oracle = ConjunctiveOracle(target, controls)

    tree_based = minimize(tree, "canonical", 80, oracle, max_oracle_calls=20_000, render_fn=render_toml)
    tree_based_final = tree_based.rendered("canonical", 80)

    naive = naive_flat_minimize(text, oracle, max_oracle_calls=max_oracle_calls)

    real_keys: set[str] = set()
    _real_keys(tree, real_keys)
    fidelity = _fidelity(naive.text, real_keys, tomllib.loads)

    return {
        "name": "TOML (billing-service config, canonical, 3-oracle conjunction)",
        "starting_chars": len(text),
        "tree_based_chars": len(tree_based_final),
        "tree_based_calls": tree_based.oracle_calls,
        "tree_based_text": tree_based_final,
        "naive_chars": len(naive.text),
        "naive_calls": naive.oracle_calls,
        "naive_converged": naive.converged,
        "naive_elapsed_s": naive.elapsed_seconds,
        "naive_text": naive.text,
        "naive_fidelity": fidelity,
    }


def _report(case: dict) -> None:
    print("=" * 72)
    print(case["name"])
    print("=" * 72)
    print(f"starting document           : {case['starting_chars']} chars")
    print(f"tree-based (this paper)     : {case['tree_based_chars']} chars, "
          f"{case['tree_based_calls']} oracle calls")
    print(f"  -> {case['tree_based_text']!r}")
    print(f"naive flat ddmin (baseline) : {case['naive_chars']} chars, "
          f"{case['naive_calls']} oracle calls, converged={case['naive_converged']}, "
          f"{case['naive_elapsed_s']:.1f}s")
    print(f"  -> {case['naive_text']!r}")
    fid = case["naive_fidelity"]
    if not fid["parses"]:
        print(f"  naive result does not even parse: {fid['parse_error']}")
    else:
        print(f"  naive result keys: {fid['found_keys']}")
        print(f"  keys NOT present anywhere in the real original document: {fid['invented_keys']}")
        print(f"  faithful reduction of the real document: {fid['faithful']}")
    print()


if __name__ == "__main__":
    okf = okf_case()
    _report(okf)
    toml = toml_case()
    _report(toml)

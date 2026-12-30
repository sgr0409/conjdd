"""Structure-aware baseline comparison: Hierarchical Delta Debugging
against the tree-based minimize(), same oracle, same starting document,
same two cases as benchmarks/representational_ablation.py.

- TOML (billing-service config, three-oracle conjunction): picireny 21.8,
  the maintained HDD implementation (Hodovan & Kiss), driven through its
  CLI with the TOML grammar from ANTLR grammars-v4, in four
  parametrizations: HDD (prune), coarse HDD (coarse-prune), HDD with
  hoisting (prune+hoist), and coarse HDD with hoisting.
- OKF (CVE-2008-4128, single_quoted, four-oracle conjunction): grammars-v4
  has no YAML grammar, so HDD runs over PyYAML's own node tree
  (conjdd.hdd_yaml_baseline), alone and followed by a character-level
  ddmin pass.

For each result: final size, oracle calls, wall time, and the same
structural-fidelity check the ablation uses (are all keys in the result
field names from the original document?).

Environment: run with a Python >= 3.11 that has PyYAML (okf-bench's .venv).
picireny lives in its own venv, .tools/reducers-venv (pip install
picireny==21.8 'setuptools<70'); grammars in .tools/grammars/toml, pinned
to grammars-v4 commit 8af0d4c26c796ea27c15c3d85418f2d0f77c3adb.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "benchmarks"))
sys.path.insert(0, str(REPO / "src"))

import representational_ablation as ra  # noqa: E402  (shared paths, fixtures, fidelity check)

PICIRENY = REPO / ".tools" / "reducers-venv" / "bin" / "picireny"
TOML_GRAMMARS = REPO / ".tools" / "grammars" / "toml"
PHASES = ["prune", "coarse-prune", "prune+hoist", "coarse-prune+hoist"]


def _toml_tree() -> dict:
    return {
        "title": "billing-service config",
        "owner": "platform-team",
        "environment": "production",
        "server": {"host": "0.0.0.0", "port": 8443, "max_connections": 10000},
        "billing": {"currency": "USD", "last_invoice_id": 9223372036854775807, "tax_rate": 0.0825},
        "features": {"enabled": ["invoicing", "refunds", "webhooks"]},
    }


def run_picireny(text: str, phase: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src = tmp / "input.toml"
        src.write_text(text)
        log = tmp / "calls.log"
        log.write_text("")
        test = tmp / "test.sh"
        test.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{REPO / "benchmarks" / "_picireny_toml_test.py"}" "$1"\n'
        )
        test.chmod(0o755)
        out = tmp / "out"
        env = dict(os.environ, CONJDD_CALL_LOG=str(log))
        start = time.monotonic()
        subprocess.run(
            [
                str(PICIRENY), "-i", str(src), "--test", str(test),
                "-g", str(TOML_GRAMMARS / "TomlLexer.g4"), str(TOML_GRAMMARS / "TomlParser.g4"),
                "-s", "document", "--phase", phase, "-o", str(out), "-q",
            ],
            check=True, env=env,
        )
        elapsed = time.monotonic() - start
        result = (out / "input.toml").read_text()
        calls = len(log.read_text().splitlines())
    return {"text": result, "calls": calls, "elapsed_s": elapsed}


def toml_case() -> dict:
    import tomllib

    from conjdd.toml_render import render_toml

    tree = _toml_tree()
    text = render_toml(tree, "canonical", 80)
    real_keys: set[str] = set()
    ra._real_keys(tree, real_keys)
    rows = {}
    for phase in PHASES:
        r = run_picireny(text, phase)
        r["chars"] = len(r["text"])
        r["fidelity"] = ra._fidelity(r["text"], real_keys, tomllib.loads)
        rows[f"picireny {phase}"] = r
    return {"name": "TOML (billing-service config)", "starting_chars": len(text), "rows": rows}


def okf_case() -> dict:
    import yaml

    from conjdd.hdd_yaml_baseline import run_hdd

    ctx = ra.okf_context()
    real_keys: set[str] = set()
    ra._real_keys(ctx["tree"], real_keys)
    rows = {}
    for label, flat in [("HDD* (YAML node tree)", False), ("HDD* + flat ddmin", True)]:
        r = run_hdd(ctx["text"], ctx["oracle"], flat_post_pass=flat)
        rows[label] = {
            "text": r.text,
            "chars": len(r.text),
            "calls": r.oracle_calls,
            "elapsed_s": r.elapsed_seconds,
            "fidelity": ra._fidelity(r.text, real_keys, yaml.safe_load),
        }
    return {"name": "OKF (CVE-2008-4128, single_quoted)", "starting_chars": len(ctx["text"]), "rows": rows}


def _report(case: dict) -> None:
    print("=" * 72)
    print(f"{case['name']}: starting document {case['starting_chars']} chars")
    for label, r in case["rows"].items():
        fid = r["fidelity"]
        print(f"- {label}: {r['chars']} chars, {r['calls']} oracle calls, {r['elapsed_s']:.1f}s, "
              f"faithful={fid['faithful']} invented={fid.get('invented_keys')}")
        print(f"    {r['text']!r}")


if __name__ == "__main__":
    results = [toml_case(), okf_case()]
    for case in results:
        _report(case)
    (REPO / "benchmarks" / "hdd_baseline.json").write_text(json.dumps(results, indent=2))

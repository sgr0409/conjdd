"""How the Section 5 TOML generalization target's real trigger was
found: sweep the official `toml-test` conformance suite (data/upstream/
toml-test, pinned commit in docs/upstream.md) across four TOML
implementations, looking for a real disagreement -- not a synthetic or
hand-constructed one. Run this to reproduce the search (not to
re-derive the trigger this project actually minimizes, which is a
larger, more realistic composite config file -- see toml_oracles.py and
tests/test_toml_minimize.py -- built once this sweep identified the
mechanism, the same relationship the JSON Schema Test Suite sweep has
to that generalization target's own trigger).

Four implementations swept, only three used as this project's actual
oracle set. Python `toml` (PyPI, v0.10.2) disagrees on the overwhelming
majority of cases -- it predates TOML 1.0's finalization and simply
doesn't implement the current spec, not a single clean, explainable
bug the way this project's other real triggers are. Included here for
transparency (an honest negative/uninteresting finding, not hidden),
excluded from the actual oracle set (js_oracles.py-style: "genuinely
independent," not "any package with the right name on PyPI") for
exactly that reason.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TOML_TEST = Path(__file__).resolve().parents[1] / "data" / "upstream" / "toml-test" / "tests"
NODE_BIN = Path(__file__).resolve().parents[1] / ".tools" / "node" / "bin" / "node"
NODE_MODULES_DIR = Path(__file__).resolve().parents[1] / ".tools" / "toml-node"


def _collect_files() -> tuple[list[Path], list[Path]]:
    valid = sorted((TOML_TEST / "valid").rglob("*.toml"))
    invalid = sorted((TOML_TEST / "invalid").rglob("*.toml"))
    return valid, invalid


def _python_tomllib_accepts(text_or_err) -> bool:
    if isinstance(text_or_err, Exception):
        return False
    import tomllib

    try:
        tomllib.loads(text_or_err)
        return True
    except tomllib.TOMLDecodeError:
        return False


def _python_toml_pkg_accepts(text_or_err) -> bool:
    """The outdated third-party package -- swept for transparency, not
    used as an oracle. See module docstring."""
    if isinstance(text_or_err, Exception):
        return False
    import toml as toml_pkg

    try:
        toml_pkg.loads(text_or_err)
        return True
    except Exception:
        return False


_RUBY_SCRIPT = """
require "tomlrb"
require "json"
paths = JSON.parse(STDIN.read)
results = {}
paths.each do |p|
  begin
    Tomlrb.load_file(p)
    results[p] = true
  rescue
    results[p] = false
  end
end
puts JSON.generate(results)
"""

_NODE_SCRIPT = """
const { parse } = require(process.env.NODE_MODULES_DIR + "/node_modules/smol-toml");
const fs = require("fs");
const paths = JSON.parse(fs.readFileSync(0, "utf8"));
const results = {};
for (const p of paths) {
  try {
    parse(fs.readFileSync(p, "utf8"));
    results[p] = true;
  } catch (e) {
    results[p] = false;
  }
}
process.stdout.write(JSON.stringify(results));
"""


def _ruby_batch_accepts(files: list[Path]) -> dict[str, bool]:
    payload = json.dumps([str(f) for f in files])
    result = subprocess.run(["ruby", "-e", _RUBY_SCRIPT], input=payload, capture_output=True, text=True)
    if result.returncode != 0:
        print("RUBY STDERR:", result.stderr[:2000], file=sys.stderr)
        return {}
    return json.loads(result.stdout)


def _node_batch_accepts(files: list[Path]) -> dict[str, bool]:
    payload = json.dumps([str(f) for f in files])
    env = dict(os.environ)
    env["NODE_MODULES_DIR"] = str(NODE_MODULES_DIR)
    result = subprocess.run(
        [str(NODE_BIN), "-e", _NODE_SCRIPT], input=payload, capture_output=True, text=True, env=env
    )
    if result.returncode != 0:
        print("NODE STDERR:", result.stderr[:2000], file=sys.stderr)
        return {}
    return json.loads(result.stdout)


def sweep():
    valid_files, invalid_files = _collect_files()
    all_files = valid_files + invalid_files
    print(f"valid: {len(valid_files)}, invalid: {len(invalid_files)}, total: {len(all_files)}")

    ruby_results = _ruby_batch_accepts(all_files)
    node_results = _node_batch_accepts(all_files)

    disagreements = []
    for f in all_files:
        try:
            text: object = f.read_text(encoding="utf-8")
        except UnicodeDecodeError as e:
            # tests/invalid/encoding/*.toml are deliberately invalid
            # UTF-8 -- every implementation should reject these, and a
            # decode failure here is itself that rejection, not a bug.
            text = e

        values = {
            "expected": f in valid_files,
            "python_tomllib": _python_tomllib_accepts(text),
            "python_toml_pkg": _python_toml_pkg_accepts(text),
            "ruby_tomlrb": ruby_results.get(str(f)),
            "node_smol_toml": node_results.get(str(f)),
        }
        bool_values = {k: v for k, v in values.items() if isinstance(v, bool)}
        if len(set(bool_values.values())) > 1:
            disagreements.append((f, values))

    return disagreements


if __name__ == "__main__":
    disagreements = sweep()
    print(f"\nTOTAL disagreements: {len(disagreements)}\n")
    for f, values in disagreements:
        print(f"- [{f.relative_to(TOML_TEST)}] {values}")

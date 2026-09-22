"""How the Section 5 generalization target's real trigger was found:
sweep the official JSON Schema Test Suite (data/upstream/json-schema-
test-suite, pinned in docs/upstream.md) across four genuinely
independent validators, looking for a real disagreement -- not a
synthetic or hand-constructed one. Run this to reproduce the search
(not to re-derive the trigger the project actually uses, which is a
larger, more realistic composite example -- see js_oracles.py and
tests/test_js_minimize.py -- built once this sweep identified the
mechanism).

Four independent implementations, all actually installed and runnable
in this environment (see docs/upstream.md for pinned versions): Python
`jsonschema`, Python `fastjsonschema` (a different codebase from
`jsonschema` despite the shared language), Rust `jsonschema-rs` (via
Python bindings), Ruby `json_schemer` (shelled out).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import fastjsonschema
import jsonschema
import jsonschema_rs

SUITE = Path(__file__).resolve().parents[1] / "data" / "upstream" / "json-schema-test-suite" / "tests"

DRAFT_VALIDATORS = {
    "draft7": (jsonschema.Draft7Validator, jsonschema_rs.Draft7Validator),
    "draft2020-12": (jsonschema.Draft202012Validator, jsonschema_rs.Draft202012Validator),
}

_RUBY_SCRIPT = """
require "json"
require "json_schemer"
input = JSON.parse(STDIN.read)
results = input.map do |c|
  begin
    schemer = JSONSchemer.schema(c["schema"])
    { ok: true, valid: schemer.valid?(c["data"]) }
  rescue => e
    { ok: false, error: e.class.to_s }
  end
end
puts JSON.generate(results)
"""


def load_cases(draft: str) -> list[dict]:
    cases = []
    for f in sorted((SUITE / draft).glob("*.json")):
        if "optional" in str(f):
            continue
        for group in json.loads(f.read_text()):
            for t in group.get("tests", []):
                cases.append(
                    {
                        "file": f.name,
                        "group": group["description"],
                        "schema": group["schema"],
                        "description": t["description"],
                        "data": t["data"],
                        "expected": t["valid"],
                    }
                )
    return cases


def _ruby_batch_check(cases: list[dict]) -> list[dict | None]:
    """One Ruby process for the whole batch (same convention as this
    project's other Ruby oracles, e.g. the OKF-side exact-transport
    sweep in Section 2 shape 2's search)."""
    payload = json.dumps([{"schema": c["schema"], "data": c["data"]} for c in cases])
    result = subprocess.run(["ruby", "-e", _RUBY_SCRIPT], input=payload, capture_output=True, text=True)
    if result.returncode != 0:
        print("RUBY STDERR:", result.stderr[:2000], file=sys.stderr)
        return [None] * len(cases)
    return json.loads(result.stdout)


def sweep_draft(draft: str) -> list[tuple[dict, dict]]:
    py_cls, rs_cls = DRAFT_VALIDATORS[draft]
    cases = load_cases(draft)

    py_results, rs_results, fj_results = [], [], []
    for c in cases:
        schema, data = c["schema"], c["data"]
        try:
            py_results.append(py_cls(schema).is_valid(data))
        except Exception as e:
            py_results.append(f"ERR:{type(e).__name__}")
        try:
            rs_results.append(rs_cls(schema).is_valid(data))
        except Exception as e:
            rs_results.append(f"ERR:{type(e).__name__}")
        try:
            validate = fastjsonschema.compile(schema)
            try:
                validate(data)
                fj_results.append(True)
            except fastjsonschema.JsonSchemaException:
                fj_results.append(False)
        except Exception as e:
            fj_results.append(f"ERR:{type(e).__name__}")

    rb_results = _ruby_batch_check(cases)

    disagreements = []
    for c, py, rs, fj, rb in zip(cases, py_results, rs_results, fj_results, rb_results):
        rb_valid = rb["valid"] if rb and rb.get("ok") else f"ERR:{rb.get('error') if rb else 'proc_failed'}"
        values = {
            "expected": c["expected"],
            "python_jsonschema": py,
            "rust_jsonschema_rs": rs,
            "python_fastjsonschema": fj,
            "ruby_json_schemer": rb_valid,
        }
        bool_values = {k: v for k, v in values.items() if isinstance(v, bool)}
        if len(set(bool_values.values())) > 1:
            disagreements.append((c, values))
    return disagreements


if __name__ == "__main__":
    total = 0
    for draft in DRAFT_VALIDATORS:
        disagreements = sweep_draft(draft)
        print(f"{draft}: {len(disagreements)} disagreements")
        for c, values in disagreements[:10]:
            print(f"  - [{c['file']} / {c['group']} / {c['description']}] {values}")
        total += len(disagreements)
    print("TOTAL:", total)

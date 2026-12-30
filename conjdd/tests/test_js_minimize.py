"""Section 5's generalization target (docs/research-plan.md): the
algorithm applied to a second, independent format and consumer set --
JSON Schema validation, not OKF -- to support the claim that the
algorithm is the contribution, not the OKF-Bench bug packaged
differently.

Real trigger: fastjsonschema's `const` implementation uses Python's
native `!=` operator (verified from source, js_oracles.py), so
`0 != False` being False in Python means it silently accepts `0` where
a schema pins `const: false`. Three independent implementations (Python
`jsonschema`, Rust `jsonschema-rs`, Ruby `json_schemer`) all correctly
reject it, matching the official JSON Schema Test Suite's own documented
expectation for the equivalent minimal case.
"""

from __future__ import annotations

import shutil
import unittest

_missing = [] if shutil.which("ruby") is not None else ["ruby"]
try:
    import fastjsonschema as _fastjsonschema  # noqa: F401
except ImportError:
    _missing.append("fastjsonschema (pip)")
try:
    import jsonschema as _jsonschema  # noqa: F401
except ImportError:
    _missing.append("jsonschema (pip)")
try:
    import jsonschema_rs as _jsonschema_rs  # noqa: F401
except ImportError:
    _missing.append("jsonschema_rs (pip)")


def _build_oracle():
    from conjdd.js_oracles import (
        ConjunctiveSchemaOracle,
        PythonFastJsonschemaOracle,
        PythonJsonschemaOracle,
        RubyJsonSchemerOracle,
        RustJsonschemaRsOracle,
    )

    return ConjunctiveSchemaOracle(
        target=PythonFastJsonschemaOracle(),
        controls={
            "python_jsonschema": PythonJsonschemaOracle(),
            "rust_jsonschema_rs": RustJsonschemaRsOracle(),
            "ruby_json_schemer": RubyJsonSchemerOracle(),
        },
    )


# A realistic composite schema -- the kind a real deployment-manifest
# author would write, with several ordinary constraints (type, pattern,
# required, additionalProperties) surrounding the one field pinned via
# `const` -- not the JSON Schema Test Suite's own already-tiny synthetic
# case. Minimizing this, not the test suite's own example, is what
# demonstrates the algorithm does real work on this second target rather
# than merely reproducing an already-minimal input.
_REALISTIC_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Deployment manifest",
    "type": "object",
    "required": ["name", "version", "canary", "replicas", "owner"],
    "properties": {
        "name": {"type": "string", "minLength": 1, "pattern": "^[a-z][a-z0-9-]*$"},
        "version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
        "canary": {
            "description": "Canary deployments are disabled fleet-wide; must always be literal false.",
            "const": False,
        },
        "replicas": {"type": "integer", "minimum": 1, "maximum": 64},
        "owner": {"type": "string", "format": "email"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "additionalProperties": False,
}
_REALISTIC_INSTANCE = {
    "name": "billing-worker",
    "version": "3.4.1",
    "canary": 0,
    "replicas": 4,
    "owner": "platform-team@example.com",
    "tags": ["prod", "us-east-1"],
}


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class JsMinimizeTests(unittest.TestCase):
    def test_realistic_manifest_triggers(self):
        oracle = _build_oracle()
        self.assertTrue(oracle.triggers(_REALISTIC_SCHEMA, _REALISTIC_INSTANCE))
        diagnosis = oracle.diagnose(_REALISTIC_SCHEMA, _REALISTIC_INSTANCE)
        self.assertTrue(diagnosis["target_accepts"], "fastjsonschema should wrongly accept canary: 0")
        self.assertFalse(diagnosis["python_jsonschema"])
        self.assertFalse(diagnosis["rust_jsonschema_rs"])
        self.assertFalse(diagnosis["ruby_json_schemer"])

    def test_true_minimum(self):
        """Minimizing the realistic composite document strips away every
        field not load-bearing for the bug -- title, $schema, type,
        required, additionalProperties, name/version/replicas/owner/tags
        and all their own constraints -- converging to exactly the
        const/canary substructure, independently rediscovering
        (via search, not by being handed the answer) essentially the same
        minimal shape the JSON Schema Test Suite's own hand-curated
        const.json example uses."""
        from conjdd.js_minimize import minimize_schema_instance

        oracle = _build_oracle()
        result = minimize_schema_instance(
            _REALISTIC_SCHEMA, _REALISTIC_INSTANCE, oracle, max_oracle_calls=20_000
        )

        self.assertTrue(oracle.triggers(result.schema, result.instance), "must remain a valid counterexample")
        self.assertEqual(result.schema, {"properties": {"canary": {"const": False}}})
        self.assertEqual(result.instance, {"canary": 0})

        diagnosis = oracle.diagnose(result.schema, result.instance)
        self.assertTrue(diagnosis["target_accepts"])
        self.assertFalse(diagnosis["python_jsonschema"])
        self.assertFalse(diagnosis["rust_jsonschema_rs"])
        self.assertFalse(diagnosis["ruby_json_schemer"])


if __name__ == "__main__":
    unittest.main()

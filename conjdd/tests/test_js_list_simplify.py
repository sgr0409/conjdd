"""Exercises simplify_list_to_one (operators.py) on a real trigger --
the one operator in Section 4's original sketch that had never actually
fired in this project before (every prior real trigger's lists were
either absent-and-droppable, or never present at all). Found on the
JSON Schema generalization target (Section 5), not manufactured: a real
draft-ambiguity bug distinct from the const/!= bug js_minimize.py's
other test already exercises.

Real mechanism, verified directly (not assumed): with no `$schema`
declared (an ordinary, common omission, not a contrived edge case),
Python `jsonschema` and Rust `jsonschema-rs` both default to Draft
2020-12 semantics, where array-form `items` (the draft-7-and-earlier
tuple-validation syntax) isn't a recognized shape at all -- and neither
library gracefully ignores or rejects it, both raise an unhandled
exception instead (verified: AttributeError from `jsonschema`,
ValidationError from `jsonschema-rs`, both from schema *compilation*,
not instance validation). Ruby `json_schemer` tolerates the same
undeclared-draft array-form `items` and returns valid. Treating a crash
as non-acceptance (js_oracles.py's accepts() methods), this is a
genuine three-way conjunctive disagreement: target (Ruby) accepts,
both controls effectively reject (by crashing).
"""

from __future__ import annotations

import shutil
import unittest

_missing = [] if shutil.which("ruby") is not None else ["ruby"]
try:
    import jsonschema as _jsonschema  # noqa: F401
except ImportError:
    _missing.append("jsonschema (pip)")
try:
    import jsonschema_rs as _jsonschema_rs  # noqa: F401
except ImportError:
    _missing.append("jsonschema_rs (pip)")


def _build_oracle():
    from conjdd.js_oracles import ConjunctiveSchemaOracle, PythonJsonschemaOracle, RustJsonschemaRsOracle, RubyJsonSchemerOracle

    return ConjunctiveSchemaOracle(
        target=RubyJsonSchemerOracle(),
        controls={
            "python_jsonschema": PythonJsonschemaOracle(),
            "rust_jsonschema_rs": RustJsonschemaRsOracle(),
        },
    )


# Realistic: a shipment-tracking schema with a real-world-plausible
# tuple-validation business rule (only the first three checkpoints are
# format-checked; no more than three permitted at all) -- not the
# minimal shape the bug actually needs, so minimization has real work to
# do. No `$schema` declared, matching a great many real, ordinary,
# hand-written schemas -- not a contrived omission.
_REALISTIC_SCHEMA = {
    "title": "Shipment tracking record",
    "type": "object",
    "required": ["shipmentId", "carrier", "checkpoints"],
    "properties": {
        "shipmentId": {"type": "string", "pattern": "^SHP-[0-9]{6}$"},
        "carrier": {"type": "string", "minLength": 1},
        "destination": {"type": "string"},
        "checkpoints": {
            "description": (
                "Only the first three checkpoints are format-checked; "
                "no more than three are permitted at all."
            ),
            "items": [{"type": "string"}, {"type": "string"}, {"type": "string"}],
            "additionalItems": False,
        },
    },
    "additionalProperties": False,
}
_REALISTIC_INSTANCE = {
    "shipmentId": "SHP-482913",
    "carrier": "FastFreight Logistics",
    "destination": "Rotterdam",
    "checkpoints": ["origin-scan", "hub-transfer", "customs-clearance", "final-mile", "delivered"],
}


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class JsListSimplifyTests(unittest.TestCase):
    def test_realistic_shipment_record_triggers(self):
        oracle = _build_oracle()
        self.assertTrue(oracle.triggers(_REALISTIC_SCHEMA, _REALISTIC_INSTANCE))
        diagnosis = oracle.diagnose(_REALISTIC_SCHEMA, _REALISTIC_INSTANCE)
        self.assertTrue(diagnosis["target_accepts"], "json_schemer should wrongly accept the 5-checkpoint shipment")
        self.assertFalse(diagnosis["python_jsonschema"])
        self.assertFalse(diagnosis["rust_jsonschema_rs"])

    def test_simplify_list_to_one_fires_twice_on_the_true_minimum(self):
        """Minimizing converges to a document where BOTH real lists in
        the document -- the schema's own `items` tuple-validation array
        (3 -> 1 elements) and the instance's `checkpoints` array
        (5 -> 1 elements) -- were reduced by simplify_list_to_one, not
        merely tried and rejected. `additionalItems` itself drops away
        entirely (drop_field), since the true minimal mechanism turns
        out not to need it at all -- the bug is about undeclared-draft
        array-form `items` alone, simpler than the additionalItems-
        miscounting mechanism this trigger was originally built to
        demonstrate. Deterministic across repeated runs."""
        from conjdd.js_minimize import minimize_schema_instance

        oracle = _build_oracle()
        result = minimize_schema_instance(
            _REALISTIC_SCHEMA, _REALISTIC_INSTANCE, oracle, max_oracle_calls=20_000
        )

        self.assertTrue(oracle.triggers(result.schema, result.instance), "must remain a valid counterexample")
        self.assertEqual(result.schema, {"properties": {"checkpoints": {"items": [{}]}}})
        self.assertEqual(result.instance, {"checkpoints": ["n"]})
        self.assertEqual(result.oracle_calls, 47)

        # both lists actually reached length 1 -- the operator this test
        # exists to exercise genuinely fired, not just got tried.
        self.assertEqual(len(result.schema["properties"]["checkpoints"]["items"]), 1)
        self.assertEqual(len(result.instance["checkpoints"]), 1)

        diagnosis = oracle.diagnose(result.schema, result.instance)
        self.assertTrue(diagnosis["target_accepts"])
        self.assertFalse(diagnosis["python_jsonschema"])
        self.assertFalse(diagnosis["rust_jsonschema_rs"])


if __name__ == "__main__":
    unittest.main()

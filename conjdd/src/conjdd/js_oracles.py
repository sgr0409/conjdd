"""Oracles for a second, independent target format (docs/research-plan.md
Section 5's generalization requirement, so this project's claim is "the
algorithm," not "the OKF-Bench bug, packaged differently"): JSON Schema
validation, consumed directly as parsed schema+instance trees. Unlike
OKF's YAML frontmatter, this domain has no rendering-ambiguity layer at
all -- all four validators below consume the same parsed JSON tree
directly, so there is no analog to render.py's style/width profile.
That's a genuine, worth-stating difference between the two targets, not
a gap in this module.

Four genuinely independent implementations, all actually installed and
runnable in this environment (pip/gem, see docs/upstream.md for pinned
versions): Python `jsonschema` (the canonical pure-Python
implementation), Python `fastjsonschema` (compiles the schema to Python
source ahead of time -- a different codebase despite the shared
language, and the one with the real bug found here), Rust
`jsonschema-rs` (via its Python bindings), and Ruby `json_schemer`
(shelled out, one process per call -- same convention as this project's
existing Ruby oracles, e.g. oracles.RealRubyGemOracle).
"""

from __future__ import annotations

import json
import subprocess
from typing import Any, Protocol


class AcceptOracle(Protocol):
    def accepts(self, schema: Any, instance: Any) -> bool: ...


class PythonJsonschemaOracle:
    """The canonical, most widely used pure-Python implementation.

    Draft auto-detected from the schema's own `$schema` (jsonschema's own
    `validator_for`), not hardcoded to one draft version. Found necessary
    while exercising simplify_list_to_one (docs/research-plan.md Section
    9): a real draft-7-style tuple-validation schema (`"items": [...]`,
    array-form) crashes under a hardcoded Draft202012Validator (2020-12
    replaced array-form `items` with `prefixItems`, so the 2020-12
    validator misreads the list as a malformed single-schema object) --
    the earlier const-bug trigger never exposed this because it happened
    to declare a 2020-12 `$schema` itself, matching what was hardcoded by
    coincidence, not by correctness.

    accepts() treats a crash as non-acceptance, not a propagated
    exception: a schema this library can't even process without an
    unhandled AttributeError is definitely not one it accepted, and an
    array-form `items` with no `$schema` declared (real, common,
    perfectly ordinary omission) does exactly that here -- confirmed
    directly, not assumed defensive coding. This is a real, second,
    independent way this schema shape is mishandled, distinct from
    json_schemer's silent wrong-accept below."""

    def accepts(self, schema: Any, instance: Any) -> bool:
        from jsonschema.validators import validator_for

        try:
            return validator_for(schema)(schema).is_valid(instance)
        except Exception:
            return False


class RustJsonschemaRsOracle:
    """A completely independent codebase (Rust), via its Python bindings.
    Draft auto-detected the same way and for the same reason as
    PythonJsonschemaOracle above (jsonschema_rs.validator_for). Also
    crashes rather than cleanly rejecting on the same undeclared-`$schema`
    array-form-`items` shape (a real ValidationError raised from schema
    compilation itself, not instance validation) -- same
    crash-treated-as-non-acceptance handling, same reasoning."""

    def accepts(self, schema: Any, instance: Any) -> bool:
        import jsonschema_rs

        try:
            # Unlike jsonschema.validators.validator_for (returns a
            # class, instantiate with the schema), jsonschema_rs's
            # validator_for returns an already-compiled validator
            # instance directly.
            return jsonschema_rs.validator_for(schema).is_valid(instance)
        except Exception:
            return False


class PythonFastJsonschemaOracle:
    """The buggy target. Root cause verified from source, not guessed:
    fastjsonschema/draft06.py's generate_const emits generated Python
    code using the language's native `!=` operator to compare the
    instance against the const value (`if {variable} != {const}:
    raise...`). Python's `0 != False` and `1 != True` are both False --
    the language treats bool as a numeric subtype -- so the generated
    validator silently accepts `0` where a schema pins `const: false`,
    and `1` where it pins `const: true`, contradicting the JSON Schema
    spec's own const semantics (instance equality must be type-sensitive:
    `false` and `0` are distinct JSON values) and, in this project's own
    prior vocabulary, exactly the same class of bug as
    oracles.exact_transport_match's `type(original) is not type(parsed)`
    guard exists to prevent on the OKF side.

    Confirmed present in the pinned version (2.21.2, docs/upstream.md)
    and confirmed FIXED in 2.22.2 (generate_const there calls a new
    `_enum_value_matches` helper instead of the language's native `!=`) --
    checked directly against both versions' actual source, not assumed.
    Real, and since patched upstream, exactly like this project's own
    treatment of the OKF M2 bug elsewhere; the version pin in
    docs/upstream.md is load-bearing here, not incidental, since a bare
    `pip install fastjsonschema` today no longer reproduces this."""

    def accepts(self, schema: Any, instance: Any) -> bool:
        import fastjsonschema

        try:
            fastjsonschema.validate(schema, instance)
            return True
        except fastjsonschema.JsonSchemaException:
            return False


class RubyJsonSchemerOracle:
    """Shelled out, one process per call -- same convention as this
    project's existing Ruby oracles (oracles.RealRubyGemOracle)."""

    _SCRIPT = """
require "json"
require "json_schemer"
input = JSON.parse(STDIN.read)
schemer = JSONSchemer.schema(input["schema"])
puts JSON.generate({valid: schemer.valid?(input["data"])})
"""

    def __init__(self, ruby_bin: str = "ruby"):
        import shutil

        if shutil.which(ruby_bin) is None:
            raise RuntimeError(f"{ruby_bin!r} not found on PATH")
        self.ruby_bin = ruby_bin

    def accepts(self, schema: Any, instance: Any) -> bool:
        payload = json.dumps({"schema": schema, "data": instance})
        result = subprocess.run(
            [self.ruby_bin, "-e", self._SCRIPT], input=payload, capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"json_schemer failed: {result.stderr}")
        return json.loads(result.stdout)["valid"]


class ConjunctiveSchemaOracle:
    """The Section 2 shape-1 predicate, generalized to a two-tree
    (schema, instance) domain rather than OKF's single-rendered-text
    domain: the target wrongly ACCEPTS an (schema, instance) pair that
    every control correctly REJECTS. Same conjunctive-disagreement shape
    as oracles.ConjunctiveOracle (target must trigger the bug, controls
    must all disagree with it in the correct direction), independently
    reimplemented here rather than reused, because the underlying data
    shape genuinely differs (two trees, no rendered text) -- exactly the
    kind of "same pattern, necessarily different code" result Section 5's
    generalization is meant to test for."""

    def __init__(self, target: AcceptOracle, controls: dict[str, AcceptOracle]):
        self.target = target
        self.controls = controls

    def triggers(self, schema: Any, instance: Any) -> bool:
        if not self.target.accepts(schema, instance):
            return False
        return all(not oracle.accepts(schema, instance) for oracle in self.controls.values())

    def diagnose(self, schema: Any, instance: Any) -> dict:
        return {
            "target_accepts": self.target.accepts(schema, instance),
            **{name: oracle.accepts(schema, instance) for name, oracle in self.controls.items()},
        }

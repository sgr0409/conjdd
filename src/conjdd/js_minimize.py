"""Question 1's search loop, generalized to a second, independent target
format (docs/research-plan.md Section 5): JSON Schema's const-vs-
numeric-equality bug (js_oracles.py), rather than OKF's YAML frontmatter
M2 bug.

Deliberately reuses operators.py wholesale, unmodified: field_paths,
drop_field, wrapper_paths, hoist_field, list_paths, simplify_list_to_one,
and scalar_paths all turned out to already be genuinely format-agnostic
plain dict/list/str tree operations, with no OKF- or YAML-specific logic
in any of them -- confirmed by using them here without changing a line.
Also reuses ddmin.py wholesale (ddmin, exhaustive_1_minimize), already
fully generic over any sliceable sequence.

What's NOT reused is render.py: this domain has no rendering-ambiguity
layer at all. All four js_oracles validators consume the parsed schema
and instance trees directly, with no serialization step and no analog to
OKF's style/width profile -- so this module's "render" step is simply
identity. That's a real, worth-stating structural difference between the
two targets (documented in the plan, not a gap here), not something to
paper over with an unnecessary no-op abstraction.
"""

from __future__ import annotations

import copy
from typing import Any

from .ddmin import ddmin, exhaustive_1_minimize
from .operators import (
    drop_field,
    field_paths,
    hoist_field,
    list_paths,
    scalar_paths,
    simplify_list_to_one,
    wrapper_paths,
)


class JsMinimizeResult:
    def __init__(self, schema: Any, instance: Any, oracle_calls: int):
        self.schema = schema
        self.instance = instance
        self.oracle_calls = oracle_calls


class BudgetExceeded(RuntimeError):
    pass


def _get(tree, path):
    node = tree
    for key in path:
        node = node[key]
    return node


def _set(tree, path, value):
    tree = copy.deepcopy(tree)
    node = tree
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return tree


def minimize_schema_instance(
    schema: Any,
    instance: Any,
    oracle,
    max_oracle_calls: int = 20_000,
    verbose: bool = False,
) -> JsMinimizeResult:
    """1-minimize (schema, instance) jointly -- both trees shrunk by the
    same search under one combined {"schema": ..., "instance": ...} tree,
    so a single pass of field-dropping/list-simplifying/scalar-shrinking
    covers both sides -- such that oracle.triggers(schema, instance)
    (js_oracles.ConjunctiveSchemaOracle or equivalent) stays True
    throughout."""
    tree = {"schema": schema, "instance": instance}
    calls = 0

    def triggers(candidate) -> bool:
        nonlocal calls
        calls += 1
        if calls > max_oracle_calls:
            raise BudgetExceeded(f"exceeded {max_oracle_calls} oracle calls without converging")
        return oracle.triggers(candidate["schema"], candidate["instance"])

    assert triggers(tree), "starting (schema, instance) pair must already trigger phi"

    # field_paths/wrapper_paths are genuinely format-agnostic (operators.py),
    # but they have no way to know the top-level "schema"/"instance" keys
    # are load-bearing structure this module imposes, not ordinary content
    # -- dropping or hoisting either one destroys the shape triggers()
    # depends on (found by running this, not anticipated: the very first
    # real run crashed with a KeyError the moment hoist_field collapsed the
    # "schema" wrapper into the top level, because "schema"'s own value
    # happens to be a dict too, indistinguishable from any other hoistable
    # wrapper to operators.py's own generic logic). Excluded here, not in
    # operators.py itself, since this is this module's own imposed
    # structure, not a defect in the reused operators.
    _RESERVED_TOP_LEVEL = {("schema",), ("instance",)}

    changed = True
    while changed:
        changed = False

        for path in field_paths(tree):
            if path in _RESERVED_TOP_LEVEL:
                continue
            candidate = drop_field(tree, path)
            if triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"drop_field{path}: kept")

        for path in wrapper_paths(tree):
            if path in _RESERVED_TOP_LEVEL:
                continue
            candidate = hoist_field(tree, path)
            if candidate is not None and triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"hoist_field{path}: kept")

        for path in list_paths(tree):
            candidate = simplify_list_to_one(tree, path)
            if triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"simplify_list{path}: kept")

        for path in scalar_paths(tree):
            value = _get(tree, path)
            if not isinstance(value, str) or not value:
                continue

            def test(candidate_value: str) -> bool:
                return triggers(_set(tree, path, candidate_value))

            if not test(value):
                continue
            minimized_value = ddmin(value, test)
            minimized_value = exhaustive_1_minimize(minimized_value, test)
            if minimized_value != value:
                tree = _set(tree, path, minimized_value)
                changed = True
                if verbose:
                    print(f"shrink_scalar{path}: {len(value)} -> {len(minimized_value)} chars")

    return JsMinimizeResult(tree["schema"], tree["instance"], calls)

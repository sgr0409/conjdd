"""Render a plain dict/list/scalar tree to TOML text -- the third
target's own render.py, matching the two-level tree+renderer pattern
Section 3's formalization established for OKF's YAML, not JSON Schema's
render-free domain. TOML genuinely needs this: like YAML, its syntax
has real serialization choices (basic vs. literal strings, inline vs.
dotted tables) that could in principle affect where a defect is
reachable, the same lesson Trace D already established once. This
project's real trigger (see docs/research-plan.md's generalization
writeup) doesn't turn out to depend on which choice is made here, but
the renderer still exists separately from the operators, on principle,
matching how the format itself actually works, not how convenient it
would be to skip it.

Deliberately minimal: only the TOML subset this project's own trees
ever produce (nested tables via dotted section headers, arrays of
scalars, string/int/float/bool leaves) -- not a general-purpose TOML
writer.
"""

from __future__ import annotations

from typing import Any


def _format_scalar(value: Any) -> str:
    import datetime
    import math

    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and math.isnan(value):
        return "nan"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        escaped = escaped.replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")
        return f'"{escaped}"'
    # Added for the differential study (benchmarks/differential_study.py),
    # whose trees come from arbitrary conformance-suite documents: dates and
    # times, nested arrays, and tables inside arrays (as inline tables).
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, list):
        return _format_array(value)
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_quote_key(k)} = {_format_scalar(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"unsupported TOML scalar type: {type(value)!r}")


def _format_array(items: list) -> str:
    return "[" + ", ".join(_format_scalar(v) for v in items) + "]"


def _quote_key(key: str) -> str:
    if key and all(c.isalnum() or c in "-_" for c in key):
        return key
    escaped = str(key).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_toml(tree: dict, style: str = "canonical", width: int = 80) -> str:
    """Render tree as TOML text. `style` and `width` are accepted, not
    used -- kept only so this function has the same call signature as
    render.render_frontmatter and can be passed to minimize.minimize's
    `render_fn` parameter unchanged (see docs/research-plan.md's
    generalization writeup for why that parameter exists)."""
    lines: list[str] = []

    def emit_table(node: dict, path: tuple[str, ...]) -> None:
        scalar_keys = []
        table_keys = []
        for key, value in node.items():
            if isinstance(value, dict):
                table_keys.append(key)
            else:
                scalar_keys.append(key)

        if path:
            lines.append("[" + ".".join(_quote_key(k) for k in path) + "]")
        for key in scalar_keys:
            value = node[key]
            if isinstance(value, list):
                rendered = _format_array(value)
            else:
                rendered = _format_scalar(value)
            lines.append(f"{_quote_key(key)} = {rendered}")
        for key in table_keys:
            emit_table(node[key], path + (key,))

    emit_table(tree, ())
    return "\n".join(lines)

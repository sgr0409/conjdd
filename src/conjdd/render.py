"""Render a frontmatter tree (plain dict/list/str) to YAML text at a fixed,
uniform style and width -- matching how the real pipeline actually renders
a whole document under one profile (okf_bench.kev_portability.render_document),
not per-node style choice. Question 1 (fixed-profile minimization, see
docs/research-plan.md Section 3b) fixes style and width externally; this
module owns turning a tree into the text an oracle actually evaluates.
"""

from __future__ import annotations

from typing import Any

import yaml

STYLE_MARKS = {
    "plain": None,
    "single_quoted": "'",
    "double_quoted": '"',
    "literal": "|",
    "folded": ">",
}


class _StyledValue(str):
    """String marker used to change YAML value spelling without changing its value."""


def _style_values(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _style_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_style_values(item) for item in value]
    if isinstance(value, str):
        return _StyledValue(value)
    return value


def _styled_dumper(mark: str | None) -> type[yaml.SafeDumper]:
    class StyledDumper(yaml.SafeDumper):
        pass

    if mark is not None:
        StyledDumper.add_representer(
            _StyledValue,
            lambda dumper, value: dumper.represent_scalar(
                "tag:yaml.org,2002:str", str(value), style=mark
            ),
        )
    return StyledDumper


def render_frontmatter(tree: dict, style: str, width: int = 80) -> str:
    """Render tree as a YAML frontmatter block (no --- delimiters). style is
    one of STYLE_MARKS' keys, applied uniformly, matching the real pipeline.
    """
    mark = STYLE_MARKS[style]
    if mark is None:
        return yaml.safe_dump(
            tree, sort_keys=False, allow_unicode=True, width=width
        ).rstrip()
    dumped = yaml.dump(
        _style_values(tree),
        Dumper=_styled_dumper(mark),
        sort_keys=False,
        allow_unicode=True,
        width=width,
    ).rstrip()
    return dumped

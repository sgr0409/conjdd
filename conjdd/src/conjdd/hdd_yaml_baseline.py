"""Hierarchical Delta Debugging (Misherghi & Su 2006) over YAML's own
syntax tree, as a structure-aware baseline for the OKF target.

picireny, the maintained HDD implementation, needs an ANTLR grammar, and
the ANTLR grammars-v4 collection has none for YAML (indentation-sensitive,
not context-free). So this module implements HDD directly on the node tree
PyYAML's composer builds from the rendered text, keeping HDD's defining
properties:

- reduction acts on the *rendered text*, by deleting the source span of a
  syntax-tree node (a mapping key/value pair or a sequence item);
- HDD's level-by-level schedule: ddmin over all removable nodes at depth
  0, re-parse, then depth 1, and so on; HDD* repeats the whole pass until
  a fixed point;
- scalars are leaves (one YAML scalar is one token), so HDD alone never
  shrinks inside a value. `hdd_then_flat` adds the usual follow-up of a
  character-level ddmin pass over HDD's result.

Candidates that no longer parse are not filtered out: HDD does not
guarantee syntactic validity, and the oracle (whose controls include the
reference parser) rejects them, at the cost of an oracle call, exactly as
it would for picireny.
"""

from __future__ import annotations

import time
from typing import Callable

import yaml

from .ddmin import ddmin


def _line_start(text: str, index: int) -> int:
    return text.rfind("\n", 0, index) + 1


def _line_end_inclusive(text: str, index: int) -> int:
    """Index just past the newline that ends the line containing
    text[index - 1] (the node's last character), or len(text)."""
    if index > 0 and text[index - 1] == "\n":
        return index
    nl = text.find("\n", index)
    return len(text) if nl == -1 else nl + 1


def _units_at_depth(text: str, depth: int) -> list[tuple[int, int]]:
    """Source spans (start, end) of every removable node whose parent
    collection sits at `depth` in the composed tree."""
    root = yaml.compose(text)
    spans: list[tuple[int, int]] = []

    def visit(node, d: int) -> None:
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                if d == depth:
                    spans.append(
                        (_line_start(text, key.start_mark.index),
                         _line_end_inclusive(text, value.end_mark.index))
                    )
                else:
                    visit(value, d + 1)
        elif isinstance(node, yaml.SequenceNode):
            for item in node.value:
                if d == depth:
                    spans.append(
                        (_line_start(text, item.start_mark.index),
                         _line_end_inclusive(text, item.end_mark.index))
                    )
                else:
                    visit(item, d + 1)

    if root is not None:
        visit(root, 0)
    return spans


def _max_depth(text: str) -> int:
    root = yaml.compose(text)

    def depth(node) -> int:
        if isinstance(node, yaml.MappingNode):
            return 1 + max((depth(v) for _, v in node.value), default=0)
        if isinstance(node, yaml.SequenceNode):
            return 1 + max((depth(i) for i in node.value), default=0)
        return 0

    return depth(root) if root is not None else 0


def _without(text: str, spans: list[tuple[int, int]], keep: set[int]) -> str:
    out, cursor = [], 0
    for i, (start, end) in enumerate(spans):
        if i in keep:
            continue
        out.append(text[cursor:start])
        cursor = end
    out.append(text[cursor:])
    return "".join(out).rstrip("\n")


class HDDResult:
    def __init__(self, text: str, oracle_calls: int, elapsed_seconds: float):
        self.text = text
        self.oracle_calls = oracle_calls
        self.elapsed_seconds = elapsed_seconds


def hdd_yaml(text: str, test: Callable[[str], bool]) -> str:
    """HDD* over the YAML node tree. `test(text)` is the interestingness
    predicate; `text` must already be interesting and must parse."""
    changed = True
    while changed:
        changed = False
        depth = 0
        while depth < _max_depth(text):
            spans = _units_at_depth(text, depth)
            if len(spans) > 0:
                indices = list(range(len(spans)))
                current = text  # spans refer to this exact text

                def unit_test(kept) -> bool:
                    return test(_without(current, spans, set(kept)))

                kept = ddmin(indices, unit_test)
                reduced = _without(current, spans, set(kept))
                if reduced != text:
                    text = reduced
                    changed = True
            depth += 1
    return text


def run_hdd(text: str, oracle, flat_post_pass: bool = False) -> HDDResult:
    """Run HDD* (optionally followed by character-level ddmin) against
    `oracle.triggers`, counting every oracle call."""
    calls = 0

    def test(candidate: str) -> bool:
        nonlocal calls
        calls += 1
        return oracle.triggers(candidate)

    start = time.monotonic()
    result = hdd_yaml(text, test)
    if flat_post_pass:
        result = "".join(ddmin(list(result), lambda chars: test("".join(chars))))
    return HDDResult(result, calls, time.monotonic() - start)

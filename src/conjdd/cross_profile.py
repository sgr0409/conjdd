"""Question 2: cross-profile characterization (docs/research-plan.md
Section 3b/9). Runs Question 1 (fixed-profile minimization,
minimize.minimize) independently per style across a full corpus and
reports the true global per-style floor -- not just one hand-picked
document's floor, the way Question 1's own tests do -- and reports
literal/folded as PROVEN unreachable (Section 3a's Trace D) rather than
merely "not found," spot-checked against every genuinely-rendered real
document in the corpus, not just adversarial synthetic content.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from .minimize import BudgetExceeded, minimize
from .render import render_frontmatter

STYLES = ("plain", "single_quoted", "double_quoted", "literal", "folded")

# Trace D (docs/research-plan.md Section 3a): blockScalarIndent tracking
# in the ported checker (yaml_defect) skips every line more-indented than
# the declaring line unconditionally while inside a real |/> block, and
# YAML's own syntax rules guarantee block-scalar body lines are always
# more indented than their declaring line -- so no content shape can ever
# reach the M2 bug under GENUINE literal/folded rendering. "Genuine," not
# "requested": PyYAML can silently downgrade a literal/folded request to
# double_quoted for content with trailing whitespace before a newline
# (Trace B), so this proof applies only to documents that actually render
# with the requested mark. characterize_style checks that directly against
# the rendered text rather than trusting the request.
PROVEN_IMMUNE_STYLES = {"literal", "folded"}

_STYLE_MARK = {"literal": "|", "folded": ">"}


@dataclass
class StyleFloor:
    style: str
    immune: bool
    trigger_documents: int
    floor_chars: int | None = None
    source_cve: str | None = None
    rendered: str | None = None
    oracle_calls: int = 0
    # literal/folded only -- how many real documents actually rendered
    # with the requested mark vs silently downgraded (Trace B), and how
    # many of the downgraded ones trigger (the genuine ones never do, by
    # the proof above -- checked, not assumed; see the AssertionError in
    # characterize_style if that were ever to stop being true).
    genuine_renders: int | None = None
    downgraded_renders: int | None = None
    downgraded_triggers: int | None = None


def _actual_leading_mark(rendered: str, field: str) -> str | None:
    """First non-whitespace character of `field`'s own rendered value, or
    None for a plain/absent value. Used to detect PyYAML's silent
    literal/folded -> double_quoted downgrade (Trace B) from the actual
    rendered text, not from what style was requested."""
    m = re.search(rf"^\s*{re.escape(field)}:\s*(\S)?", rendered, re.M)
    return m.group(1) if m and m.group(1) else None


def _characterize_immune_style(
    style: str,
    records: Iterable[Any],
    tree_of: Callable[[Any], dict],
    oracle,
    width: int,
    field: str,
) -> StyleFloor:
    genuine = downgraded = downgraded_triggers = genuine_triggers = 0
    mark = _STYLE_MARK[style]
    for record in records:
        tree = tree_of(record)
        rendered = render_frontmatter(tree, style, width)
        triggered = oracle.triggers(rendered, tree=tree)
        if _actual_leading_mark(rendered, field) == mark:
            genuine += 1
            genuine_triggers += int(triggered)
        else:
            downgraded += 1
            downgraded_triggers += int(triggered)

    if genuine_triggers:
        raise AssertionError(
            f"{style}: Trace D's immunity proof was violated -- "
            f"{genuine_triggers} genuinely-rendered real document(s) triggered. "
            "This means the proof (or the checker port it's based on) needs "
            "revisiting, not that this is a search gap to search harder past."
        )

    return StyleFloor(
        style=style,
        immune=True,
        trigger_documents=downgraded_triggers,
        genuine_renders=genuine,
        downgraded_renders=downgraded,
        downgraded_triggers=downgraded_triggers,
    )


def characterize_style(
    style: str,
    records: Iterable[Any],
    tree_of: Callable[[Any], dict],
    oracle,
    width: int = 80,
    field: str = "notes",
    max_oracle_calls: int = 20_000,
) -> StyleFloor:
    """Run Question 1 independently across every record that triggers
    under this (style, width) profile, report the TRUE global minimum --
    not one hand-picked starting document's floor, which is all Question
    1's own tests establish. `tree_of(record)` builds the tree
    (okf_bench.kev_portability.frontmatter, reused not reimplemented,
    injected here so this module carries no direct KEV-corpus dependency
    of its own)."""
    if style in PROVEN_IMMUNE_STYLES:
        return _characterize_immune_style(style, records, tree_of, oracle, width, field)

    best = None
    best_cve = None
    best_rendered = None
    n_triggers = 0
    total_calls = 0
    for record in records:
        tree = tree_of(record)
        rendered = render_frontmatter(tree, style, width)
        if not oracle.triggers(rendered, tree=tree):
            continue
        n_triggers += 1
        try:
            result = minimize(tree, style, width, oracle, max_oracle_calls=max_oracle_calls)
        except BudgetExceeded:
            continue
        total_calls += result.oracle_calls
        final = result.rendered(style, width)
        if best is None or len(final) < best:
            best = len(final)
            best_cve = record.get("cveID")
            best_rendered = final

    return StyleFloor(
        style=style,
        immune=False,
        trigger_documents=n_triggers,
        floor_chars=best,
        source_cve=best_cve,
        rendered=best_rendered,
        oracle_calls=total_calls,
    )


def characterize(
    records: Iterable[Any],
    tree_of: Callable[[Any], dict],
    oracle,
    styles: Iterable[str] = STYLES,
    width: int = 80,
    field: str = "notes",
    max_oracle_calls: int = 20_000,
) -> dict[str, StyleFloor]:
    """The full Question 2 sweep: characterize_style for every style,
    reporting the global minimum across styles that admit a trigger at
    all, and PROVEN unreachability (not empirical absence) for the rest."""
    records = list(records)
    return {
        style: characterize_style(style, records, tree_of, oracle, width, field, max_oracle_calls)
        for style in styles
    }

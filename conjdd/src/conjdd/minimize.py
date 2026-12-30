"""Question 1: fixed-profile minimization (docs/research-plan.md Section 3b/4).
Style and width are fixed externally to whatever profile actually produced
the observed failure; this module shrinks tree content under that fixed
profile until 1-minimal.
"""

from __future__ import annotations

from typing import Callable

from .ddmin import ddmin, exhaustive_1_minimize
from .operators import (
    drop_field,
    field_paths,
    hoist_field,
    list_paths,
    scalar_paths,
    simplify_list_to_one,
    strip_trailing_whitespace,
    wrapper_paths,
)
from .render import render_frontmatter

# Styles where embedding a literal '\n' folds into a real physical line
# break at every width (confirmed, docs/research-plan.md Trace D). Content
# shrinking is seeded with explicit breaks for these. double_quoted never
# folds an embedded '\n' at any width -- no seeding is possible there; only
# natural width-driven auto-wrap is available, matching Trace B's much
# larger floor for that style.
#
# "plain" belongs here too (added during Question 2's cross-profile sweep,
# docs/research-plan.md Section 9): render_frontmatter's "plain" style
# doesn't force a representer style at all (STYLE_MARKS["plain"] is None),
# so PyYAML's own automatic style selection runs -- and whenever a scalar's
# content actually needs an embedded '\n', PyYAML can't represent that as
# a genuine unquoted plain scalar and silently emits single-quoted style
# instead, at every width tested (confirmed directly, same methodology as
# Trace D). So for any document that needs multi-line folding to reach
# this bug at all, "plain" and "single_quoted" render identically -- plain
# isn't a distinct cheap-vs-expensive regime, it collapses into
# single_quoted's regime by construction of PyYAML's own style-selection
# logic. Leaving "plain" out of this set (the first version of this sweep
# did) silently starved it of reflow seeding and produced an inflated,
# artifactual floor close to double_quoted's -- not a genuine
# style-inherent limitation, just an unseeded search missing the same
# free move single_quoted already had.
CHEAP_REFLOW_STYLES = {"plain", "single_quoted", "literal", "folded"}


def _seed_reflow(value: str, width: int) -> str:
    """Bake a plausible natural line-wrap into explicit '\\n' characters, so
    ddmin's character-level shrinking can discover and preserve break
    placement (ddmin only ever removes characters; it can never introduce
    structure that wasn't already present in the starting sequence).

    Uses textwrap rather than round-tripping through PyYAML's own rendered
    output: an earlier version re-parsed render_frontmatter's text and
    accidentally captured the style's literal quote-delimiter characters as
    content, growing the value a few characters every call -- since the
    caller only invokes this once per value (see the "\\n" not in value
    guard in minimize()), exact fidelity to PyYAML's own wrap algorithm
    isn't required, just a plausible starting set of break points for ddmin
    to keep or discard."""
    import textwrap

    wrapped = textwrap.wrap(value, width=max(10, width - 4)) or [value]
    return "\n".join(wrapped)


class MinimizeResult:
    def __init__(self, tree, oracle_calls: int, render_fn=None):
        self.tree = tree
        self.oracle_calls = oracle_calls
        self._render_fn = render_fn or render_frontmatter

    def rendered(self, style: str, width: int) -> str:
        return self._render_fn(self.tree, style, width)


class BudgetExceeded(RuntimeError):
    pass


def _default_shrink(value, test):
    minimized = ddmin(value, test)
    # ddmin's grid-aligned chunking can strand a removable window that
    # doesn't line up with any granularity it tries (verified real case,
    # docs/research-plan.md Section 9); a cheap exhaustive sweep on the
    # now-small result catches what ddmin's specific partition strategy
    # misses.
    return exhaustive_1_minimize(minimized, test)


def minimize(
    tree: dict,
    style: str,
    width: int,
    oracle,
    verbose: bool = False,
    max_oracle_calls: int = 20_000,
    shrink_strategy: Callable[[str, Callable[[str], bool]], str] | None = None,
    render_fn: Callable[[dict, str, int], str] | None = None,
    shrink_numbers: bool = False,
) -> MinimizeResult:
    """1-minimize tree under a fixed (style, width) profile such that
    oracle.triggers(render_fn(tree, style, width)) stays True throughout,
    per Question 1 in docs/research-plan.md Section 3b.

    max_oracle_calls is a defensive cap, not a tuned budget: a genuine
    non-terminating oscillation should raise BudgetExceeded loudly rather
    than hang silently (this caught a real bug once already -- see git
    history).

    shrink_strategy is pluggable (default: ddmin + exhaustive_1_minimize)
    purely so the Section 5 efficiency baseline
    (docs/research-plan.md, benchmarks/efficiency.py) can swap in
    ddmin.naive_1_minimize and get a genuinely apples-to-apples
    comparison -- identical field-dropping, hoisting, list-simplifying,
    whitespace-stripping, and reflow-seeding, differing only in the one
    piece being measured.

    render_fn is pluggable too (default: render.render_frontmatter),
    added for the Section 5 TOML generalization target
    (toml_render.render_toml): this entire search loop -- not just the
    generic operators and ddmin core JSON Schema's generalization
    already reused -- turns out to need nothing format-specific beyond
    "a function from (tree, style, width) to text," so it's exposed as a
    parameter rather than duplicated into a second search-loop module
    the way js_minimize.py had to be (that domain has two correlated
    trees, schema and instance, not one; this one doesn't)."""
    shrink_strategy = shrink_strategy or _default_shrink
    render_fn = render_fn or render_frontmatter
    calls = 0

    def triggers(candidate_tree) -> bool:
        nonlocal calls
        calls += 1
        if calls > max_oracle_calls:
            raise BudgetExceeded(f"exceeded {max_oracle_calls} oracle calls without converging")
        # tree is passed alongside the rendered text for oracles that need
        # to compare a consumer's parsed-back mapping against what was
        # actually intended (exact transport, Section 2 shape 2) -- not
        # just check accept/reject on the text alone. Existing oracles
        # accept and ignore it.
        return oracle.triggers(render_fn(candidate_tree, style, width), tree=candidate_tree)

    assert triggers(tree), "starting tree must already trigger phi"

    changed = True
    while changed:
        changed = False

        # 1. Drop optional fields greedily, deepest paths first so we don't
        # invalidate a parent path we're about to also try.
        for path in field_paths(tree):
            candidate = drop_field(tree, path)
            if triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"drop_field{path}: kept, {len(str(tree))} chars")

        # 1b. Hoist wrapper dicts once dropping has emptied them down to
        # nothing worth keeping the wrapper for -- closes the gap drop_field
        # alone can't (it can empty a wrapper out, never eliminate the
        # wrapper level itself). See operators.hoist_field's docstring.
        for path in wrapper_paths(tree):
            candidate = hoist_field(tree, path)
            if candidate is not None and triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"hoist_field{path}: kept, {len(str(tree))} chars")

        # 2. Simplify lists to length 1.
        for path in list_paths(tree):
            candidate = simplify_list_to_one(tree, path)
            if triggers(candidate):
                tree = candidate
                changed = True
                if verbose:
                    print(f"simplify_list{path}: kept")

        # 3. Strip trailing whitespace (Trace B's root cause -- also just a
        # legitimate content shrink in its own right).
        for path in scalar_paths(tree):
            candidate = strip_trailing_whitespace(tree, path)
            if candidate is not None and triggers(candidate):
                tree = candidate
                changed = True

        # 4. Shrink scalar content, seeding explicit reflow first where the
        # style makes that cheap (Trace D).
        for path in scalar_paths(tree):
            node = tree
            for key in path:
                node = node[key]
            value = node

            if style in CHEAP_REFLOW_STYLES and "\n" not in value:
                seeded = _seed_reflow(value, width)
                if seeded != value:
                    seeded_tree = _set_at(tree, path, seeded)
                    if triggers(seeded_tree):
                        tree = seeded_tree
                        value = seeded
                        changed = True

            def test(candidate_value: str) -> bool:
                return triggers(_set_at(tree, path, candidate_value))

            if not value or not test(value):
                continue
            minimized_value = shrink_strategy(value, test)
            if minimized_value != value:
                tree = _set_at(tree, path, minimized_value)
                changed = True
                if verbose:
                    print(f"shrink_scalar{path}: {len(value)} -> {len(minimized_value)} chars")

        # 5. Optionally shrink numeric scalars too: ddmin over the characters
        # of the number's repr, keeping only candidates that still parse as
        # a number of the same type. Off by default so every earlier pinned
        # result is unchanged; the differential study
        # (benchmarks/differential_study.py) turns it on, since several
        # disagreements there are about number ranges.
        if shrink_numbers:
            for path in _number_paths(tree):
                node = tree
                for key in path:
                    node = node[key]
                kind = type(node)

                def num_test(chars, path=path, kind=kind) -> bool:
                    parsed = _parse_number("".join(chars), kind)
                    return parsed is not None and triggers(_set_at(tree, path, parsed))

                digits = list(repr(node))
                if len(digits) < 2 or not num_test(digits):
                    continue
                value = _parse_number("".join(ddmin(digits, num_test)), kind)
                # compare by repr: NaN != NaN would otherwise loop forever
                if value is not None and repr(value) != repr(node):
                    tree = _set_at(tree, path, value)
                    changed = True

    return MinimizeResult(tree, calls, render_fn=render_fn)


def _number_paths(tree, prefix=()) -> list:
    out = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            out += _number_paths(value, prefix + (key,))
    elif isinstance(tree, list):
        for i, value in enumerate(tree):
            out += _number_paths(value, prefix + (i,))
    elif isinstance(tree, (int, float)) and not isinstance(tree, bool) and prefix:
        out.append(prefix)
    return out


def _parse_number(text: str, kind):
    try:
        value = kind(text)
    except (ValueError, OverflowError):
        return None
    return value if type(value) is kind else None


def _set_at(tree, path, value):
    import copy

    tree = copy.deepcopy(tree)
    node = tree
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return tree

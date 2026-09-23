"""The literal operationalization of the objection named directly in
conjdd-paper's manuscript.tex (Introduction and Related Work): "isn't this
just ddmin handed a compound boolean test function?" This module hands the
oracle's own rendered-text predicate straight to unmodified character-level
ddmin -- no tree, no field-drop/hoist/simplify operators, no renderer, no
notion of structure or serialization style at all. It reuses ddmin.ddmin
completely unmodified, the same function minimize.py's own default shrink
strategy calls per-scalar, here applied once to the entire rendered
document instead.

Not a strawman: this is exactly what a reviewer proposing "wrap the
conjunction into one boolean and you're done" would build, and exactly the
construction the paper's Introduction argues is insufficient.
benchmarks/representational_ablation.py runs it against the same real
starting documents and the same real oracles as this project's own
headline results, so the comparison is apples-to-apples -- identical
oracle, identical starting document, differing only in whether reduction
is representation-aware.
"""

from __future__ import annotations

import time

from .ddmin import ddmin


class NaiveFlatResult:
    def __init__(self, text: str, oracle_calls: int, converged: bool, elapsed_seconds: float):
        self.text = text
        self.oracle_calls = oracle_calls
        # False means the call budget was exhausted before ddmin's own
        # grid search reached a fixed point -- the search did not
        # converge, and `text` is an arbitrary in-progress snapshot, not a
        # claimed 1-minimal result. True means ddmin's own termination
        # condition fired for real, inside budget.
        self.converged = converged
        self.elapsed_seconds = elapsed_seconds


def naive_flat_minimize(text: str, oracle, max_oracle_calls: int = 20_000) -> NaiveFlatResult:
    """Character-level ddmin directly over the already-rendered document
    text, testing each candidate with oracle.triggers(candidate) -- the
    exact same oracle and the exact same triggers() predicate this
    project's actual tree-based minimize() uses, just with no
    representational awareness at all feeding it.

    Once the call budget is spent, remaining oracle queries inside this
    ddmin run are answered False without touching the real oracle (no
    further subprocess cost), so ddmin's own doubling termination logic
    still runs to completion quickly rather than hanging; `converged` is
    False in that case, signaling the returned text is not a claimed
    result, just where the budget ran out.
    """
    calls = 0
    budget_exhausted = False
    start = time.monotonic()

    def test(chars) -> bool:
        nonlocal calls, budget_exhausted
        if budget_exhausted:
            return False
        calls += 1
        if calls > max_oracle_calls:
            budget_exhausted = True
            return False
        return oracle.triggers("".join(chars))

    result_chars = ddmin(list(text), test)
    elapsed = time.monotonic() - start
    return NaiveFlatResult("".join(result_chars), calls, not budget_exhausted, elapsed)

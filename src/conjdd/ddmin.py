"""Classic ddmin (Zeller & Hildebrandt 2002), applied generically to any
sliceable sequence. test(seq) -> bool, True means seq is still "interesting"
(here: the tree it came from still triggers phi). Unmodified from the
textbook algorithm -- the project's actual contribution is what's fed into
it (a reflow-seeded character sequence, not raw bytes; see operators.py and
minimize.py), not this function.
"""

from __future__ import annotations

from math import ceil
from typing import Callable, Sequence, TypeVar

T = TypeVar("T")


def ddmin(seq: Sequence[T], test: Callable[[Sequence[T]], bool]) -> Sequence[T]:
    assert test(seq), "ddmin requires the starting sequence to already be interesting"
    n = 2
    while len(seq) >= 2:
        chunk_size = ceil(len(seq) / n)
        chunks = [seq[i : i + chunk_size] for i in range(0, len(seq), chunk_size)]
        reduced = False
        for i in range(len(chunks)):
            complement = seq[: i * chunk_size] + seq[(i + 1) * chunk_size :]
            if complement and test(complement):
                seq = complement
                n = max(n - 1, 2)
                reduced = True
                break
        if not reduced:
            if n >= len(seq):
                break
            n = min(n * 2, len(seq))
    return seq


def exhaustive_1_minimize(
    seq: Sequence[T], test: Callable[[Sequence[T]], bool], max_window: int = 4
) -> Sequence[T]:
    """Post-process ddmin's result to catch what its grid-aligned chunking
    can miss: ddmin only tries evenly-spaced chunk removals at each
    granularity, so it can get stuck at a local minimum when the one
    removable substring doesn't happen to align with any grid boundary it
    tries -- a real, verified case on real data (docs/research-plan.md
    Section 9): removing a scalar's trailing " -" together works, but
    removing the space alone (breaks the colon-space false-key pattern) or
    the dash alone (hits the same trailing-space-before-newline emitter
    trap as Trace A's trap) don't, and neither 1-char position lines up
    with a 2-char ddmin grid chunk at any granularity it tries.

    Bounded to small windows (max_window), not the full remaining length:
    ddmin's own grid search already handles large reductions efficiently:
    it's specifically small, few-character windows that fall through the
    cracks between granularities, and an unbounded exhaustive sweep is
    O(len(seq)^2) per pass -- fine for single-quoted's small post-ddmin
    floor, prohibitively slow for double-quoted's much larger one (Trace D)
    without buying back anything ddmin didn't already find at that scale.
    """
    assert test(seq)
    changed = True
    while changed and len(seq) >= 1:
        changed = False
        for length in range(1, min(max_window, len(seq)) + 1):
            for start in range(0, len(seq) - length + 1):
                candidate = seq[:start] + seq[start + length :]
                if candidate and test(candidate):
                    seq = candidate
                    changed = True
                    break
            if changed:
                break
    return seq


def naive_1_minimize(seq: Sequence[T], test: Callable[[Sequence[T]], bool]) -> Sequence[T]:
    """The brute-force baseline ddmin itself was originally compared
    against (Zeller & Hildebrandt 2002): try removing one element at a
    time, left to right, keep the removal whenever the result is still
    interesting, and repeat left-to-right passes until a full pass
    removes nothing. No partitioning, no grid, no granularity schedule --
    exactly what someone would write without knowing ddmin exists.
    O(len(seq)) oracle calls per pass rather than ddmin's O(log(len(seq)))
    per pass; used here (docs/research-plan.md Section 5) purely as the
    efficiency baseline this project's own ddmin+exhaustive_1_minimize
    pipeline is measured against, not as part of the actual algorithm."""
    assert test(seq)
    changed = True
    while changed and len(seq) >= 1:
        changed = False
        i = 0
        while i < len(seq):
            candidate = seq[:i] + seq[i + 1 :]
            if candidate and test(candidate):
                seq = candidate
                changed = True
            else:
                i += 1
    return seq

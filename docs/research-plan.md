# Research Plan: Conjunctive Delta-Debugging for Multi-Consumer Format Portability

**Status:** Planning draft, not started. Separate paper from OKF-Bench; reuses its corpus and consumers as an evaluation testbed only, not as shared contribution.

## 1. The problem, motivated by something that already happened

While preparing the OKF-Bench submission, a real interoperability bug was found in an independent OKF validator (Node `okf-conformance`): it rejects valid, wrapped multi-line YAML scalars whenever a continuation line happens to contain a colon. Finding the *minimal* reproducer — the smallest input that still triggers the bug — was done by hand: read the validator's source, trace the logic, construct a 3-line example, verify it against all four consumers.

That manual process is exactly what delta-debugging (Zeller & Hildebrandt, 2002) automates for crashing test cases: given a large failing input, shrink it to a 1-minimal example that still fails. The core idea here is to automate the same thing for *this* problem shape — except the "failing" predicate isn't a single pass/fail oracle, it's a **conjunction across independently implemented consumers** (does it still get rejected by consumer X, while consumers Y and Z still accept it, and does exact transport / decision preservation still hold or still break, depending on which property we're isolating). Classic delta-debugging assumes one boolean oracle. This doesn't.

## 2. What's actually novel here (say this early, and mean it)

Delta-debugging, test-case reduction, and property-based shrinking (QuickCheck-style) are all established prior art — none of them are being claimed as new. What's not already solved: minimizing a counterexample against a **set of independently implemented oracles with a conjunctive or mixed acceptance structure**, where the "interesting" predicate can be any of several things depending on what's being isolated:
- minimal document rejected by consumer A but accepted by B and C (isolates an implementation-specific bug — this is the KEV case),
- minimal document accepted by all consumers but where exact transport fails for one of them (isolates a silent data-loss bug, not a rejection),
- minimal document where decision preservation fails despite exact transport holding (isolates an application-semantics bug, not a parsing bug).

These are three different minimization targets over the same search space, and nothing in the standard delta-debugging literature addresses picking the right one or handling multiple simultaneous oracles cleanly. That's the actual contribution: not "we ran ddmin on YAML," but "here's how counterexample minimization has to change when the failure you're isolating is defined by disagreement or partial preservation across several independent implementations, not one crash."

## 3. Formalization (first pass, needs work)

Reuse OKF-Bench's own definitions where they apply:
- Corpus $Z$, consumer set $J$, per-consumer acceptance $A_j$, exact transport $X_{c,k,j}$, decision preservation — all already formalized in the OKF-Bench paper (Eqs. 9–12). This new paper should cite that formalization rather than redefine it, and extend it with a **minimization operator**.
- Given a document $d$ and a target predicate $\phi(d)$ (one of the three shapes above, or a general boolean combination), find $d' \sqsubseteq d$ (a "smaller" document under some order — see open question below) such that $\phi(d')$ still holds and no proper sub-reduction of $d'$ also satisfies $\phi$ (1-minimality, in ddmin's sense).
- The open, unresolved design question: what does "$\sqsubseteq$" (smaller) mean for a structured YAML+Markdown document? Classic ddmin operates on a flat sequence (chars, lines, tokens) and removes contiguous chunks. Removing arbitrary lines from YAML frontmatter usually produces invalid YAML, not a smaller *valid* variant — so the reduction operators need to be **structure-aware** (e.g., operating over the parsed YAML tree: drop an optional key, shorten a string value, change wrap width, flip quote style) rather than naive line deletion. This is the first real design decision and probably the crux of the algorithm.

## 4. Candidate algorithm sketch

Not committing to this yet, but the shape that seems right:
1. Parse the input into a structured representation (YAML tree over frontmatter, not raw text).
2. Define a set of structure-aware reduction operators, each independently value-preserving in OKF-Bench's sense (e.g., "reduce wrap width," "drop optional key," "simplify a list to a single element," "flip quote style") — this set is itself worth enumerating carefully, since it defines the whole search space.
3. Run a ddmin-style partition-and-test search over *sequences of operator applications* rather than over raw byte ranges, querying the oracle set $J$ after each candidate reduction.
4. Terminate at 1-minimality with respect to the operator set (no single remaining operator application preserves $\phi$).
5. Report the minimal document plus the *sequence of oracle results* that got there — this trace is itself useful output (it's effectively an automatically-derived explanation, not just a minimized example).

Complexity and termination need a real argument once the operator set is fixed — ddmin's own worst-case bound is well known, but the structure-aware operator set changes the analysis.

## 5. Evaluation plan

Reuse OKF-Bench's already-built, already-verified testbed as data, not as shared contribution:
- **Known-answer test:** run the algorithm on the real KEV documents that trigger the Node validator bug. Success criterion: does it converge to (a) the same 3-line minimal reproducer found by hand, or (b) something smaller / equally valid but different? This is the sanity check before anything else matters.
- **Efficiency vs. brute force:** OKF-Bench's envelope experiment (Table 4) hand-picked 11 serialization conditions and checked all of them against 398 documents. Compare: how many oracle queries does the search algorithm need to reach the same boundary characterization, versus the $11 \times 398 \times 3$ validator calls the brute-force sweep used?
- **Coverage:** does the algorithm find boundary cases the 11 hand-picked conditions missed (e.g., an exact width threshold rather than the 7 discrete widths tested, or an interaction between wrap width and key order that wasn't tested at all)?
- **Generalization:** apply it to at least one *other* format/consumer pair, not just OKF, to support the claim that the algorithm — not just the OKF-Bench bug — is the contribution. Candidate: JSON Schema validators (multiple independent implementations exist, e.g. via the JSON Schema Test Suite ecosystem), or a second OKF corpus. This is the one piece of new evaluation work beyond what already exists; don't skip it, since without it, a reviewer can reasonably say "this is just OKF-Bench's bug, packaged differently."

## 6. Related work to actually read before writing (not yet done)

- Zeller & Hildebrandt, "Simplifying and Isolating Failure-Inducing Input" (ddmin), 2002 — the primary prior art to differentiate from.
- Property-based testing shrinkers (QuickCheck, Hypothesis) — a different but related minimization tradition, worth contrasting.
- Möller et al.'s cross-language JSON differential testing (already cited in OKF-Bench) — closest existing multi-implementation testing work; check explicitly whether they do any minimization or just report raw discrepancies (last checked, it was raw discrepancy reporting, no minimization — verify this claim doesn't go stale).
- Any structure-aware / grammar-based test-case reduction work (e.g., Perses, Hierarchical Delta Debugging over ASTs) — likely the closest prior art to the "structure-aware operators" idea in Section 4, and probably the biggest risk to the novelty claim if something there already generalizes to conjunctive oracles.

## 7. Target venue (open question, not decided)

This is a testing-methodology contribution, not an evaluation-methodology one — it likely fits a different venue than OKF-Bench. Candidates to consider once there's a working algorithm and results: ISSTA, ASE, ICST (conferences); TSE, EMSE, or Software: Practice and Experience (journals, matching the reputable-but-not-top-tier profile discussed for OKF-Bench). Decide after there's something to show, not before.

## 8. Explicit non-goals / scope boundaries

- Not claiming delta-debugging, property-based shrinking, or differential testing as new.
- Not reusing OKF-Bench's KEV replay results as this paper's own evidence — they're a testbed the algorithm is evaluated against, cited as OKF-Bench's own prior work if this paper is written after OKF-Bench is published.
- Not starting implementation until Sections 3–4 (the structure-aware reduction operator set, specifically) are actually worked out on paper — that's the part most likely to reveal the idea doesn't hold together, and it's cheap to find that out before writing code.

## 9. Immediate next step, when this is picked back up

Work out Section 3's open question first (what "$\sqsubseteq$" means for a structured document, and the reduction operator set) with a handful of concrete worked examples — including the KEV wrapped-scalar bug and at least one other real trigger from the KEV corpus — before writing any algorithm code. If the operator set can't be made to work cleanly on 2–3 real examples by hand, that's a sign the formalization needs to change before implementation starts.

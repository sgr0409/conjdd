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
- Given a document $d$ and a target predicate $\phi(d)$ (one of the three shapes above, or a general boolean combination), find $d' \sqsubseteq d$ (a "smaller" document under some order — see below) such that $\phi(d')$ still holds and no proper sub-reduction of $d'$ also satisfies $\phi$ (1-minimality, in ddmin's sense).
- What does "$\sqsubseteq$" (smaller) mean for a structured YAML+Markdown document? Classic ddmin operates on a flat sequence (chars, lines, tokens) and removes contiguous chunks. Removing arbitrary lines from YAML frontmatter usually produces invalid YAML, not a smaller *valid* variant — so the reduction operators need to be **structure-aware** (e.g., operating over the parsed YAML tree: drop an optional key, shorten a string value, change wrap width, flip quote style) rather than naive line deletion.

**Resolved (2026-09-21), from two worked traces against the real validator source and real KEV data — see Section 3a:** $\phi$ must be defined over the *rendered* frontmatter's line structure (a sequence of `(indent, looks-like-a-key, looks-like-an-item)` per physical line), not over the document's abstract tree or its requested serialization style. Requested style and actually-rendered style diverge (PyYAML silently downgrades `literal` to `double_quoted` when source content has trailing whitespace — confirmed on a real KEV record, not hypothesized), and the two real trigger mechanisms found are the same tree-level defect surfacing through different rendered line structures. This settles the representation question: $\sqsubseteq$ needs a **two-level model** — a structured tree (mapping/sequence/scalar nodes, each carrying a value and a style annotation) plus a rendering function to text, with reduction operators acting on the tree but $\phi$ always evaluated on the rendered output.

### 3a. Two worked traces (2026-09-21)

Done against the actual `okf-conformance` validator logic (`yamlDefect` in `okf-validate.mjs`, ported line-for-line to Python and checked against the known hand-found reproducer before trusting it on new cases) and real CISA KEV records, not hypothetical examples. Full session transcript has the exact commands; this records the findings.

**Root defect, confirmed from source:** the checker tracks "inside a `\|`/`>` block scalar" explicitly (`blockScalarIndent`) but has no equivalent state for "inside an open single- or double-quoted multi-line scalar." A continuation line matching `word: rest` gets misread as a new mapping key, which raises `lastStructIndent` to that continuation's own indent — so the *next* same-indent continuation then fails the "must be more indented than the last key" fallback check. Confirmed empirically: a colon *not* followed by whitespace or end-of-line never triggers this (`"a\nb:c\nd"` is safe; `"a\nb: c\nd"` and `"a\nb:\nd"` both trigger) — matches the validator's own key regex exactly.

**Trace A — single-quoted, `CVE-2008-4128`, `single_quoted_width_80`.** Starting point: 42 frontmatter lines, 27 fields, confirmed triggering (defect isolated to the `notes` field, an "; BOD 26-04: ..." continuation).
- `drop-optional-field`, applied greedily (keep only `notes`, drop the other 26 fields including the `x_cisa_kev` wrapper): **42 lines → 4 lines**, still triggers.
- `reflow-scalar` (direct newline placement, not width-driven auto-wrap) + `shrink-scalar-content`, searched down by hand to a floor:
  ```yaml
  n: '

    b:

    '
  ```
  **15 characters, 5 lines.** Smaller and structurally different from the hand-found reproducer (~140 chars, 6 lines) — confirms Section 5's evaluation outcome (b) is real, not just plausible.
- **A trap, found by running it, not predicted:** shrinking the trailing content to fully empty (value `"a\nb: \nc"`, i.e. a trailing space landing immediately before a newline) does not fail gracefully — PyYAML's emitter silently switches from multi-line folded single-quoted rendering to a **single physical line, backslash-escaped double-quoted string** (`"a\nb: \nc"` on one line). A single physical line has zero continuation lines, so the bug becomes structurally unreachable. This is not a boundary effect on $\phi$; it's a discontinuous jump in which *rendering path* the emitter takes, outside the minimizer's direct control. Confirms the risk flagged before tracing: `shrink-scalar-content` and the renderer's own style decisions are not independent.

**Trace B — double-quoted, from `CVE-2023-4911`'s real trigger (found by sweeping all 398 envelope documents under `literal_width_80` with the ported checker: exactly 4 failures, matching OKF-Bench's own reported count).** Root cause of *why* a `literal`-style request produced a double-quoted rendering: the real `notes` field in CISA's data has trailing whitespace, and PyYAML's block-scalar analysis refuses literal style for that (confirmed by testing the exact source string against a minimal literal-style dumper in isolation).
- The same false-key-then-continuation shape triggers under double-quoted style too — confirms $\phi$ really is style-agnostic at the mechanism level.
- But minimizing it hits a wall single-quoted didn't: double-quoted style does **not** fold an embedded `\n` into a real line break (it escapes it inline on one physical line instead — `"\nb:\n"` stayed one line and did not trigger). Physical breaks only appear via width-driven word-wrap, so reaching the trigger shape requires enough real word content to exceed `width=80` before *and* after the false key. Binary search over filler length found a floor of **173 characters, 3 lines** — roughly 11x larger than the single-quoted floor for the logically identical trigger.

### 3b. What the traces settle, and what they open up

Settled: the tree+renderer representation for $\sqsubseteq$ (3, above); that $\phi$ is style-agnostic at the mechanism level; that the operator set from Section 4 (as revised below) is expressive enough to reach a smaller-than-hand-found minimum on a real example.

Opened, not yet resolved: **minimal size is not a property of $(d, \phi)$ alone — it's entangled with which serialization style the search is minimizing within**, because styles have different "folding economies" (15 chars single-quoted vs. 173 chars double-quoted for the same logical trigger, on real data). Consequences for Section 4:
- `flip-quote-style` is not a peer of the other operators. Applying it *before* content-shrinking can open a dramatically smaller achievable floor than shrinking first and flipping later — search *order*, not just the operator set, materially affects the result.
- Unresolved: should 1-minimality be defined globally (try every style, report the global smallest), or per-style (styles aren't reachable from each other by monotonic shrinking, only by a lateral jump, so maybe they shouldn't be compared as if they were))? This needs a decision before Section 4's algorithm sketch can be made precise, and it's a legitimate methodological question worth stating explicitly in the eventual paper, not just an implementation detail to paper over.

## 4. Candidate algorithm sketch

Revised operator set, grounded in Section 3a rather than speculated:

1. `drop-optional-field(key)` — remove a non-required mapping key. Confirmed to do most of the work in Trace A (42 → 4 lines alone).
2. `simplify-list-to-one(node)` — as originally sketched, not yet exercised on a real example.
3. `shrink-scalar-content(node, target)` — must be trigger-aware, not naive truncation: the bug depends on *which characters* land at a continuation boundary, and (per the Trace A trap) shrinking into certain content shapes can silently flip the emitter to a different, non-triggering rendering path. Needs an explicit guard against that phase change, not just a length target.
4. `reflow-scalar(node, breakpoints)` — generalizes "reduce wrap width" to placing a break at a *specific* position rather than only searching uniform widths (7 discrete widths in OKF-Bench's own envelope sweep). Behaves very differently by style: near-free for single-quoted (embeds a real `\n` directly), requires enough real content to force width-driven word-wrap for double-quoted (no equivalent cheap move).
5. `flip-quote-style(node, style)` — as planned, but now known to be the highest-leverage, order-sensitive operator (Section 3b), not an equal peer of 1–4.
6. `strip-trailing-whitespace(node)` — needed if the algorithm should control whether a `literal` request actually renders as literal, or silently downgrades (Trace B's root cause).

Search shape (unchanged from the original sketch, still not committed):
1. Parse the input into the tree representation (3, above), not raw text.
2. Run a ddmin-style partition-and-test search over *sequences of operator applications*, querying the oracle set $J$ after each candidate reduction, evaluating $\phi$ on the *rendered* output.
3. Terminate at 1-minimality with respect to the operator set (no single remaining operator application preserves $\phi$) — modulo the per-style-vs-global question in 3b, which changes what "terminate" means.
4. Report the minimal document plus the *sequence of oracle results* that got there.

Complexity and termination still need a real argument once 3b is resolved — ddmin's own worst-case bound is well known, but a style-flip operator that can discontinuously change the reachable minimum doesn't fit that analysis cleanly and needs its own treatment.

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

~~Work out Section 3's open question first... with a handful of concrete worked examples — including the KEV wrapped-scalar bug and at least one other real trigger from the KEV corpus...~~ **Done (2026-09-21) — see Section 3a.** The operator set held together on both real examples; the representation question ($\sqsubseteq$ over a tree+renderer model) is resolved. It did not reveal the idea doesn't hold together, but it did reveal a real, unresolved methodological question (3b) that the original plan didn't anticipate.

Actual next step now: resolve 3b (per-style vs. global 1-minimality) before writing the search loop, since it changes what the algorithm's termination condition even means. Candidate way to make progress: trace a *third* real example — ideally one where `flip-quote-style` alone (no content shrinking) is what makes the difference between triggering and not — to see whether a global-smallest search is tractable by hand or whether the per-style framing is forced by some case neither trace above surfaced. Only after that should implementation start, per Section 8's original scope boundary.

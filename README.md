# conjdd

Conjunctive delta-debugging: counterexample minimization when the failing
predicate is a **conjunction across independently implemented oracles**
(does consumer A still reject it while B and C still accept it; does exact
transport still hold; does decision preservation still hold) rather than a
single pass/fail oracle, as classic delta-debugging (ddmin) assumes.

Full motivation, novelty framing, formalization, worked traces, related
work, and explicit non-goals are in `docs/research-plan.md`. Read that
before touching this repository's code.

## Relationship to OKF-Bench

This project reuses OKF-Bench's (`../okf-bench`) formal definitions,
independently implemented consumers, and KEV corpus as an **evaluation
testbed**, not as shared contribution. It depends on `okf-bench` as a
sibling package rather than duplicating its code:

```sh
PYTHONPATH=../okf-bench/src:src python3 -m unittest discover -s tests -v
```

`okf-bench`'s record/frontmatter construction (`kev_portability.frontmatter`)
is imported and used to build the trees this project minimizes, not
reimplemented. See `docs/upstream.md` for the pinned consumer commits
shared with `okf-bench`.

## Status

Question 1 (fixed-profile minimization, `docs/research-plan.md` Section
3b/4) has a first working implementation: `src/conjdd/minimize.py`, backed
by a verified Python port of the Node `okf-conformance` validator's M2
check (`src/conjdd/oracles.py` — a stand-in for environments without a
Node runtime; `RealNodeConformanceOracle` is the one to use before
reporting any result as evidence). `tests/test_minimize_known_answer.py`
reaches the verified true floor on `CVE-2008-4128`/single-quoted: 19
characters, exactly matching Trace A's 15-character by-hand floor once
the real field name (`notes`, not the hand trace's synthetic 1-character
`n`) is accounted for. Getting there took two follow-up fixes beyond the
first working version, both real gaps found by testing rather than
assumed closed: a `hoist_field` operator (collapses an emptied wrapper
dict up into its parent — pure deletion can empty a wrapper out but never
eliminate the wrapper level itself) and a bounded exhaustive sweep after
`ddmin` (classic ddmin's grid-aligned chunking can strand a removable
window that doesn't line up with any granularity it tries — verified on
this exact document: removing a scalar's trailing `" -"` together works,
but removing the space alone or the dash alone each fail for different
reasons, and neither 1-character position aligns with a ddmin grid chunk
at any granularity tried). Also confirms Trace D's style-dependent floor
finding on `CVE-2023-4911`/double-quoted: 172 characters, roughly 9x
single-quoted's, matching the order of magnitude found by hand (not yet
hand-verified as double-quoted's own true minimum, unlike single-quoted's).

**Multi-oracle conjunction is now real**, not a single-oracle minimizer
with an aspirational docstring: `ConjunctiveOracle` (`oracles.py`)
combines Node's M2 check with three genuine consumer oracles — the real
`okf-toolkit` Rust binary, the real `okf-gem` Ruby library, and the real
Python reference parser, all actually runnable in this environment (only
Node has no runtime available anywhere this project has been developed,
hence the port). Checking against all four caught something real: the
19-character single-oracle "minimal" result above turned out not to be a
valid conjunctive counterexample at all — `okf-toolkit` also rejects it,
via its own unrelated required-field rule, which the single-oracle search
had no way to know about or avoid. Re-minimizing against the true
four-oracle conjunction converges to **29 characters**
(`tests/test_conjunctive_oracle.py`), verified to satisfy all four
oracles simultaneously. This is the concrete demonstration of why
conjunctive minimization is a different problem, not just a slower
version of single-oracle minimization.

**Shape 2 (exact transport) is now real too, and it found a live trigger
on the first genuine search**, not just infrastructure: `TransportOracle`,
`exact_transport_match` (recursive, type-sensitive — checks
`type(original) is not type(parsed)` before value equality, specifically
because Python's `bool` is a subclass of `int`), and
`TransportMismatchOracle` (`oracles.py`) compare a consumer's own
parsed-back mapping against the tree a document was actually built from,
not just accept/reject. No trigger was known in advance — OKF-Bench's own
91,861-record KEV replay reported zero transport failures — so this took
an actual search: hand-picked classic YAML-ambiguity values all agreed
between real Ruby and real Python, as did an automated sweep of all 8,160
unique real KEV string values (0 mismatches). Extending to all 21,613
unique length-1–3 substrings of those same values (what character-level
shrinking actually converges toward) found **78 mismatches**, all of the
shape `"<digits>,"`. Root cause verified from source: Ruby's Psych
(`psych/scalar_scanner.rb`) strips commas from plain scalars before
integer parsing, treating `,` as a thousands-separator the way Ruby's own
`1_000` treats `_`; Python's PyYAML resolver has no such step. Grounded in
real data: `CVE-2024-44309`'s real `notes` field is a comma-separated list
of Apple support-article URLs, which is exactly what produces this
pattern in ordinary prose. Minimizing from that real field (style
`plain` — the bug needs an unquoted scalar; quoted styles quote-protect
the value and never expose it) converges to **17 characters**
(`tests/test_transport_mismatch.py`): `type: d\nnotes: 2,` — Ruby parses
`notes` as the integer `2`, Python and the original tree both have the
string `"2,"`, and `okf-toolkit` accepts either way (it only checks
acceptance, not transport).

**Shape 3 (decision preservation) is also real now, and all three of
Section 2's predicate shapes have been exercised end-to-end.**
`DecisionMismatchOracle` (`oracles.py`) reuses OKF-Bench's own five-part
KEV decision vector (`okf_bench.kev_portability.decision`) rather than
reimplementing it. Working this out first required ruling out the naive
version: in OKF-Bench's own methodology, `decision()` is always called
with the *same* observation date on both sides of a comparison, and it's
a pure function of its dict argument, so decision preservation there is
tautologically true whenever exact transport holds — matching its own
reported "zero counterexamples" result. A cross-language Unicode
normalization angle (Ruby vs. Python NFC divergence on documented
"unstable" pre-corrigendum codepoints) was tried and came back negative —
both libraries already agree. The shape that actually works: `due_state`
depends on an *exogenous* input the document doesn't carry — the
observation date — so two observers parsing the identical document
correctly, with zero data loss, can still act on it differently purely
because of *when* they look. Verified on `CVE-2024-44309`'s real
`dueDate` (`2024-12-12`): evaluating the day before versus the due date
itself flips `due_state` while the document round-trips byte-for-byte.
Minimized (`tests/test_decision_mismatch.py`) to **63 characters**,
deterministic:

```
type: d
x_cisa_kev:
  requiredAction: .
  dueDate: '2024-12-12'
```

Everything else in the real document shrinks away — only `type`
(`okf-toolkit`'s required-field rule), `requiredAction` (`decision()`
indexes it directly, so the field must exist, though its value is
irrelevant), and `dueDate` (the field the predicate is actually about)
survive.

**Question 2 (cross-profile characterization) is now real too**
(`src/conjdd/cross_profile.py`), run against the full live KEV corpus
(1,713 records — already grown from the original 398-document envelope
corpus during this project's own development). It runs Question 1
independently per style across the whole corpus, reports the true global
minimum for styles that admit a trigger, and reports `literal`/`folded`
as PROVEN unreachable (Trace D) rather than empirically absent —
spot-checked against every genuinely-rendered real document, not just
adversarial synthetic content. Building it surfaced a real gap in the
minimizer itself, not just this module: a suspiciously large first
`plain`-style result turned out to be because `minimize.py`'s cheap-reflow
style set never included `"plain"` — confirmed that PyYAML's automatic
style selection silently upgrades `"plain"` to single-quoted whenever
content needs an embedded `\n` (the same free move `single_quoted`
already had), fixed, and `plain`/`single_quoted` now converge to
byte-for-byte identical results, as they should. Real results:

| style | status | true global floor |
|---|---|---|
| `plain` | reachable | 18 chars |
| `single_quoted` | reachable | 18 chars (identical to `plain`) |
| `double_quoted` | reachable | 172 chars (~10x) |
| `literal` | **proven immune** | — |
| `folded` | **proven immune** | — |

**Section 5's efficiency and coverage writeup is done too**
(`benchmarks/efficiency.py`, `tests/test_efficiency_baseline.py`). Two
separate real comparisons, not one collapsed number:

- **ddmin vs. its own classical baseline** (`naive_1_minimize`: one
  element at a time, left to right, no partitioning — the same baseline
  Zeller & Hildebrandt's own paper compares ddmin against), run through
  the identical full pipeline on the same real document. `ddmin +
  exhaustive_1_minimize`: 19 chars, 138 calls. `naive_1_minimize`: 21
  chars, 469 calls. Not just 3.4x fewer calls — a *smaller* result too:
  1-minimality is local, not global, and naive's greedy left-to-right
  order locks in an early choice partition-based ddmin avoids.
- **This project's full Question 2 sweep vs. OKF-Bench's own reported
  brute-force cost** (11 conditions × 398 documents × 3 validator CLI
  calls = 13,134, verified against the actual paper text). This
  project's sweep: 441,049 in-process calls answering a strictly
  stronger question (exact minimal counterexample or proof of
  unreachability, not just a trigger count) over a larger, live corpus
  (1,713 documents). Deliberately *not* collapsed into one ratio — the
  per-call cost and the question answered both differ. The fair framing:
  brute force pays a flat per-document cost regardless of interest; this
  search concentrates ~94.5% of its `single_quoted` budget on the 11.6%
  of documents that actually trigger.
- **Coverage**: two findings the hand-picked 11-condition sweep didn't
  produce — the `plain`≡`single_quoted` collapse, *explained* (not just
  counted, which OKF-Bench's own table already showed without remarking
  on it), and a second, previously undocumented trigger mechanism (a
  false *list item*, not just a false *key*) found by asking for the
  true global floor rather than trusting one representative document.

**Section 5's generalization target is done too** — the one piece of
remaining evaluation work the plan itself flagged as necessary, not
optional ("without it, a reviewer can reasonably say this is just
OKF-Bench's bug, packaged differently"). Applied the algorithm to JSON
Schema: a genuinely different format and consumer ecosystem, not more
OKF data. Four independent implementations, all actually
installed and runnable (`docs/upstream.md`): Python `jsonschema`, Python
`fastjsonschema` (a different codebase from `jsonschema` despite the
shared language), Rust `jsonschema-rs` (via Python bindings), and Ruby
`json_schemer`.

Swept the official JSON Schema Test Suite (`benchmarks/json_schema_sweep.py`)
and found a real disagreement: `fastjsonschema` 2.21.2 silently validates
`const: false` against the instance `0` (and `const: true` against `1`),
while the other three implementations — and the test suite's own
documented expectation — correctly reject it. Root cause verified from
source: `fastjsonschema`'s generated validator code uses Python's native
`!=` for `const`, and `0 != False` is `False` in Python — the exact same
bool/int-subtyping class of bug this project's own `exact_transport_match`
already guards against on the OKF side. Confirmed fixed in `fastjsonschema`
2.22.2 (checked both versions' source directly), so the version pin is
load-bearing, not incidental.

`operators.py` and `ddmin.py` reused **unmodified** — genuinely
format-agnostic, confirmed by using them here without changing a line.
New: `js_oracles.py` (a two-tree `ConjunctiveSchemaOracle`) and
`js_minimize.py` (a search loop over a combined schema+instance tree —
this domain has no rendering-ambiguity layer at all, unlike OKF, so
there's no analog to `render.py`). The first real run crashed
(`KeyError`, `hoist_field` collapsing the reserved `"schema"` top-level
key since it had no way to know it was structural rather than ordinary
content) — fixed in `js_minimize.py`, not in the reused generic code.
Minimizing a realistic composite deployment-manifest schema (not the
test suite's own already-tiny example) converged in 47 calls to:

```json
schema:   {"properties": {"canary": {"const": false}}}
instance: {"canary": 0}
```

— independently rediscovering, via search, essentially the same minimal
shape the test suite's own hand-curated example already uses. Pinned in
`tests/test_js_minimize.py`.

**`simplify_list_to_one` is exercised on a real trigger too now** —
the last operator Section 4's original sketch flagged as untested.
It never fired within OKF's own three predicate shapes (no real OKF
oracle requires a list-typed field to stay non-empty — confirmed by
reading `okf-toolkit`'s actual rule set directly: only three rules
exist, none list-related). Found a new real disagreement on the JSON
Schema target instead: without a declared `$schema` (an ordinary,
common omission), Python `jsonschema` and Rust `jsonschema-rs` both
default to Draft 2020-12 and **crash outright** on draft-7-style
array-form `items` (replaced by `prefixItems` in 2020-12) rather than
gracefully rejecting it, while Ruby `json_schemer` tolerates it and
wrongly validates. Fixed the oracles to auto-detect draft (rather than
hardcoding 2020-12) and treat a crash as non-acceptance — both real,
necessary fixes, not just defensive padding. Minimizing a realistic
shipment-tracking schema (`tests/test_js_list_simplify.py`) converged
in 47 calls, with `simplify_list_to_one` firing twice, successfully: a
3-element schema array and a 5-element instance array both reduced to
exactly 1 element while preserving the trigger.

**The one remaining open item is now closed too.** A real Node.js
runtime is vendored (`docs/upstream.md`) and `PortedNodeConformanceOracle`
is verified directly against the real `okf-conformance` CLI: both of
the project's headline results (19-char single-oracle-minimal, 29-char
true conjunctive minimum) confirmed individually, and — not just a
sample — all 1,713 real documents across all 5 styles Table 1 reports
on, batched into 5 real Node invocations, zero mismatches
(`tests/test_real_node_validator.py`). Found and fixed a real
pipe-buffer-truncation bug along the way (a second instance of one
`okf-bench` itself already documents), in both the new verification
code and `RealNodeConformanceOracle` itself. Every real number this
project reports now rests on a directly-confirmed-correct port, not an
assumed one.

**A third generalization target closes the "N=2" gap too.** Added
specifically to answer the "how do you know this isn't cherry-picked"
objection two targets invites — TOML, with three genuinely independent
implementations (Python `tomllib`, Ruby `tomlrb`, Node.js `smol-toml`; a
fourth, the outdated PyPI `toml` package, swept for transparency and
excluded, since it predates TOML 1.0 and disagrees on nearly everything
for one uninteresting reason, not a real bug). Sweeping the official
`toml-test` suite (777 real cases) found a real, source-verified
disagreement: `smol-toml` wrongly rejects a valid int64-range integer
that `tomllib` and `tomlrb` both correctly accept, traced to
`Number.isSafeInteger` in its own source — JavaScript's native number
type can't exactly represent integers beyond ±(2⁵³−1), a real,
principled design choice, and the test suite's own comment on this
exact case independently confirms it's a known hazard, not invented.

Unlike JSON Schema, this target needed **no new search loop**: TOML has
one correlated tree, the same shape OKF's own frontmatter has, so
`minimize.minimize` gained a `render_fn` parameter (backward compatible,
defaults to the YAML renderer) instead of a third `_minimize.py`, and
`oracles.ConjunctiveOracle` itself is reused unmodified. Minimizing a
realistic billing-service config (`tests/test_toml_minimize.py`)
converged in **37 characters, 16 calls, under a second**:
`last_invoice_id = 9223372036854775807` — the whole fixed-profile
search loop, not just the generic operators and `ddmin` core, now
verified to generalize across three structurally different targets.

**The "isn't this just `ddmin` with a compound boolean" objection is now
answered with running code, not just prose**
(`benchmarks/representational_ablation.py`,
`src/conjdd/naive_flat_baseline.py`,
`tests/test_representational_ablation.py`): the exact same oracle this
project's own `minimize()` uses, handed straight to unmodified `ddmin`
over already-rendered flat text, no tree, no operators, no renderer. On
the TOML target it loses on every axis (49 vs. 37 chars, 674 vs. 16
oracle calls, and none of its 8 result keys are real fields). On the OKF
flagship case it's genuinely more interesting: it actually reaches a
*smaller* raw character count than the tree-based pipeline (19 vs. 29)
— but only by splicing a fragment of a real field's quoted value into a
new key (`e`) that never existed in the source document, confirmed by
parsing the result and checking its keys against the real document's
actual field set. Reported honestly rather than smoothed into a clean
win: raw character count alone doesn't reliably separate the two
approaches, but structural fidelity to the real document does, and only
the tree-based operators guarantee it by construction.

**Per-document distributional statistics for the single-quoted cost
sweep** (`benchmarks/efficiency_distribution.py`,
`tests/test_efficiency_distribution.py`), closing an EMSE review point:
mean/median/stdev/min/max of oracle calls (129.78 / 124.0 / 126.95 / 87 /
1896) and wall-clock time across the 198 real documents that trigger.
Built-in correctness check (the new per-document sum must reproduce the
already-published 94.5%/11.6% figures exactly) caught a real off-by-198
bug in the new script before anything was reported — a missing per-
document pre-check call, fixed and reconciled exactly. Search cost turns
out to correlate strongly with the achieved floor size ($r=0.97$) and
barely at all with starting document size ($r=-0.08$) — genuinely
informative, not just box-checking. The one real outlier
(CVE-2026-28318, 1896 calls) is traced to a real cause, not left as an
unexplained footnote: its greedy field-drop order locks onto a different,
real-prose field than the `notes` field most documents converge through,
the same "1-minimality is local, not global" property already discussed
in the efficiency comparison, landing harder on this one document.

Nothing the plan currently flags as required remains unbuilt.

# conjdd

Conjunctive delta-debugging: counterexample minimization when the failing
predicate is a **conjunction across independently implemented oracles**
(does consumer A still reject it while B and C still accept it; does exact
transport still hold; does decision preservation still hold) rather than a
single pass/fail oracle, as classic delta-debugging (ddmin) assumes.

Full motivation, novelty framing, formalization sketch, candidate algorithm,
evaluation plan, and explicit non-goals are in `docs/research-plan.md`. Read
that before touching this repository's code — the immediate next step
(Section 9) is working out the structure-aware reduction operator set on
paper with concrete worked examples, not writing algorithm code.

## Relationship to OKF-Bench

This project reuses OKF-Bench's (`../okf-bench`) formal definitions,
independently implemented consumers, and KEV corpus as an **evaluation
testbed**, not as shared contribution. It depends on `okf-bench` as a
sibling package rather than duplicating its code:

```sh
PYTHONPATH=../okf-bench/src:src python3 -m unittest discover -s tests -v
```

`okf-bench`'s oracle functions (`kev_portability`, `reference_roundtrip`,
`semantic_portability`, etc.) are imported and queried by this project's
minimizer, not reimplemented. See `docs/upstream.md` for the pinned
consumer commits shared with `okf-bench`.

Status: planning stage. No algorithm code yet — see `docs/research-plan.md`
Section 9 for what actually comes first.

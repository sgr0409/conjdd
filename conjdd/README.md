# conjdd

**Delta debugging and test-case reduction for differential testing.**
Shrink structured JSON or YAML inputs while preserving a custom
interestingness predicate across consumers. Reduction preserves original
mapping keys; rendering may erase syntax-only disagreements, which require
a text reducer. Minimality is local to the available operators.

## Install and run (no OKF-Bench required)

Python 3.10+:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
conjdd examples/input.json --format json --output /tmp/reduced.json \
  --test python examples/interesting.py '{input}'
cat /tmp/reduced.json
```

The example uses a deliberately small demonstration predicate. For a real
differential test, replace it with a script invoking your consumers. Exit
**0** when the exact disagreement remains, **1** otherwise. Other exit codes
and timeouts abort reduction. `{input}` is replaced with a temporary candidate
file path. The test command must be the final option; execution uses an
argument list, without a shell. Candidate filenames are temporary, so pass
format information to your test explicitly when needed.

Options include `--format yaml`, YAML `--style`, `--width`, `--max-calls`,
`--timeout`, and opt-in `--shrink-numbers`. Call counts on stderr include
preflight and final checks; `search_calls` counts only the search. A budget
failure exits without writing a purported minimized result. Tests should be
deterministic and must handle malformed inputs. The test must accept both
the original and its canonical rendering before search begins.

## Use as a Python reducer

```python
from conjdd.minimize import minimize

class Oracle:
    def triggers(self, text, tree=None):
        # Invoke your consumers here and preserve the chosen disagreement.
        return "BUG" in text

result = minimize({"message": "prefix BUG suffix"}, "single_quoted", 80, Oracle())
print(result.rendered("single_quoted", 80))
```

Supply `render_fn(tree, style, width)` for other formats. Oracles receive
both emitted text and the candidate tree. `conjdd.differential` contains the
research study's automatic disagreement signature; its external parser
workers require the additional setup below.

## Reuse the benchmark

Fast, offline analysis of the recorded experiments (standard library only):

```sh
python scripts/benchmark_report.py > /tmp/conjdd-report.json
python benchmarks/analyze_differential_study.py
```

The report includes SHA-256 hashes of its raw inputs. The committed release
should contain `benchmarks/corpus_baselines.json` (385 OKF document/style
cases) and `benchmarks/differential_study.json` (180 disagreements from
1,497 conformance inputs). Compare reducers on the same applicable cases;
report missing cases and exhausted budgets. Key fidelity checks vocabulary,
not complete preservation of paths, types or values. Case counts do not
represent independent root causes.

To rerun the actual consumers, install the pinned suites, parsers, Ruby,
Node, Java and picireny described in [docs/upstream.md](docs/upstream.md).
The OKF experiments additionally require sibling `../okf-bench` and its
pinned upstream checkouts. Use Python 3.12 for the research benchmarks.

```sh
PYTHONPATH=../okf-bench/src:src python benchmarks/hdd_baseline.py
PYTHONPATH=../okf-bench/src:src python benchmarks/differential_study.py
PYTHONPATH=../okf-bench/src:src python benchmarks/corpus_baselines.py
PYTHONPATH=../okf-bench/src:src python -m unittest discover -s tests -v
```

Full reruns overwrite the corresponding result JSON; preserve the release
results before rerunning. Wall times depend on the machine. Record runtime
versions, source commits, input hashes and oracle-call budgets with new runs.
Some integration tests skip when their external dependencies are absent;
check the skip count before claiming full reproduction.

## IEEE Access review artifact (20 December 2026)

The current paper revision adds trace-aware source constraints and separate
source, reference-tree and rendered-input guarantees. Its frozen evidence is
in `benchmarks/revision/` through `benchmarks/revision6/`. The older benchmark
commands above remain historical entry points; they do not reanalyze every
current study.

With Python 3.12, install `requirements-revision.lock` and this package in a
fresh virtual environment. Reanalyze all eight recorded study summaries and
replay provenance/certificate checks plus all 156 upstream-census outputs:

```sh
python scripts/reproduce_ieee_revision6.py
# Also regenerate the manuscript's numeric tables and external figures:
python scripts/reproduce_ieee_revision6.py --paper /absolute/path/paper
```

The `paper` directory is supplied by Supplementary Material 1. Its README
lists the external Node/Ruby/Java setup needed for `--full`, which executes
the added studies and overwrites their result files. The Perses driver
retrieves its release JAR using a verified checksum; it is not bundled.
Recorded-evidence reanalysis needs no consumer processes or network. Fresh
Python-consumer replay uses the frozen old/fixed package targets.

The added census has 1,350 source/operation pairs, 26 eligible pairs and 24
distinct eligible inputs. Source and direct-assertion guards retain all 26
upstream assertions versus 23 for disagreement-only reduction; these are not
26 independently diagnosed defects. The 798-run bounded scalability study
includes 38 timeouts. Source-anchored JSON rendering raises combined initial
applicability to 29/180, but none of its three added cases shrinks.

`Config.stream_structural` and `SourceAudit.cache_original_types` are opt-in
implementation choices; historical defaults are retained. Exact occurrence
selection still needs the actual producer trace, even when candidate bytes
are cached. Unsupported source bridges abstain. Reproduction checks are
finite conformance evidence, not a universal causal-equivalence proof.

The current 21-point revision additionally freezes the authors' ported ProbDD
core, the original GTR core and adapter, exhaustive finite-optimum checks,
method-independent diagnostic mutations, interval-trace profiling and a
conservative configuration selector. The 91-test suite passes. The supplied
Dockerfile reproduces recorded analysis and fresh Python replay offline on
Linux ARM64; full Node/Java experiment reruns need their separate runtime
setup. A selected source region is not a guarantee of an upstream assertion
or causal relevance, and finite repeated observations never certify determinism.
No new independently diagnosed defects or developer-study outcomes are claimed.

## Cite and archive

Use [CITATION.cff](CITATION.cff) for author and software citation metadata.
[docs/RELEASE.md](docs/RELEASE.md) describes creating an archived release
and adding its real DOI. The metadata is prepared; an archive DOI has not
yet been minted. License: MIT.

The method and limitations are described in the companion
[paper repository](https://github.com/sgr0409/conjdd-paper).
See [docs/research-plan.md](docs/research-plan.md) for the research design
and [development history](docs/development-history.md) for earlier findings.

# Upstream source provenance

This project evaluates against the same independently implemented OKF
consumers as OKF-Bench (`../okf-bench`), pinned at the same commits so that
known-answer tests (Section 5 of `research-plan.md`) reproduce the same
trigger documents OKF-Bench found by hand.

Canonical specification: https://github.com/GoogleCloudPlatform/open-knowledge-format
Pinned commit: `ad30107c31c06aec8a7d5636e0d1058118604e6f`. Version 0.2, `SPEC.md`, Apache 2.0.

## Consumers

- **Python reference** — the specification repository above; parser and
  serializer used as the reference path (`G_0` in OKF-Bench's notation).
- **Rust `okf-toolkit`** — `https://github.com/galkleinman/okf-toolkit`,
  pinned at `c7c29e678f37c990fb0b04ca08411bb2e5bdf3bf`, Apache 2.0. Validator
  only; does not expose a parsed mapping.
- **Node `okf-conformance`** — `https://github.com/Sudhakaran88/okf-conformance`,
  pinned at `3e958ae965bf9673fc291859a44feb05a60a9748`, MIT. This is the
  validator with the wrapped-scalar/colon-continuation bug that motivates
  this project (see `research-plan.md`, Section 1). Validator only.
  **A real Node.js runtime is now vendored** (`.tools/node/`, v20.18.1,
  `https://nodejs.org/dist/v20.18.1/node-v20.18.1-darwin-arm64.tar.gz`,
  git-ignored, not previously available in any environment this project
  was developed in): `RealNodeConformanceOracle` and
  `tests/test_real_node_validator.py` use it directly. Confirmed exact
  fidelity between `PortedNodeConformanceOracle` and the real CLI across
  the entire live 1,713-document KEV corpus, all 5 styles Table 1
  reports on (8,565 documents checked, batched into 5 real Node
  invocations, not a sample) — zero mismatches.
- **Ruby `okf-gem`** — `https://github.com/serradura/okf-gem`, v2.2.0.
  Exposes a parsed mapping (contributes to exact-transport checks, not just
  acceptance), via `okf-bench`'s `tools/okf_gem_exact_transport.rb`.

## Public operational corpus

- CISA KEV GitHub mirror: `https://github.com/cisagov/kev-data`, pinned at
  `d98075f22b11ca60ede428f4397966d3523dc692`, CC0 1.0.

## Fetching

Not vendored into this repository. Clone each pinned commit locally under
`data/upstream/` (git-ignored here, same convention as `okf-bench`) before
running any oracle queries. `okf-bench` already has working local checkouts
at these same commits — point at those instead of re-cloning if working on
the same machine.

## Section 5 generalization target: JSON Schema

A second, independent format and consumer set (`docs/research-plan.md`
Section 5), so this project's evidence isn't "the OKF-Bench bug,
packaged differently." Four genuinely independent implementations, not
vendored (installed via pip/gem, pinned by version rather than commit,
same convention `okf-gem`'s version pin already uses above):

- **Python `jsonschema`** — the canonical pure-Python implementation.
  `pip install jsonschema==4.26.0` (not implicated in the bug this
  project uses; any recent version should do, pinned here only for
  reproducibility).
- **Python `fastjsonschema`** — compiles the schema to Python source
  ahead of time; a different codebase from `jsonschema` despite the
  shared language, and the buggy target this project's real trigger
  uses (`js_oracles.PythonFastJsonschemaOracle`). **`pip install
  fastjsonschema==2.21.2` — load-bearing, not incidental.** Confirmed
  from source that the bug (`const` compared via Python's native `!=`,
  so `0 != False` is `False`) was fixed in 2.22.0 (a new
  `_enum_value_matches` helper replaces the raw `!=`); a bare
  `pip install fastjsonschema` today no longer reproduces this.
- **Rust `jsonschema-rs`** — a completely independent codebase, via its
  Python bindings. `pip install jsonschema-rs==0.34.0`.
- **Ruby `json_schemer`** — `gem install json_schemer -v 2.2.1` (needs
  Ruby >= 2.7; the system Ruby here is 2.6.10, so this and its
  dependencies were installed with `--user-install` rather than as a
  system gem). Shelled out per call, same convention as `okf-gem`
  above.

## Public test corpus (Section 5 generalization target)

- Official JSON Schema Test Suite:
  `https://github.com/json-schema-org/JSON-Schema-Test-Suite`, pinned at
  `5b0ee1613e45fcc2bddac00e07c19cd49b00d8a8`. Cloned to
  `data/upstream/json-schema-test-suite/` (git-ignored, same convention
  as above). Used to search for the real cross-validator disagreement
  (`benchmarks/json_schema_sweep.py`), not as the trigger itself — the
  trigger this project actually minimizes is a larger, more realistic
  composite document (`tests/test_js_minimize.py`), built once the
  sweep identified the mechanism, the same relationship the KEV corpus
  has to Trace A's hand-found reproducer.

## Section 5 generalization target: TOML

A third, independent format and consumer set, added specifically to
answer the "N=2, how do you know this generalizes" question a
two-target evaluation invites. Three genuinely independent
implementations used as the actual oracle set (a fourth swept for
transparency, then excluded — see below):

- **Python `tomllib`** — standard library (Python >= 3.11; used via
  `okf-bench`'s own `.venv`, which runs 3.12). Not vendored or pinned by
  version; it's the standard library.
- **Ruby `tomlrb`** — pure Ruby, no native extensions (the `toml-rb`
  gem, a different project despite the similar name, failed to build
  here: a native `racc` extension needs Ruby headers this system's old
  Ruby 2.6 doesn't have — a real environment limitation, not a design
  choice). `gem install tomlrb -v 2.0.4 --user-install`.
- **Node.js `smol-toml`** — a modern, actively maintained JS
  implementation, via the Node runtime already vendored for the M2
  Node-port verification work above. Installed as a small local npm
  project at `.tools/toml-node/` (git-ignored; `npm install smol-toml`
  from that directory pins `package-lock.json`'s own resolved version).
  This project's real trigger's target
  (`toml_oracles.NodeSmolTomlOracle`).
- **Python `toml`** (PyPI, v0.10.2) — swept
  (`benchmarks/toml_sweep.py`) for transparency, then excluded from the
  actual oracle set: it predates TOML 1.0's finalization and disagrees
  on the overwhelming majority of the conformance suite, not because of
  one clean, explainable bug but because it simply doesn't implement
  the current spec. Recorded as an honest negative finding, not hidden;
  "genuinely independent" doesn't mean "any package with the right name
  on PyPI."

## Public test corpus (Section 5 TOML generalization target)

- Official `toml-test` conformance suite:
  `https://github.com/toml-lang/toml-test`, pinned at
  `ff49d109861c1ad25af53f687f2aef19ab650600`. Cloned to
  `data/upstream/toml-test/` (git-ignored, same convention as above).
  777 real conformance cases (266 valid, 511 invalid) used to search for
  the real cross-implementation disagreement
  (`benchmarks/toml_sweep.py`), not as the trigger itself — the trigger
  this project actually minimizes is a realistic composite application
  config file (`tests/test_toml_minimize.py`), built once the sweep
  identified the mechanism, same relationship as the other two
  generalization targets' own corpora to their own triggers.

## HDD baseline (benchmarks/hdd_baseline.py)

Structure-aware baseline for the RQ5 comparison. Not dependencies of the
algorithm; git-ignored under `.tools/`.

- **picireny 21.8** (latest on PyPI), the maintained HDD implementation,
  in its own venv: `python3.12 -m venv .tools/reducers-venv &&
  .tools/reducers-venv/bin/pip install picireny==21.8 'setuptools<70'`
  (picire 21.8 still imports `pkg_resources`). ANTLR 4.9.2 jar fetched by
  `antlerinator` to `~/.antlerinator/`; needs Java on `PATH`.
- **TOML grammar**: `TomlLexer.g4` / `TomlParser.g4` from ANTLR
  grammars-v4, pinned to commit
  `8af0d4c26c796ea27c15c3d85418f2d0f77c3adb`, in `.tools/grammars/toml/`.
- **YAML**: grammars-v4 has no YAML grammar, so the OKF case uses
  `conjdd.hdd_yaml_baseline` (HDD* over PyYAML's composed node tree)
  instead of picireny.
- **Perses**: not run. No built-in TOML/YAML front end, and its ad hoc
  grammar mode needs `perses_adhoc_installer_deploy.jar`, which is not in
  the release assets and must be built from source with Bazel.

## Differential study (benchmarks/differential_study.py)

Three parsers per format, three official conformance suites. All
git-ignored under `data/upstream/` and `.tools/`.

- **yaml-test-suite**, `data` branch at commit
  `6ad3d2c62885d82fc349026c136ef560838fdf3d` (402 `in.yaml` inputs), in
  `data/upstream/yaml-test-suite/`.
- **JSONTestSuite** (Seriot), commit
  `1ef36fa01286573e846ac449e8683f8833c5b26a` (318 `test_parsing/` inputs),
  in `data/upstream/JSONTestSuite/`.
- **toml-test**: the checkout already described above.
- **Parsers**: PyYAML (SafeLoader, okf-bench's venv), Ruby Psych 3.1.0 and
  json 2.1.0 (system Ruby 2.6), tomlrb 2.0.4, Python `tomllib` and `json`;
  Node.js `js-yaml` 4.3.2 and `smol-toml` 1.9.0 installed in
  `.tools/diff-node/` (`npm install js-yaml@4 smol-toml@1`). Ruby and Node
  run as persistent workers (`src/conjdd/diff_workers/`).
- **JSON grammar** for picireny: `JSON.g4` from grammars-v4 at commit
  `30c6ea0dac4a03f0f8bb454a6d15435c424b6f69` (last commit touching the file), in
  `.tools/grammars/json/`.

# conjdd: fixed IEEE Access reproduction artifact

This snapshot supports **conjdd: A Provenance-Aware Framework for Verifiable Differential Test-Case Reduction**.

Start with [README.txt](README.txt) for exact installation, recorded-evidence analysis, fresh pinned Python replay, external-runtime requirements, and table/figure regeneration. [CONTENTS.txt](CONTENTS.txt) defines the focused archive boundaries. The supplementary methods PDF is [paper/SupplementaryMethods.pdf](paper/SupplementaryMethods.pdf).

The artifact retains all 1,497 primary corpus inputs, the 180 matched disagreement cases, 91 extracted historical inputs, and 1,350 upstream census candidates, including exclusions and unfavorable outcomes. These are overlapping experimental units, not independent defect counts.

From the extracted repository root, using Python 3.12:

```sh
cd conjdd
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-revision6-hashed.lock
.venv/bin/python -m pip install --no-deps .
.venv/bin/python scripts/reproduce.py --paper ../paper
```

This command reanalyzes frozen records, freshly replays Python consumers and certificates, and regenerates reported evidence; it does not rerun complete Node.js/Ruby/Java studies. README.txt documents the additional generation commands and environments. Interpreter runtimes are installed separately. Historical native targets may require rebuilding for another platform.

Source code is under `conjdd/src`, tests under `conjdd/tests`, and complete study records and drivers under `conjdd/benchmarks`. Original third-party notices and licenses are retained. `SHA256-inputs.json` identifies the files of the downloadable reproduction artifact.

The journal receives the supplementary methods PDF separately. The fixed repository release supplies the executable artifact. The software remains version 0.1.0; the paper artifact tag identifies this research snapshot independently of the package version. No DOI is claimed.

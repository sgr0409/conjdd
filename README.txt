FOCUSED SUPPLEMENTARY ARCHIVE
See CONTENTS.txt for selection boundaries.

Release: https://github.com/sgr0409/conjdd/releases/tag/ieee-access-artifact-v1
Download: conjdd-ieee-access-artifact-v1.zip
The supplementary PDF is uploaded separately; the executable artifact is a release asset.

Fixed Reproduction Release
conjdd: A Provenance-Aware Framework for Verifiable Differential Test-Case Reduction

FIXED REPOSITORY RELEASE
The main article reports source fidelity, occurrence retention, upstream
witnesses and assertions, rendering applicability, diagnostic reliability,
local certificates and bounded cost. Supplementary Methods contains extended
proofs, supporting protocols and secondary measurements. ARCHIVED-STUDIES.md
identifies studies omitted from both documents; their records are retained.
No experiment or recorded value was changed to shorten the presentation.

CONTENTS
conjdd/ contains installable source, tests, benchmark drivers, frozen inputs,
consumer targets, dependency locks, runtime provenance and recorded results.
paper/ieee-access-source.zip is the standalone source for the focused PDFs.
paper/ieee-access/results-core.tex, contract-core.tex and supporting-methods.tex
are the compiled evidence views. Other .tex fragments are uncompiled source
inputs used during table regeneration, not additional article sections.
paper/scripts/consolidate_ieee_submission.py builds the focused evidence views
after numeric regeneration and language corrections. Archived-only OKF control sources are omitted; see CONTENTS.txt for retained
shared generation dependencies and excluded material. SHA256-inputs.json identifies the
included evaluated files; no development-repository access is necessary.

RECORDED-EVIDENCE REANALYSIS (Python standard library)
From the extracted conjdd/ directory:
  python3 benchmarks/analyze_revision.py > analysis.json
  python3 benchmarks/revision_report.py
  python3 benchmarks/revision2_analysis.py
  python3 benchmarks/revision2_summary.py
  python3 benchmarks/revision3_summary.py
  python3 benchmarks/revision4_summary.py
  python3 benchmarks/revision5_summary.py
  python3 benchmarks/revision6_summary.py
Some commands also audit mixed historical records required by shared numeric
builders; these records do not become reported evidence. Archived-only external
reruns are not supported by this focused package. Reported per-case records, exclusions, caps and failed fetches remain
available; redundant search caches and unused upstream fixtures are omitted. Study counts have different units and overlap.

FRESH PYTHON REPLAY AND PAPER REGENERATION
Use Python 3.12 and an isolated environment. From conjdd/:
  python3 -m venv .venv
  .venv/bin/python -m pip install --require-hashes -r requirements-revision6-hashed.lock
  .venv/bin/python -m pip install --no-deps .
  .venv/bin/python scripts/reproduce.py --paper ../paper
This reanalyzes records, freshly replays pinned Python consumers and finite
certificates, and regenerates the focused tables and figures. It is not a
rerun of the complete external-runtime studies. Matplotlib is required for
figure regeneration and is specified by the pinned environment.
Native regression targets may require rebuilding on a different platform:
  .venv/bin/python scripts/revision6_python_targets.py --replace
Run replacement only on an extracted copy or in the container, not against
a development installation whose existing targets must be preserved.

The standalone paper ZIP includes IEEE template assets and both documents.
The main manuscript.tex is fully merged, including its bibliography. Build
it with repeated pdfLaTeX passes; no BibTeX step is needed for the main file.
Build secondary-methods.tex with pdfLaTeX, BibTeX and repeated pdfLaTeX passes. The supplement imports main-paper
labels and needs the manuscript auxiliary file. No font or margin changes
are used to shorten the paper.

PRINCIPAL STUDY DRIVERS (after external environment setup)
  python benchmarks/revision_study.py --help
  python benchmarks/revision2_fidelity.py
  python benchmarks/revision2_source_bridge.py
  python benchmarks/revision3_occurrences.py
  python benchmarks/revision4_picireny.py
  python benchmarks/revision6_probdd.py
  python benchmarks/revision4_selection.py
  python benchmarks/revision5_assertions.py
  python benchmarks/revision2_applicability.py
  python benchmarks/revision2_profile_guard.py
  python benchmarks/revision4_discovery.py
  python benchmarks/revision5_anchored.py
  python benchmarks/revision6_mechanisms.py
  python benchmarks/revision6_minimal.py
  python benchmarks/revision5_scalability.py
These are experiment-generation commands, not quick verification commands;
they can be expensive and require declared external targets. The --full
option on scripts/reproduce.py executes its documented added
studies, not every experiment in the archive. Consult each driver and
runtime-provenance.json for its evaluated budgets, seeds and configuration.

DEPENDENCIES AND TOOL BOUNDARIES
requirements-revision.lock, requirements-revision4.lock and the hashed lock
specify Python dependencies. docs/upstream.md and runtime-provenance.json
identify external Node.js, Ruby, Rust and Java builds. Historical regression
targets under .tools/ are isolated evaluated dependencies, not recommended
production versions; original package metadata and licenses are retained.
The original ProbDD Python 2 core and its mechanical Python 3 syntax port,
GTR source and lock are frozen in .tools/revision6-tools. Full GTR reruns use
npm ci --ignore-scripts in .tools/revision6-tools/GTR. The Perses JAR is a
checksum-verified external download, not redistributed. Picireny uses a
lossless Tree-sitter adapter, not its ANTLR front end. The 14-task path/type
panel differs in front ends, caches, process boundaries and reachable text;
it is separate from the selected-occurrence contract and not a speed ranking.

OFFLINE CONTAINER REPLAY
From the extracted artifact root containing conjdd/ and paper/:
  docker build -f conjdd/Dockerfile.reproduction -t conjdd-reproduce:local conjdd
  docker run --rm --network none --memory 1g --cpus 2 conjdd-reproduce:local
The tested Linux ARM64 image uses Python 3.12.8, a digest-pinned base, hashed
Python distributions and rebuilt native regression targets. Build/download
work requires network access; replay was tested offline. OS packages can
change across builds, so this is a tested recipe, not a bit-identical image
archive. The container covers reanalysis and fresh Python replay, not the
complete Node.js/Ruby/Java studies or paper typesetting.

VERIFICATION SCOPE
  PYTHONPATH=src python scripts/verify_provenance_artifact.py
  PYTHONPATH=src python scripts/verify_reduction_certificates.py
The first checks traces, audits and supported operator neighborhoods. The
second independently enumerates 32,640 finite task/state combinations,
replays small local results and published-core byte certificates, and checks
1,171 pinned Python consumer outcomes. Tree replay shares its neighborhood
generator; the finite short-input truth-table verifier is independent of
both search implementations. Source association trusts the declared audit.
Trace reconstruction alone does not establish true attribution: correct
original-source guarantees require trustworthy producer traces. Certificates
belong to the exact tested output and declared neighborhood, assume fixed
deterministic context and do not establish global minimality or common cause.

BUDGETS, UNITS AND REPRODUCIBILITY BOUNDARIES
The reported 180-input Picireny comparison uses 6,000 requests per method;
the archived pilot uses 1,000. The occurrence panel uses 3,000 consumer
requests and 12,000 constraint attempts. The extended rendering configuration
covers 42 partition-stable inputs, not 42 rendering attempts. Its same-reason
comparison is 17 to 26 inputs, with source anchoring giving a union of 29;
three additional applicable inputs do not shrink. The native_decode_error
field includes one post-decoding numeric-traversal RecursionError, explaining
124 feature-pipeline failures versus 123 Python-reference rejections.
Timeouts, caps, abstentions and unknown labels are preserved. Complete search
reruns depend on the declared runtimes. No public archival identifier or
human debugging-outcome evidence is invented.

VERIFICATION PANEL COUNTS
verify_provenance_artifact.py reconstructs 144 outputs from the three
Pair-source/Picireny configurations and checks 96 byte certificates against
2,508 single-byte deletions. verify_revision6.py separately reconstructs and
checks all 48 ProbDD+bytes (ported) outputs/certificates against 1,984 byte
deletions. Table 5 thus contains 192 configuration/task outputs and 144
certificates across 48 source tasks, not 192 independent source inputs.
Internal record field names retain their frozen historical identifiers.

CURRENT SCIENTIFIC PRESENTATION
Paper regeneration runs refine_ieee_presentation.py after numeric and
contract-view generation. It selects the current main and supporting
evidence and preserves all recorded values. ARCHIVED-STUDIES.md describes
complete studies outside the two PDFs. Retained protocols include proofs,
representation checks, regression labeling, published-tool comparisons,
policy construction, cold/bounded resources and certificate replay.
The fixed benchmark's Boolean oracle folds worker failures into rejection;
its local labels are conditional on that configured predicate and reliable
verdicts, rather than attesting that every consumer execution was failure-free.

STABLE ENTRY POINTS
The descriptive reproduce.py and verify_reduction_certificates.py commands
forward all arguments to the frozen study drivers. Existing revision-numbered
commands remain valid for exact historical reproduction. No search or oracle
implementation is changed by these aliases.

COMPLETE LANGUAGE-CHECK SOURCE
The standalone source ZIP and outer upload ZIP contain the same complete
manuscript.tex. All scientific inputs, RQ1--RQ4, propositions, captions,
tables, references and biography are inlined. The companion source ZIP
provides IEEE class, font and figure assets. No research values were changed
by the selective language corrections. The original checker score is not a
score for this corrected merged file; rerun the portal check.

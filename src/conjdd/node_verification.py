"""Full-corpus fidelity verification of PortedNodeConformanceOracle
against the actual Node.js okf-conformance CLI -- closing the one
standing verification gap flagged repeatedly throughout this project
(every prior real-corpus result used the port; the real binary was
never available in any environment this project was developed in,
until now).

Batches every document for a given style into ONE bundle directory and
invokes the real validator CLI ONCE (matching okf-bench's own
kev_portability.py batching convention), not once per document --
1{,}713 separate Node process spawns per style would be prohibitively
slow; one spawn per style, processing all 1{,}713 files internally, is
what the CLI itself already supports (confirmed from its own JSON
report: each error entry carries its own `file`).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Iterable

from .render import render_frontmatter


def real_node_trigger_files(
    documents: dict[str, str],
    conformance_repo: Path,
    node_bin: str = "node",
) -> set[str]:
    """Write every (filename -> rendered frontmatter block) pair into one
    shared bundle, run the real okf-validate.mjs once, and return the set
    of filenames whose report carries an M2 error. Captures stdout via a
    real temp file, not a pipe: a bundle this large produces a JSON
    report bigger than a pipe buffer, confirmed directly (a full-corpus
    run hit a JSONDecodeError truncated at exactly the 64KiB pipe-buffer
    boundary before this was fixed here and in
    oracles.RealNodeConformanceOracle)."""
    validate_script = Path(conformance_repo) / "validator" / "okf-validate.mjs"
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp)
        for fname, rendered in documents.items():
            document = f"---\n{rendered}\n---\n\n# body\n"
            (bundle / fname).write_text(document, encoding="utf-8")

        with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as stdout_f:
            subprocess.run(
                [node_bin, str(validate_script), str(bundle), "--json"],
                stdout=stdout_f,
                stderr=subprocess.PIPE,
                text=True,
            )
            stdout_f.seek(0)
            output = stdout_f.read()

    report = json.loads(output)
    return {e["file"] for e in report.get("errors", []) if e.get("rule") == "M2"}


def verify_port_against_real_binary(
    records: Iterable[Any],
    tree_of: Callable[[Any], dict],
    ported_oracle,
    styles: Iterable[str],
    conformance_repo: Path,
    node_bin: str = "node",
    width: int = 80,
) -> dict[str, list[tuple[str, bool, bool]]]:
    """For each style, render every record, batch them through the real
    Node validator once, and compare against PortedNodeConformanceOracle's
    own per-document classification. Returns {style: [(filename, real,
    ported), ...]} for every disagreement found -- empty per style means
    exact fidelity confirmed for that style across the whole corpus, not
    just a sample."""
    records = list(records)
    mismatches: dict[str, list[tuple[str, bool, bool]]] = {}

    for style in styles:
        documents: dict[str, str] = {}
        for i, record in enumerate(records):
            tree = tree_of(record)
            documents[f"d{i:05d}.md"] = render_frontmatter(tree, style, width)

        real_trigger_files = real_node_trigger_files(documents, conformance_repo, node_bin)

        style_mismatches = []
        for fname, rendered in documents.items():
            real = fname in real_trigger_files
            ported = ported_oracle.triggers(rendered)
            if real != ported:
                style_mismatches.append((fname, real, ported))
        mismatches[style] = style_mismatches

    return mismatches

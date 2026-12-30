"""Oracles for all four independently implemented OKF consumers, plus the
conjunction combinator that makes this project's actual claimed
contribution (docs/research-plan.md Section 2) real rather than a
single-oracle minimizer with an aspirational docstring.

Two different interfaces, not accidentally: TriggerOracle.triggers(text)
answers "is this the specific bug being isolated" (currently only
Node's M2 defect); AcceptOracle.accepts(text) answers "does this consumer
accept the document at all," the more natural, symmetric notion for a
consumer that isn't the one whose specific defect is being targeted.
ConjunctiveOracle combines one TriggerOracle with a set of AcceptOracles
into the actual Section 2 shape-1 predicate: rejected by the target,
accepted by everyone else -- and exposes .triggers() so it's a drop-in
replacement for minimize()'s existing oracle parameter.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Protocol


class TriggerOracle(Protocol):
    def triggers(self, frontmatter_block: str, tree=None) -> bool: ...


class AcceptOracle(Protocol):
    def accepts(self, frontmatter_block: str) -> bool: ...


class TransportOracle(Protocol):
    """An AcceptOracle that also exposes its own parsed mapping -- needed
    for exact-transport comparison (Section 2 shape 2), not just
    accept/reject. RealRubyGemOracle and RealPythonReferenceOracle both
    satisfy this; RealRustToolkitOracle and the Node oracles don't (their
    CLIs don't expose a parsed mapping, matching OKF-Bench's own Methods:
    "Rust and Node contribute bundle-level acceptance results only")."""

    def accepts(self, frontmatter_block: str) -> bool: ...
    def parse(self, frontmatter_block: str) -> dict | None: ...


# Backward-compatible alias; existing code (minimize.py) only ever calls
# .triggers(), so this doesn't need to change.
Oracle = TriggerOracle


_KEY_RE = re.compile(r"^(\s*)([^\s#:][^:]*):(\s|$)")
_ITEM_RE = re.compile(r"^(\s*)-(\s|$)")


def _strip_quoted_and_comments(line: str) -> str:
    out: list[str] = []
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("\"", "'"):
            quote = ch
            continue
        if ch == "#" and (i == 0 or line[i - 1].isspace()):
            break
        out.append(ch)
    return "".join(out)


def _count_flow(s: str) -> tuple[bool, int]:
    depth = 0
    for ch in s:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if depth < 0:
            return False, depth
    return True, depth


def yaml_defect(block_lines: list[str]) -> str | None:
    """Line-for-line Python port of okf-conformance's yamlDefect (the sole
    source of its M2 "not parseable YAML" error; validator/okf-validate.mjs).
    Verified (2026-09-21) against the known hand-found minimal reproducer and
    against all 398 real documents in okf-bench's kev-portability-envelope-v2
    experiment, where it reproduced OKF-Bench's own reported per-condition
    error counts exactly (199/198/199/181/174/35/10/0/199/180/4). Not a
    substitute for the real binary in a final evaluation -- Section 5's
    known-answer test must confirm against the actual Node validator before
    any result is reported as evidence -- but faithful enough for algorithm
    development in an environment without a Node runtime.
    """
    flow_depth = 0
    block_scalar_indent: int | None = None
    last_struct_indent = -1

    for raw in block_lines:
        if raw.strip() == "":
            continue
        indent = len(re.match(r"^[ \t]*", raw).group(0))

        if block_scalar_indent is not None:
            if indent > block_scalar_indent:
                continue
            block_scalar_indent = None

        if flow_depth > 0:
            ok, flow_depth = _count_flow(_strip_quoted_and_comments(raw))
            if not ok:
                return "unbalanced `]` or `}` in frontmatter"
            continue

        if re.match(r"^\s*#", raw):
            continue
        if "\t" in re.match(r"^\s*", raw).group(0):
            return "tab character used for indentation"

        key = _KEY_RE.match(raw)
        item = _ITEM_RE.match(raw)
        if not key and not item:
            if indent > last_struct_indent:
                continue
            return f"line is neither a key, a list item, nor a comment: `{raw.strip()[:60]}`"
        last_struct_indent = indent

        value = _strip_quoted_and_comments(raw)
        value = re.sub(r"^\s*-\s*", "", value)
        value = re.sub(r"^[^:]*:\s*", "", value)
        value = value.strip()
        if re.match(r"^[|>][-+]?\d*$", value):
            block_scalar_indent = indent
            continue
        if value.startswith("[") or value.startswith("{"):
            ok, flow_depth = _count_flow(value)
            if not ok:
                return "unbalanced `]` or `}` in frontmatter"

    if flow_depth > 0:
        return "unterminated `[` or `{` in frontmatter"
    return None


class PortedNodeConformanceOracle:
    """Development stand-in oracle. See yaml_defect's docstring for its
    verification status."""

    def triggers(self, frontmatter_block: str, tree=None) -> bool:
        return yaml_defect(frontmatter_block.split("\n")) is not None


class RealNodeConformanceOracle:
    """The actual okf-conformance CLI (validator/okf-validate.mjs; verified
    CLI shape from source: `node okf-validate.mjs <bundle-dir> [--json]`,
    defaults to ./knowledge if the positional arg is omitted, exits
    process.exit(report.pass ? 0 : 1)). Requires a Node runtime and a local
    checkout at the pinned commit (see docs/upstream.md); this is the oracle
    that must be used before any result is reported as evidence.

    Checks specifically for an M2 rule error in the --json report, not raw
    exit code: the CLI's overall pass/fail reflects every rule it checks,
    but phi throughout this project's traces has always been "does the M2
    defect fire," not "does validation fail for any reason." A minimized
    document dropped down to one field can easily fail some unrelated rule
    (e.g. a missing required field) without that being the M2 bug at all;
    conflating the two would silently change what's being minimized.
    """

    def __init__(self, conformance_repo: Path, node_bin: str = "node"):
        if shutil.which(node_bin) is None:
            raise RuntimeError(
                f"{node_bin!r} not found on PATH; install Node or use "
                "PortedNodeConformanceOracle for development."
            )
        self.repo = conformance_repo
        self.node_bin = node_bin

    def triggers(self, frontmatter_block: str, tree=None) -> bool:
        import json
        import tempfile

        document = f"---\n{frontmatter_block}\n---\n\n# body\n"
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            (bundle / "doc.md").write_text(document, encoding="utf-8")
            # Capture stdout via a real temp file, not a pipe: the CLI can
            # emit a JSON report larger than a pipe buffer (confirmed
            # directly -- a full-corpus verification run against this same
            # CLI hit exactly this truncation, JSONDecodeError at the 64KiB
            # boundary, before this fix). Harmless for this class's normal
            # one-document-per-bundle usage, since those reports stay small,
            # but a real, documented risk (okf-bench's own kev_portability.py
            # hits the identical issue and works around it the same way)
            # worth closing here too rather than leaving latent.
            with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as stdout_f:
                subprocess.run(
                    [
                        self.node_bin,
                        str(self.repo / "validator" / "okf-validate.mjs"),
                        str(bundle),
                        "--json",
                    ],
                    stdout=stdout_f,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                stdout_f.seek(0)
                output = stdout_f.read()
            report = json.loads(output)
            return any(e.get("rule") == "M2" for e in report.get("errors", []))


class RealRustToolkitOracle:
    """The actual okf-toolkit Rust CLI (verified invocation from
    `okf --help` / `okf validate --help` against the prebuilt
    aarch64-apple-darwin binary in data/upstream/okf-toolkit-bin, not
    guessed): `okf validate --format json <bundle-dir>`, one JSON object
    with a `summary.errors` count and a `diagnostics` array. Accepts iff
    zero error-severity diagnostics -- matches Node's own accept/reject
    semantics (based on errors, not warnings), not raw exit code, for the
    same reason RealNodeConformanceOracle checks the JSON report rather
    than exit code: consistency across all four oracles' notion of
    "accepts" matters more here than any one CLI's own pass/fail framing.
    """

    def __init__(self, okf_bin: Path | str):
        self.okf_bin = str(okf_bin)
        if shutil.which(self.okf_bin) is None and not Path(self.okf_bin).exists():
            raise RuntimeError(f"okf-toolkit binary not found at {self.okf_bin!r}")

    def accepts(self, frontmatter_block: str) -> bool:
        import json
        import tempfile

        document = f"---\n{frontmatter_block}\n---\n\n# body\n"
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            (bundle / "doc.md").write_text(document, encoding="utf-8")
            result = subprocess.run(
                [self.okf_bin, "validate", "--format", "json", str(bundle)],
                capture_output=True,
                text=True,
            )
            report = json.loads(result.stdout)
            return report.get("summary", {}).get("errors", 1) == 0


class RealRubyGemOracle:
    """The actual serradura/okf-gem Ruby library, via
    tools/okf_gem_exact_transport.rb (okf-bench's own batch script;
    reused rather than reimplemented, matching this project's stated
    dependency relationship to okf-bench). Parses with the gem's own
    OKF::Markdown::Frontmatter.parse, not its CLI (which only exposes a
    curated projection) -- one process per accepts() call, matching how
    the existing validators are already invoked once per document."""

    def __init__(self, gem_lib_dir: Path | str, script_path: Path | str, ruby_bin: str = "ruby"):
        if shutil.which(ruby_bin) is None:
            raise RuntimeError(f"{ruby_bin!r} not found on PATH")
        self.gem_lib_dir = str(gem_lib_dir)
        self.script_path = str(script_path)
        self.ruby_bin = ruby_bin

    def accepts(self, frontmatter_block: str) -> bool:
        return self.parse(frontmatter_block) is not None

    def parse(self, frontmatter_block: str) -> dict | None:
        """The gem's own parsed frontmatter mapping, or None if it rejects
        the document. Exposes what accepts() alone can't: the actual
        parsed VALUES, needed to check exact transport (Section 2 shape 2),
        not just acceptance."""
        import json
        import tempfile

        document = f"---\n{frontmatter_block}\n---\n\n# body\n"
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            (bundle / "doc.md").write_text(document, encoding="utf-8")
            result = subprocess.run(
                [self.ruby_bin, self.script_path, self.gem_lib_dir, str(bundle)],
                capture_output=True,
                text=True,
            )
            line = result.stdout.strip().splitlines()[0] if result.stdout.strip() else "{}"
            report = json.loads(line)
            return report.get("frontmatter") if report.get("ok") else None


class RealPythonReferenceOracle:
    """The actual upstream OKF Python reference parser
    (open-knowledge-format/src/reference_agent/bundle/document.py),
    imported directly the same way okf_bench.kev_portability's own
    load_reference_parser does -- not reimplemented, and not a subprocess
    like the other three (it's a plain Python module already in-process)."""

    def __init__(self, okf_spec_repo: Path):
        import importlib.util
        import sys

        source = Path(okf_spec_repo) / "src" / "reference_agent" / "bundle" / "document.py"
        spec = importlib.util.spec_from_file_location("okf_reference_document", source)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load reference parser from {source}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        self._module = module

    def accepts(self, frontmatter_block: str) -> bool:
        return self.parse(frontmatter_block) is not None

    def parse(self, frontmatter_block: str) -> dict | None:
        """The reference parser's own parsed frontmatter mapping, or None
        if it rejects the document. See RealRubyGemOracle.parse's
        docstring for why this exists alongside accepts()."""
        document = f"---\n{frontmatter_block}\n---\n\nbody\n"
        try:
            return self._module.OKFDocument.parse(document).frontmatter
        except self._module.OKFDocumentError:
            return None


class ConjunctiveOracle:
    """The actual Section 2 shape-1 predicate: rejected by the target
    (a TriggerOracle -- currently only Node's M2 defect), accepted by
    every other named consumer (AcceptOracles). Exposes .triggers() so
    it's a drop-in replacement for minimize()'s oracle parameter -- the
    search code doesn't need to know it's now querying four consumers
    instead of one.

    This is what makes conjunctive minimization real rather than
    aspirational: a document that used to look "minimal" against Node
    alone can silently stop being a valid conjunctive counterexample once
    checked against the others (found on real data, docs/research-plan.md
    Section 9 -- dropping the `type` field doesn't affect Node's M2 check
    but does trip okf-toolkit's separate required-field rule)."""

    def __init__(self, target: TriggerOracle, controls: dict[str, AcceptOracle]):
        self.target = target
        self.controls = controls

    def triggers(self, frontmatter_block: str, tree=None) -> bool:
        if not self.target.triggers(frontmatter_block):
            return False
        return all(oracle.accepts(frontmatter_block) for oracle in self.controls.values())

    def diagnose(self, frontmatter_block: str) -> dict[str, bool]:
        """Per-oracle breakdown, for when triggers() is False and it's not
        obvious which control oracle broke the conjunction."""
        return {
            "target_triggers": self.target.triggers(frontmatter_block),
            **{name: oracle.accepts(frontmatter_block) for name, oracle in self.controls.items()},
        }


def exact_transport_match(original, parsed) -> bool:
    """Recursive, type-sensitive equality between the tree a document was
    built from and what a consumer's own parser returned for the rendered
    text. Matches OKF-Bench's own exact-transport definition (its Eqs.
    9-12, cited rather than redefined per docs/research-plan.md Section
    3): X_{c,k,j} = 1{G_j(z) = z}, equality recursive and type sensitive.

    type(original) != type(parsed) deliberately precedes any value
    comparison: Python's bool is a subclass of int, so True == 1 is True
    at the language level, which would silently treat a YAML boolean/
    integer type mismatch as a match if this checked value equality alone.
    """
    if type(original) is not type(parsed):
        return False
    if isinstance(original, dict):
        if set(original.keys()) != set(parsed.keys()):
            return False
        return all(exact_transport_match(original[k], parsed[k]) for k in original)
    if isinstance(original, list):
        if len(original) != len(parsed):
            return False
        return all(exact_transport_match(a, b) for a, b in zip(original, parsed))
    return original == parsed


class TransportMismatchOracle:
    """The actual Section 2 shape-2 predicate: accepted by every named
    consumer, but the target consumer's own parsed-back mapping does not
    exactly match what the document was built from -- a silent data-loss
    bug, not a rejection. Unlike ConjunctiveOracle (shape 1), this needs
    the original tree at comparison time, not just the rendered text
    (see minimize.py's triggers() closure, which now passes both).

    controls here are AcceptOracles that must all accept (structural
    acceptance is required for every consumer, including the target
    itself -- a rejection isn't a transport failure, it's a shape-1 case).
    match_controls are named parsing oracles whose OWN transport must
    still succeed, to isolate the target's failure as consumer-specific
    rather than a property of the encoding itself -- optional, since
    Section 2 only requires "fails for one of them," but a mismatch that's
    universal across every mapping-exposing consumer is a much weaker,
    less interesting finding than one that's specific to a single
    implementation."""

    def __init__(
        self,
        target: TransportOracle,
        controls: dict[str, AcceptOracle],
        match_controls: dict[str, TransportOracle] | None = None,
    ):
        self.target = target
        self.controls = controls
        self.match_controls = match_controls or {}

    def triggers(self, frontmatter_block: str, tree=None) -> bool:
        if tree is None:
            raise ValueError("TransportMismatchOracle requires the original tree")
        if not self.target.accepts(frontmatter_block):
            return False
        if not all(oracle.accepts(frontmatter_block) for oracle in self.controls.values()):
            return False
        parsed = self.target.parse(frontmatter_block)
        if parsed is None or exact_transport_match(tree, parsed):
            return False
        for oracle in self.match_controls.values():
            other_parsed = oracle.parse(frontmatter_block)
            if other_parsed is None or not exact_transport_match(tree, other_parsed):
                return False
        return True

    def diagnose(self, frontmatter_block: str, tree) -> dict:
        parsed = self.target.parse(frontmatter_block)
        result = {
            "target_accepts": self.target.accepts(frontmatter_block),
            "target_parsed": parsed,
            "target_matches": parsed is not None and exact_transport_match(tree, parsed),
            **{name: oracle.accepts(frontmatter_block) for name, oracle in self.controls.items()},
        }
        for name, oracle in self.match_controls.items():
            other_parsed = oracle.parse(frontmatter_block)
            result[f"{name}_matches"] = other_parsed is not None and exact_transport_match(tree, other_parsed)
        return result


class DecisionMismatchOracle:
    """The actual Section 2 shape-3 predicate: accepted by every named
    consumer, exact transport holds (unlike shape 2 -- the data itself is
    parsed losslessly), yet a downstream DECISION computed from the parsed
    record differs depending on when it's evaluated. Isolates an
    application-semantics bug, not a parsing bug: two observers who both
    parse the identical document correctly can still act on it
    differently, because the decision function reads an exogenous input
    (an observation date) that the document itself doesn't carry.

    decision_fn is OKF-Bench's own five-part KEV decision vector
    (okf_bench.kev_portability.decision -- reused, not reimplemented,
    same convention as render_frontmatter's relationship to
    kev_portability elsewhere in this project): member, due_state (a
    three-way not_due/due_today/overdue comparison against `dueDate`),
    forensic_triage, ransomware_use, and a sha256 of the NFC-normalized
    requiredAction text. Only due_state is observation-sensitive; the
    other four fields are pure functions of the record and can't produce
    a shape-3 trigger on their own.

    Unlike ConjunctiveOracle/TransportMismatchOracle, this predicate
    doesn't compare two different PARSERS against each other -- one
    target parser and its own two decision evaluations, at two given
    observation dates, is enough to isolate the bug. Kept a single
    target (rather than per-consumer decision divergence) because
    decision() only has one real implementation (Python, OKF-Bench's
    own) to call -- there's no second independently-implemented decision
    function in this environment to disagree with it."""

    def __init__(
        self,
        target: TransportOracle,
        controls: dict[str, AcceptOracle],
        observation_a,
        observation_b,
        decision_fn,
        record_key: str = "x_cisa_kev",
    ):
        self.target = target
        self.controls = controls
        self.observation_a = observation_a
        self.observation_b = observation_b
        self.decision_fn = decision_fn
        self.record_key = record_key

    def _decisions(self, frontmatter_block: str, tree):
        if not self.target.accepts(frontmatter_block):
            return None
        if not all(oracle.accepts(frontmatter_block) for oracle in self.controls.values()):
            return None
        parsed = self.target.parse(frontmatter_block)
        if parsed is None or not exact_transport_match(tree, parsed):
            return None
        record = parsed.get(self.record_key)
        if record is None:
            return None
        try:
            return self.decision_fn(record, self.observation_a), self.decision_fn(record, self.observation_b)
        except (KeyError, ValueError, TypeError):
            # A minimizer candidate can drop a field decision_fn requires
            # (KeyError: record["dueDate"]/record["requiredAction"] use
            # direct indexing, not .get()), shrink dueDate below a valid
            # ISO date (ValueError: date.fromisoformat), or shrink
            # requiredAction down to a YAML empty scalar that parses back
            # as None rather than "" (TypeError:
            # unicodedata.normalize(str, None)) -- none of these are a
            # trigger, they're invalid candidates, same as any other
            # oracle rejecting malformed input.
            return None

    def triggers(self, frontmatter_block: str, tree=None) -> bool:
        if tree is None:
            raise ValueError("DecisionMismatchOracle requires the original tree")
        decisions = self._decisions(frontmatter_block, tree)
        if decisions is None:
            return False
        d_a, d_b = decisions
        return d_a != d_b

    def diagnose(self, frontmatter_block: str, tree) -> dict:
        decisions = self._decisions(frontmatter_block, tree)
        return {
            "target_accepts": self.target.accepts(frontmatter_block),
            **{name: oracle.accepts(frontmatter_block) for name, oracle in self.controls.items()},
            "decision_a": decisions[0] if decisions else None,
            "decision_b": decisions[1] if decisions else None,
            "differ": decisions is not None and decisions[0] != decisions[1],
        }

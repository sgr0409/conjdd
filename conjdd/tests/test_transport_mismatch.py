"""The actual Section 2 shape-2 predicate: accepted by every named consumer,
but the target consumer's own parsed-back mapping doesn't exactly match what
the document was built from -- a silent data-loss bug, not a rejection.

Skipped entirely if any of the real tools this needs isn't available, same
convention as test_conjunctive_oracle.py.
"""

from __future__ import annotations

import copy
import datetime
import json
import shutil
import subprocess
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"
RUST_BIN = UP / "okf-toolkit-bin" / "okft-aarch64-apple-darwin" / "okf"
GEM_SCRIPT = BENCH / "tools" / "okf_gem_exact_transport.rb"
SPEC_REPO = UP / "open-knowledge-format"


def _find_ruby_gem_lib_dir() -> Path | None:
    if shutil.which("gem") is None:
        return None
    result = subprocess.run(["gem", "which", "okf"], capture_output=True, text=True)
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return Path(result.stdout.strip()).parent


GEM_LIB_DIR = _find_ruby_gem_lib_dir()

_missing = [
    name
    for name, present in [
        ("okf-bench KEV data checkout", KEV_CATALOG.exists()),
        ("okf-toolkit Rust binary", RUST_BIN.exists()),
        ("ruby", shutil.which("ruby") is not None),
        ("okf gem", GEM_LIB_DIR is not None),
        ("okf-gem exact-transport script", GEM_SCRIPT.exists()),
        ("open-knowledge-format reference parser checkout", SPEC_REPO.exists()),
    ]
    if not present
]


def _load_snapshot():
    from okf_bench.kev_portability import Snapshot

    data = json.loads(KEV_CATALOG.read_text())
    records = data["vulnerabilities"]
    return {r["cveID"]: r for r in records}, Snapshot(
        commit="local",
        blob="local",
        source_sha256="local",
        catalog_version=data.get("catalogVersion", "1.0"),
        released=datetime.date.today().isoformat(),
        records=tuple(records),
    )


def _build_transport_mismatch_oracle():
    from conjdd.oracles import (
        RealPythonReferenceOracle,
        RealRubyGemOracle,
        RealRustToolkitOracle,
        TransportMismatchOracle,
    )

    ruby = RealRubyGemOracle(GEM_LIB_DIR, GEM_SCRIPT)
    rust = RealRustToolkitOracle(RUST_BIN)
    python = RealPythonReferenceOracle(SPEC_REPO)
    return TransportMismatchOracle(
        target=ruby,
        controls={"rust": rust},
        match_controls={"python": python},
    )


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class TransportMismatchOracleTests(unittest.TestCase):
    def test_ruby_strips_commas_from_plain_integer_looking_scalars(self):
        """Root cause verified from source, not guessed: Ruby's Psych
        (psych/scalar_scanner.rb, parse_int) does
        string.gsub(/[,_]/, '') before checking the integer regex --
        stripping commas the same way it strips underscore digit-group
        separators (Ruby's own '1_000' convention), then calling
        Integer(string) on what's left. Python's PyYAML resolver has no
        such step. A bare plain scalar like '2,' -- all digits plus a
        trailing comma, unquoted -- silently becomes the integer 2 in
        Ruby's parsed mapping while staying the string '2,' everywhere
        else, including the document's own original tree."""
        oracle = _build_transport_mismatch_oracle()
        tree = {"type": "d", "notes": "2,"}
        block = "type: d\nnotes: 2,"

        self.assertTrue(oracle.triggers(block, tree=tree))
        diagnosis = oracle.diagnose(block, tree)
        self.assertTrue(diagnosis["target_accepts"])
        self.assertEqual(diagnosis["target_parsed"], {"type": "d", "notes": 2})
        self.assertFalse(diagnosis["target_matches"])
        self.assertTrue(diagnosis["rust"])
        self.assertTrue(diagnosis["python_matches"])

    def test_true_transport_mismatch_minimum(self):
        """Minimized from a real trigger: CVE-2024-44309's real `notes`
        field is a comma-separated list of Apple support-article URLs
        (.../en-us/121752, .../en-us/121753, ...) -- ordinary human-written
        prose, not a contrived edge case, that happens to contain the
        digits-then-comma substring pattern that trips Ruby's separator
        stripping. Starting from that real field truncated to its own
        real '121752,' substring (still verbatim real KEV content, just
        shortened -- exactly what character-level ddmin shrinking
        converges toward anyway) and minimizing under plain style (the
        bug needs an *unquoted* scalar; single/double-quoted styles
        quote-protect the value and never expose Psych's resolver to it
        at all) converges to exactly 17 characters."""
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize

        by_cve, snap = _load_snapshot()
        tree = frontmatter(by_cve["CVE-2024-44309"], snap)
        tree = copy.deepcopy(tree)
        self.assertIn("121752,", tree["x_cisa_kev"]["notes"], "real field must contain the real substring")
        tree["x_cisa_kev"]["notes"] = "121752,"

        oracle = _build_transport_mismatch_oracle()
        result = minimize(tree, "plain", 80, oracle, max_oracle_calls=20000)
        final = result.rendered("plain", 80)

        self.assertTrue(oracle.triggers(final, tree=result.tree), "must remain a valid transport-mismatch counterexample")
        self.assertEqual(len(final), 17, f"expected the verified transport-mismatch floor, got {len(final)} chars: {final!r}")

        diagnosis = oracle.diagnose(final, result.tree)
        self.assertTrue(diagnosis["target_accepts"])
        self.assertFalse(diagnosis["target_matches"])
        self.assertTrue(diagnosis["rust"])
        self.assertTrue(diagnosis["python_matches"])


if __name__ == "__main__":
    unittest.main()

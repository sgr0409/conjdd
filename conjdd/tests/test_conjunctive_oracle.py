"""The actual Section 2 shape-1 predicate, not a single-oracle stand-in:
rejected by Node (okf-conformance), accepted by okf-toolkit (Rust),
okf-gem (Ruby), and the Python reference parser, checked together.

Skipped entirely if any of the three real consumer tools this needs isn't
available in the current environment -- unlike the Node oracle (no runtime
available anywhere this project has been developed so far), Rust, Ruby,
and Python reference all happen to be genuinely runnable here, so this
uses the real binaries/libraries directly, not ports. If that ever stops
being true elsewhere, the skip conditions below make that visible as a
skipped test, not a silent pass or a crash.
"""

from __future__ import annotations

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
    """Resolve the installed okf gem's lib/ dir via `gem which okf` rather
    than hardcoding a Ruby-version-specific path (e.g.
    ~/.gem/ruby/2.6.0/gems/okf-2.2.0/lib), which won't generalize across
    machines or Ruby versions."""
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


def _build_conjunctive_oracle():
    from conjdd.oracles import (
        ConjunctiveOracle,
        PortedNodeConformanceOracle,
        RealPythonReferenceOracle,
        RealRubyGemOracle,
        RealRustToolkitOracle,
    )

    target = PortedNodeConformanceOracle()
    controls = {
        "rust": RealRustToolkitOracle(RUST_BIN),
        "ruby": RealRubyGemOracle(GEM_LIB_DIR, GEM_SCRIPT),
        "python": RealPythonReferenceOracle(SPEC_REPO),
    }
    return ConjunctiveOracle(target, controls)


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class ConjunctiveOracleTests(unittest.TestCase):
    def test_single_oracle_minimal_is_not_a_valid_conjunctive_counterexample(self):
        """The 19-character result from the single-oracle (Node-only)
        minimizer -- docs/research-plan.md Section 9's verified true floor
        for that narrower question -- turns out to not even be a valid
        conjunctive counterexample: okf-toolkit rejects it too, via its own
        unrelated required-field rule (`okf-type`, missing `type`), which
        the single-oracle search had no way to know about or avoid. This is
        the concrete demonstration of why conjunctive minimization is a
        different problem, not just a slower version of the same one."""
        conj = _build_conjunctive_oracle()
        previous_single_oracle_minimal = "notes: '\n\n  F:\n\n  '"

        self.assertFalse(conj.triggers(previous_single_oracle_minimal))
        diagnosis = conj.diagnose(previous_single_oracle_minimal)
        self.assertTrue(diagnosis["target_triggers"], "Node should still reject via M2")
        self.assertFalse(diagnosis["rust"], "okf-toolkit should reject this via its own rule")
        self.assertTrue(diagnosis["ruby"])
        self.assertTrue(diagnosis["python"])

    def test_true_conjunctive_minimum(self):
        """Re-minimizing CVE-2008-4128 against the real four-oracle
        conjunction (not the single Node oracle) converges to 29 characters
        -- larger than the invalid 19-character single-oracle result,
        because it now has to keep something that satisfies okf-toolkit's
        required-field rule too. Pinned exactly for the same reason the
        single-oracle floor is pinned: this number is what the
        hoist_field/exhaustive_1_minimize machinery plus the new
        ConjunctiveOracle combinator were built to reach together."""
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize

        by_cve, snap = _load_snapshot()
        tree = frontmatter(by_cve["CVE-2008-4128"], snap)
        conj = _build_conjunctive_oracle()

        result = minimize(tree, "single_quoted", 80, conj, max_oracle_calls=20000)
        final = result.rendered("single_quoted", 80)

        self.assertTrue(conj.triggers(final), "must remain a valid conjunctive counterexample")
        self.assertEqual(len(final), 29, f"expected the verified conjunctive floor, got {len(final)} chars: {final!r}")

        diagnosis = conj.diagnose(final)
        self.assertTrue(diagnosis["target_triggers"])
        self.assertTrue(diagnosis["rust"])
        self.assertTrue(diagnosis["ruby"])
        self.assertTrue(diagnosis["python"])


if __name__ == "__main__":
    unittest.main()

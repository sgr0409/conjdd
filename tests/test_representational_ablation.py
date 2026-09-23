"""The representational-claim ablation as a pinned regression test, not
just a one-off benchmark run (docs/research-plan.md Section 9;
benchmarks/representational_ablation.py has the full methodology
docstring). Confirms the numbers reported in conjdd-paper's manuscript.tex
(the new ablation section answering "isn't this just ddmin handed a
compound boolean test function") stay real and reproducible, the same way
every other headline number in this project is pinned once its mechanism
is understood and verified.

Both conjdd.ddmin.ddmin and the real oracle chains involved are fully
deterministic, so exact character counts and call counts are pinned
tightly, not bounded loosely -- a regression here (a different final size,
a different call count, or the fidelity check suddenly passing) means
either the search primitives changed or this ablation's own premise needs
re-checking, and either way silent tolerance would be the wrong response.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO.parents[0] / "okf-bench"
UP = BENCH / "data" / "upstream"
KEV_CATALOG = UP / "kev-data" / "known_exploited_vulnerabilities.json"
RUST_BIN = UP / "okf-toolkit-bin" / "okft-aarch64-apple-darwin" / "okf"
GEM_SCRIPT = BENCH / "tools" / "okf_gem_exact_transport.rb"
SPEC_REPO = UP / "open-knowledge-format"
NODE_BIN = REPO / ".tools" / "node" / "bin" / "node"
NODE_MODULES_DIR = REPO / ".tools" / "toml-node"

sys.path.insert(0, str(BENCH / "src"))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "benchmarks"))


def _gem_lib_dir() -> Path | None:
    if shutil.which("gem") is None:
        return None
    result = subprocess.run(["gem", "which", "okf"], capture_output=True, text=True)
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return Path(result.stdout.strip()).parent


def _ruby_has_tomlrb() -> bool:
    if shutil.which("ruby") is None:
        return False
    result = subprocess.run(["ruby", "-e", "require 'tomlrb'"], capture_output=True)
    return result.returncode == 0


GEM_LIB_DIR = _gem_lib_dir()

_okf_missing = [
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

_toml_missing = [
    name
    for name, present in [
        ("ruby", shutil.which("ruby") is not None),
        ("tomlrb gem", _ruby_has_tomlrb()),
        ("vendored Node runtime (.tools/node)", NODE_BIN.exists()),
        ("smol-toml (.tools/toml-node/node_modules)", (NODE_MODULES_DIR / "node_modules" / "smol-toml").exists()),
    ]
    if not present
]
try:
    import tomllib as _tomllib  # noqa: F401
except ImportError:
    _toml_missing.append("tomllib (Python >= 3.11)")


@unittest.skipIf(_okf_missing, f"requires: {', '.join(_okf_missing)}")
class OkfRepresentationalAblationTests(unittest.TestCase):
    def test_naive_flat_ddmin_finds_a_structurally_unfaithful_result(self):
        """On the paper's own flagship real bug, naive flat-text ddmin
        actually reaches a *smaller* raw character count than the
        tree-based pipeline (19 vs. 29) -- but only by splicing a
        fragment of the real document's quoted scalar into a new,
        one-character mapping key ('e') that never existed anywhere in
        the source document. Smaller by the crude metric, not a faithful
        reduction of the real document by the metric that actually
        matters for a debugging counterexample: does it still correspond
        to the document's real fields."""
        from representational_ablation import okf_case

        case = okf_case(max_oracle_calls=1000)

        self.assertEqual(case["tree_based_chars"], 29)
        self.assertEqual(case["naive_chars"], 19)
        self.assertTrue(case["naive_converged"], "ddmin's own grid search should reach a real fixed point")
        self.assertGreater(
            case["naive_calls"], case["tree_based_calls"],
            "naive flat search should need more oracle calls despite the smaller result",
        )
        fidelity = case["naive_fidelity"]
        self.assertTrue(fidelity["parses"])
        self.assertFalse(fidelity["faithful"], "naive result should contain at least one invented key")
        self.assertEqual(fidelity["invented_keys"], ["e"])


@unittest.skipIf(_toml_missing, f"requires: {', '.join(_toml_missing)}")
class TomlRepresentationalAblationTests(unittest.TestCase):
    def test_naive_flat_ddmin_is_both_larger_and_unfaithful(self):
        """On the TOML generalization target, naive flat-text ddmin loses
        on every axis at once: larger final result (49 vs. 37 chars),
        over 42x the oracle calls (674 vs. 16), and every single key in
        its result (all 8 of them) is a byte-level fragment that never
        existed in the original document -- not a partial win on one
        axis, traded against a loss on another, the way the OKF case is."""
        from representational_ablation import toml_case

        case = toml_case(max_oracle_calls=2000)

        self.assertEqual(case["tree_based_chars"], 37)
        self.assertEqual(case["tree_based_calls"], 16)
        self.assertEqual(case["naive_chars"], 49)
        self.assertGreater(case["naive_chars"], case["tree_based_chars"])
        self.assertTrue(case["naive_converged"])
        self.assertGreater(case["naive_calls"], 40 * case["tree_based_calls"])

        fidelity = case["naive_fidelity"]
        self.assertTrue(fidelity["parses"])
        self.assertFalse(fidelity["faithful"])
        self.assertEqual(len(fidelity["invented_keys"]), len(fidelity["found_keys"]),
                          "every key the naive result contains should be invented, none real")


if __name__ == "__main__":
    unittest.main()

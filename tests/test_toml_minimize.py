"""Section 5's third generalization target (docs/research-plan.md):
TOML, applied specifically to answer the "N=2, how do you know this
generalizes" question a two-target evaluation invites. Real trigger:
Node's `smol-toml` wrongly rejects a valid int64-range integer that
Python `tomllib` and Ruby `tomlrb` both correctly accept, traced to
`Number.isSafeInteger` in smol-toml's own source (see
toml_oracles.NodeSmolTomlOracle's docstring) -- a real, principled
JavaScript-ecosystem limitation, not a contrived edge case, and the
official `toml-test` conformance suite's own comment on this exact test
case ("int64 'should' be supported, but is not mandatory") confirms
it's a known, real interoperability hazard, not an invented one.

Unlike the JSON Schema generalization, this one needed no new search
loop: minimize.minimize's `render_fn` parameter (added for exactly this
reason) reuses the entire fixed-profile search unchanged, not just the
generic operators and ddmin core -- this domain has one tree, like
OKF's, not two correlated ones like JSON Schema's schema+instance.
"""

from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

NODE_BIN = Path(__file__).resolve().parents[1] / ".tools" / "node" / "bin" / "node"
NODE_MODULES_DIR = Path(__file__).resolve().parents[1] / ".tools" / "toml-node"


def _ruby_has_tomlrb() -> bool:
    if shutil.which("ruby") is None:
        return False
    result = subprocess.run(["ruby", "-e", "require 'tomlrb'"], capture_output=True)
    return result.returncode == 0


_missing = [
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
    _missing.append("tomllib (Python >= 3.11)")


def _build_oracle():
    from conjdd.oracles import ConjunctiveOracle
    from conjdd.toml_oracles import NodeSmolTomlOracle, PythonTomllibOracle, RubyTomlrbOracle

    target = NodeSmolTomlOracle(str(NODE_BIN), str(NODE_MODULES_DIR))
    controls = {
        "python_tomllib": PythonTomllibOracle(),
        "ruby_tomlrb": RubyTomlrbOracle(),
    }
    return ConjunctiveOracle(target, controls)


# Realistic: an application config file (a billing service's), the kind
# a real project would check into source control, with a large
# monotonically-increasing invoice-id counter surrounded by ordinary
# metadata -- not the test suite's own two-line synthetic example.
_REALISTIC_TREE = {
    "title": "billing-service config",
    "owner": "platform-team",
    "environment": "production",
    "server": {"host": "0.0.0.0", "port": 8443, "max_connections": 10000},
    "billing": {"currency": "USD", "last_invoice_id": 9223372036854775807, "tax_rate": 0.0825},
    "features": {"enabled": ["invoicing", "refunds", "webhooks"]},
}


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class TomlMinimizeTests(unittest.TestCase):
    def test_realistic_config_triggers(self):
        from conjdd.toml_render import render_toml

        oracle = _build_oracle()
        rendered = render_toml(_REALISTIC_TREE, "canonical", 80)
        self.assertTrue(oracle.triggers(rendered, tree=_REALISTIC_TREE))
        diagnosis = oracle.diagnose(rendered)
        self.assertTrue(diagnosis["target_triggers"], "smol-toml should wrongly reject the int64 invoice id")
        self.assertTrue(diagnosis["python_tomllib"])
        self.assertTrue(diagnosis["ruby_tomlrb"])

    def test_true_minimum(self):
        """Minimizing the realistic composite config strips away every
        field not load-bearing for the disagreement -- title, owner,
        environment, the entire server section, billing's other two
        fields, and the entire features section -- converging to
        exactly the one key/value pair that triggers it. Deterministic
        across repeated runs. Reuses minimize.minimize's search loop
        completely unmodified via its render_fn parameter, not a
        format-specific reimplementation of the search."""
        from conjdd.minimize import minimize
        from conjdd.toml_render import render_toml

        oracle = _build_oracle()
        result = minimize(
            _REALISTIC_TREE, "canonical", 80, oracle, max_oracle_calls=20_000, render_fn=render_toml
        )
        final = result.rendered("canonical", 80)

        self.assertTrue(oracle.triggers(final, tree=result.tree), "must remain a valid counterexample")
        self.assertEqual(final, "last_invoice_id = 9223372036854775807")
        self.assertEqual(len(final), 37)
        self.assertEqual(result.oracle_calls, 16)

        diagnosis = oracle.diagnose(final)
        self.assertTrue(diagnosis["target_triggers"])
        self.assertTrue(diagnosis["python_tomllib"])
        self.assertTrue(diagnosis["ruby_tomlrb"])


if __name__ == "__main__":
    unittest.main()

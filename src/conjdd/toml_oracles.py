"""Oracles for a third, independent target format (docs/research-plan.md
Section 5): TOML, with three genuinely independent, actually installed
and runnable implementations -- Python `tomllib` (the standard-library
parser, based on the well-regarded `tomli` project), Ruby `tomlrb`
(pure Ruby, no native extensions), and Node.js `smol-toml` (a modern,
actively maintained JS implementation, via the Node runtime vendored
for the Node-port verification work). All three are checked against
the official `toml-test` conformance suite (docs/upstream.md) before
trusting any of them as a control.

Reuses oracles.ConjunctiveOracle directly, unmodified: this domain's
predicate is TOML's own analog of Section 2 shape 1 (target wrongly
rejects a document every control accepts), and ConjunctiveOracle's
signature (`accepts`/`triggers` over a single rendered-text block) was
already exactly this shape -- no domain-specific combinator needed here,
unlike JSON Schema's own two-tree ConjunctiveSchemaOracle.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


class PythonTomllibOracle:
    """The standard-library parser (Python >= 3.11)."""

    def accepts(self, text: str) -> bool:
        import tomllib

        try:
            tomllib.loads(text)
            return True
        except tomllib.TOMLDecodeError:
            return False


class RubyTomlrbOracle:
    """Pure Ruby, no native extensions -- shelled out, one process per
    call, same convention as this project's other Ruby oracles."""

    def __init__(self, ruby_bin: str = "ruby"):
        if shutil.which(ruby_bin) is None:
            raise RuntimeError(f"{ruby_bin!r} not found on PATH")
        self.ruby_bin = ruby_bin

    _SCRIPT = """
require "tomlrb"
input = STDIN.read
begin
  Tomlrb.parse(input)
  puts "true"
rescue
  puts "false"
end
"""

    def accepts(self, text: str) -> bool:
        result = subprocess.run(
            [self.ruby_bin, "-e", self._SCRIPT], input=text, capture_output=True, text=True
        )
        return result.stdout.strip() == "true"


class NodeSmolTomlOracle:
    """The target for this domain's real trigger: `smol-toml`, a modern
    JS TOML parser. It's not non-compliant in any general sense --
    verified against the official conformance suite (docs/upstream.md)
    it agrees with the other two implementations on the overwhelming
    majority of cases, including nearly everything the older,
    unmaintained `toml` PyPI package gets wrong. Its one real,
    source-verified divergence (js_oracles-style root cause, not
    guessed): `dist/extract.js` checks `Number.isSafeInteger(val)`
    before accepting an integer literal, and rejects with "integer
    value cannot be represented losslessly" outside that range --
    JavaScript's native `Number` type cannot exactly represent integers
    beyond +/-(2**53 - 1), a real, principled design choice (reject
    rather than silently truncate), but one Python's and Ruby's
    arbitrary-precision integers have no need for at all."""

    def __init__(self, node_bin: Path | str, node_modules_dir: Path | str):
        self.node_bin = str(node_bin)
        self.node_modules_dir = str(node_modules_dir)

    _SCRIPT = """
const { parse } = require(process.env.NODE_MODULES_DIR + "/node_modules/smol-toml");
const fs = require("fs");
const text = fs.readFileSync(0, "utf8");
try {
  parse(text);
  console.log("true");
} catch (e) {
  console.log("false");
}
"""

    def accepts(self, text: str) -> bool:
        import os

        env = dict(os.environ)
        env["NODE_MODULES_DIR"] = self.node_modules_dir
        result = subprocess.run(
            [self.node_bin, "-e", self._SCRIPT], input=text, capture_output=True, text=True, env=env
        )
        return result.stdout.strip() == "true"

    def triggers(self, text: str, tree: Any = None) -> bool:
        """Matches oracles.TriggerOracle's protocol directly, so this
        oracle can be used as ConjunctiveOracle's `target` unmodified:
        "triggers" here means "wrongly rejects" (the reject-disagreement
        shape), not "wrongly accepts" the way the OKF M2 defect's own
        target oracle means it -- the direction differs by domain, the
        interface doesn't have to."""
        return not self.accepts(text)

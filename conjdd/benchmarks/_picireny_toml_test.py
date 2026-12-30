"""Interestingness test that picireny invokes once per candidate file:
exit 0 iff the candidate triggers the TOML three-oracle conjunction
(smol-toml rejects, tomllib and tomlrb accept) -- the same
ConjunctiveOracle the tree-based minimize() uses for this target.

Every invocation appends one line to $CONJDD_CALL_LOG, so the driver
(benchmarks/hdd_baseline.py) counts the oracle calls picireny actually
made, after its own result cache.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from conjdd.oracles import ConjunctiveOracle  # noqa: E402
from conjdd.toml_oracles import (  # noqa: E402
    NodeSmolTomlOracle,
    PythonTomllibOracle,
    RubyTomlrbOracle,
)


def main() -> int:
    text = Path(sys.argv[1]).read_text()
    with open(os.environ["CONJDD_CALL_LOG"], "a") as log:
        log.write("1\n")
    oracle = ConjunctiveOracle(
        NodeSmolTomlOracle(REPO / ".tools" / "node" / "bin" / "node", REPO / ".tools" / "toml-node"),
        {"python_tomllib": PythonTomllibOracle(), "ruby_tomlrb": RubyTomlrbOracle()},
    )
    return 0 if oracle.triggers(text) else 1


if __name__ == "__main__":
    sys.exit(main())

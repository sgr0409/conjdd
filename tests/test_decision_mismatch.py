"""The actual Section 2 shape-3 predicate: accepted by every named
consumer, exact transport holds, yet OKF-Bench's own five-part KEV
decision vector (kev_portability.decision) differs depending on when it's
evaluated -- isolates an application-semantics bug, not a parsing bug.

Skipped entirely if any of the real tools this needs isn't available,
same convention as test_conjunctive_oracle.py / test_transport_mismatch.py.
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
SPEC_REPO = UP / "open-knowledge-format"

_missing = [
    name
    for name, present in [
        ("okf-bench KEV data checkout", KEV_CATALOG.exists()),
        ("okf-toolkit Rust binary", RUST_BIN.exists()),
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


def _build_decision_mismatch_oracle(observation_a, observation_b):
    from okf_bench.kev_portability import decision
    from conjdd.oracles import DecisionMismatchOracle, RealPythonReferenceOracle, RealRustToolkitOracle

    python_oracle = RealPythonReferenceOracle(SPEC_REPO)
    rust = RealRustToolkitOracle(RUST_BIN)
    return DecisionMismatchOracle(
        target=python_oracle,
        controls={"rust": rust},
        observation_a=observation_a,
        observation_b=observation_b,
        decision_fn=decision,
    )


@unittest.skipIf(_missing, f"requires: {', '.join(_missing)}")
class DecisionMismatchOracleTests(unittest.TestCase):
    def test_due_state_flips_across_a_real_due_date_with_transport_intact(self):
        """CVE-2024-44309's real dueDate is 2024-12-12. Evaluating
        OKF-Bench's own decision() the day before versus on the due date
        itself flips due_state from not_due to due_today -- while the
        document round-trips through the real Python reference parser
        byte-for-byte (exact_transport_match holds). Nothing is lost or
        misparsed; the decision just depends on an exogenous input (the
        observation date) the document itself doesn't carry."""
        from okf_bench.kev_portability import frontmatter

        by_cve, snap = _load_snapshot()
        record = by_cve["CVE-2024-44309"]
        tree = frontmatter(record, snap)
        due_date = datetime.date.fromisoformat(record["dueDate"])
        oracle = _build_decision_mismatch_oracle(due_date - datetime.timedelta(days=1), due_date)

        from conjdd.render import render_frontmatter

        rendered = render_frontmatter(tree, "plain", 80)
        self.assertTrue(oracle.triggers(rendered, tree=tree))
        diagnosis = oracle.diagnose(rendered, tree)
        self.assertTrue(diagnosis["differ"])
        self.assertEqual(diagnosis["decision_a"]["due_state"], "not_due")
        self.assertEqual(diagnosis["decision_b"]["due_state"], "due_today")
        # only due_state should move; the other four vector components are
        # pure functions of the record, not the observation date.
        self.assertEqual(diagnosis["decision_a"]["required_action_sha256"], diagnosis["decision_b"]["required_action_sha256"])
        self.assertEqual(diagnosis["decision_a"]["forensic_triage"], diagnosis["decision_b"]["forensic_triage"])
        self.assertEqual(diagnosis["decision_a"]["ransomware_use"], diagnosis["decision_b"]["ransomware_use"])

    def test_true_decision_mismatch_minimum(self):
        """Minimizing away everything decision() doesn't read converges to
        exactly 63 characters, keeping only `type` (kept because
        okf-toolkit's own required-field rule needs it -- the same
        constraint Shape 1 found), `requiredAction` (kept because
        decision() indexes it directly, record["requiredAction"], not
        .get() -- dropping it makes every candidate document reject via
        KeyError, so the search correctly never drops it, though its
        *value* shrinks to a single placeholder character), and `dueDate`
        itself (the one field the whole predicate is actually about).
        Concretely demonstrates that decision preservation for this vector
        depends on exactly one field's relationship to an external clock,
        not on anything else in the document."""
        from okf_bench.kev_portability import frontmatter
        from conjdd.minimize import minimize

        by_cve, snap = _load_snapshot()
        record = by_cve["CVE-2024-44309"]
        tree = frontmatter(record, snap)
        due_date = datetime.date.fromisoformat(record["dueDate"])
        oracle = _build_decision_mismatch_oracle(due_date - datetime.timedelta(days=1), due_date)

        result = minimize(tree, "plain", 80, oracle, max_oracle_calls=20000)
        final = result.rendered("plain", 80)

        self.assertTrue(oracle.triggers(final, tree=result.tree), "must remain a valid decision-mismatch counterexample")
        self.assertEqual(len(final), 63, f"expected the verified decision-mismatch floor, got {len(final)} chars: {final!r}")
        self.assertIn("dueDate", result.tree.get("x_cisa_kev", {}))

        diagnosis = oracle.diagnose(final, result.tree)
        self.assertTrue(diagnosis["target_accepts"])
        self.assertTrue(diagnosis["rust"])
        self.assertTrue(diagnosis["differ"])


if __name__ == "__main__":
    unittest.main()

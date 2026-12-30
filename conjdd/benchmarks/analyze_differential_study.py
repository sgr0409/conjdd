"""Summary statistics for benchmarks/differential_study.json, written to
benchmarks/differential_study_summary.json. Every number the paper reports
for the differential study comes from this script.

Per format and overall:
- disagreements, split into reject disagreements (some consumer rejects)
  and value disagreements (all accept, values differ)
- per reducer: applicability, faithfulness (no key absent from the
  original), median result size and oracle calls
- render-stable cases (tree reducer applicable) and a head-to-head on them
- the hybrid policy: tree reducer when the disagreement is render-stable,
  flat ddmin otherwise
"""

from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REDUCERS = ("tree", "flat", "hdd", "hdd+flat")


def _stats(results: list[dict]) -> dict:
    if not results:
        return {"applicable": 0}
    return {
        "applicable": len(results),
        "valid": sum(r["valid"] for r in results),
        "faithful": sum(r["faithful"] for r in results),
        "unfaithful": sum(not r["faithful"] for r in results),
        "capped": sum(r["capped"] for r in results),
        "chars_median": statistics.median(r["chars"] for r in results),
        "calls_median": statistics.median(r["calls"] for r in results),
        "calls_mean": statistics.mean(r["calls"] for r in results),
    }


def summarize(cases: list[dict]) -> dict:
    out: dict = {"cases": len(cases)}
    out["reject_disagreements"] = sum(any(c["signature"][1]) for c in cases)
    out["value_disagreements"] = sum(not any(c["signature"][1]) for c in cases)
    out["reducers"] = {}
    for red in REDUCERS:
        applicable = [c[red] for c in cases if c[red].get("applicable")]
        s = _stats(applicable)
        s["not_applicable"] = dict(Counter(
            c[red].get("why", "").split(":")[0] for c in cases if not c[red].get("applicable")))
        out["reducers"][red] = s

    stable = [c for c in cases if c["tree"].get("applicable")]
    out["render_stable"] = len(stable)
    out["render_stable_value"] = sum(not any(c["signature"][1]) for c in stable)
    head = {}
    for red in ("flat", "hdd", "hdd+flat"):
        pairs = [(c["tree"], c[red]) for c in stable if c[red].get("applicable")]
        head[red] = {
            "n": len(pairs),
            "tree_smaller": sum(t["chars"] < o["chars"] for t, o in pairs),
            "equal": sum(t["chars"] == o["chars"] for t, o in pairs),
            "other_smaller": sum(t["chars"] > o["chars"] for t, o in pairs),
            "other_smaller_and_faithful": sum(t["chars"] > o["chars"] and o["faithful"] for t, o in pairs),
            "other_unfaithful": sum(not o["faithful"] for t, o in pairs),
        }
    out["head_to_head_on_render_stable"] = head

    hybrid = [c["tree"] if c["tree"].get("applicable") else c["flat"] for c in cases]
    out["hybrid_tree_else_flat"] = _stats(hybrid)
    return out


if __name__ == "__main__":
    data = json.loads((HERE / "differential_study.json").read_text())
    cases = data["cases"]
    summary = {"sizes": data["sizes"], "all": summarize(cases)}
    for fmt in ("yaml", "toml", "json"):
        summary[fmt] = summarize([c for c in cases if c["fmt"] == fmt])
    (HERE / "differential_study_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=1))

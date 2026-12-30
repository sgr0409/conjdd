"""Read-only summaries and SHA-256 provenance for archived comparison results."""
import hashlib
import json
import statistics
from pathlib import Path

root = Path(__file__).resolve().parents[1]
report = {"files": {}, "okf": {}, "differential": {}}
for name in ("corpus_baselines.json", "differential_study.json"):
    path = root / "benchmarks" / name
    report["files"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
corpus = json.loads((root / "benchmarks/corpus_baselines.json").read_text())
for style in ("single_quoted", "double_quoted"):
    rows = [r for r in corpus["rows"] if r["style"] == style]
    report["okf"][style] = {}
    for reducer in ("tree", "flat", "hdd", "hdd+flat"):
        results = [r[reducer] for r in rows]
        report["okf"][style][reducer] = {
            "n": len(results), "faithful": sum(r["faithful"] for r in results),
            "median_chars": statistics.median(r["chars"] for r in results),
            "median_calls": statistics.median(r["calls"] for r in results)}
study = json.loads((root / "benchmarks/differential_study.json").read_text())
report["differential"]["sizes"] = study["sizes"]
for reducer in ("tree", "flat", "hdd", "hdd+flat"):
    results = [c[reducer] for c in study["cases"] if c[reducer].get("applicable")]
    report["differential"][reducer] = {
        "applicable": len(results), "faithful": sum(r["faithful"] for r in results),
        "capped": sum(r["capped"] for r in results)}
print(json.dumps(report, indent=2))

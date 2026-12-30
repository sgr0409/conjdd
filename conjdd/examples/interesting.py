"""Demo predicate; replace with independently implemented consumers."""
import json
import sys
try:
    tree = json.load(open(sys.argv[1], encoding="utf-8"))
    def interesting(value):
        if isinstance(value, str):
            return "BUG" in value
        if isinstance(value, dict):
            return any(interesting(v) for v in value.values())
        if isinstance(value, list):
            return any(interesting(v) for v in value)
        return False
    raise SystemExit(0 if interesting(tree) else 1)
except (ValueError, OSError):
    raise SystemExit(1)

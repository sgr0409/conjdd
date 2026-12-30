"""Standalone structured test-case reduction using an external interestingness test."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .minimize import BudgetExceeded, minimize
from .render import render_frontmatter


class CommandOracle:
    def __init__(self, command, timeout):
        self.command, self.timeout = command, timeout
        self.calls = 0

    def triggers(self, text, tree=None):
        self.calls += 1
        with tempfile.TemporaryDirectory(prefix="conjdd-") as directory:
            candidate = Path(directory) / "candidate.txt"
            candidate.write_text(text, encoding="utf-8")
            command = [arg.replace("{input}", str(candidate)) for arg in self.command]
            try:
                result = subprocess.run(command, timeout=self.timeout, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("interestingness test timed out") from exc
            if result.returncode not in (0, 1):
                raise RuntimeError(f"test exited {result.returncode}; expected 0 or 1")
            return result.returncode == 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Delta debugging for structured test-case reduction")
    parser.add_argument("input", type=Path)
    parser.add_argument("--format", choices=("json", "yaml"), default="json")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--style", default="plain", choices=("plain", "single_quoted", "double_quoted", "literal", "folded"))
    parser.add_argument("--width", type=int, default=80)
    parser.add_argument("--max-calls", type=int, default=20000)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--shrink-numbers", action="store_true")
    parser.add_argument("--test", nargs=argparse.REMAINDER, required=True,
                        help="command with {input} placeholder; must be the last option")
    args = parser.parse_args(argv)
    if not args.test or not any("{input}" in arg for arg in args.test):
        parser.error("--test needs a command containing {input}")
    if args.max_calls < 1 or args.timeout <= 0 or args.width < 1:
        parser.error("budget, timeout and width must be positive")
    try:
        import yaml
        source = args.input.read_text(encoding="utf-8")
        tree = json.loads(source) if args.format == "json" else yaml.safe_load(source)
        if not isinstance(tree, (dict, list)):
            raise ValueError("input must have a mapping or list root")
        render = (lambda tree, style, width: json.dumps(tree, ensure_ascii=True, separators=(",", ":"))) if args.format == "json" else render_frontmatter
        oracle = CommandOracle(args.test, args.timeout)
        if not oracle.triggers(source):
            raise ValueError("original input is not interesting")
        if not oracle.triggers(render(tree, args.style, args.width)):
            raise ValueError("disagreement does not survive rendering; use a text reducer")
        result = minimize(tree, args.style, args.width, oracle, render_fn=render,
                          max_oracle_calls=args.max_calls, shrink_numbers=args.shrink_numbers)
        output = result.rendered(args.style, args.width)
        if not oracle.triggers(output):
            raise RuntimeError("final verification failed")
        args.output.write_text(output, encoding="utf-8")
        print(json.dumps({"chars": len(output), "oracle_calls": oracle.calls,
                          "search_calls": result.oracle_calls}), file=sys.stderr)
        return 0
    except (ValueError, OSError, RuntimeError, BudgetExceeded) as exc:
        print(f"conjdd: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

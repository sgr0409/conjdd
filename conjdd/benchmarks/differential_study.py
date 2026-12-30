"""Differential study: sweep the official conformance suites of three
formats through three independent parsers each, and minimize every
disagreement with four reducers under the automatically derived signature
predicate (conjdd.differential.SignatureOracle).

Corpora (data/upstream, pinned in docs/upstream.md):
- YAML: yaml-test-suite (every in.yaml)
- TOML: toml-test (valid/ and invalid/)
- JSON: JSONTestSuite (test_parsing/)

Reducers, same predicate and starting bytes for each:
- tree:     minimize(shrink_numbers=True) over the tree parsed by the
            Python consumer and re-rendered by the format's renderer
            (compact JSON; block-style YAML; toml_render). Applicable only when the
            Python consumer accepts the input, the input is a single
            document with a mapping or sequence root, and the rendered tree
            has the same signature as the original input.
- flat:     unmodified character-level ddmin over the input text
- hdd:      HDD* over PyYAML's node tree (YAML); picireny HDD with the
            grammars-v4 grammar (TOML, JSON)
- hdd+flat: hdd followed by character-level ddmin

Each reducer is capped at MAX_CALLS predicate evaluations; a run that hits
the cap is recorded as not converged, with its best result so far.

Run with a Python >= 3.11 that has PyYAML (okf-bench's .venv).
Writes benchmarks/differential_study.json.
"""

from __future__ import annotations

import json
import os
import socket
import socketserver
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from conjdd.ddmin import ddmin  # noqa: E402
from conjdd.differential import (  # noqa: E402
    Consumers,
    REJECT,
    SignatureOracle,
    is_disagreement,
    map_keys,
    signature,
    to_bytes,
    to_text,
)

UP = REPO / "data" / "upstream"
PICIRENY = REPO / ".tools" / "reducers-venv" / "bin" / "picireny"
GRAMMARS = REPO / ".tools" / "grammars"
CLIENT = REPO / "benchmarks" / "_picireny_client.py"
MAX_CALLS = 5000
REDUCERS = ("tree", "flat", "hdd", "hdd+flat")


def corpus(fmt: str) -> list[Path]:
    if fmt == "yaml":
        return sorted((UP / "yaml-test-suite").rglob("in.yaml"))
    if fmt == "toml":
        return sorted((UP / "toml-test" / "tests").rglob("*.toml"))
    if fmt == "json":
        return sorted((UP / "JSONTestSuite" / "test_parsing").glob("*.json"))
    raise ValueError(fmt)


# -- per-process state ----------------------------------------------------------

_consumers: dict[str, Consumers] = {}
_server_oracle: list = [None]  # oracle the picireny socket server consults
_socket_path: list = [None]


def _get_consumers(fmt: str) -> Consumers:
    if fmt not in _consumers:
        _consumers[fmt] = Consumers(fmt)
    return _consumers[fmt]


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        path = self.rfile.readline().decode().strip()
        text = to_text(Path(path).read_bytes())
        self.wfile.write(b"1" if _server_oracle[0].triggers(text) else b"0")


def _ensure_server() -> str:
    if _socket_path[0] is None:
        path = tempfile.mktemp(prefix="conjdd-oracle-", suffix=".sock", dir="/tmp")
        server = socketserver.ThreadingUnixStreamServer(path, _Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _socket_path[0] = path
    return _socket_path[0]


# -- counting wrapper -------------------------------------------------------------

class _Budget(Exception):
    pass


class Counted:
    """Wraps a SignatureOracle with a per-run call cap. Past the cap every
    answer is False, so each reducer stops at its best result so far."""

    def __init__(self, oracle: SignatureOracle, cap: int = MAX_CALLS):
        self.oracle, self.cap, self.calls, self.capped = oracle, cap, 0, False

    def triggers(self, text: str, tree=None) -> bool:
        if self.calls >= self.cap:
            self.capped = True
            return False
        self.calls += 1
        return self.oracle.triggers(text)


# -- reducers ----------------------------------------------------------------------

def _python_tree(fmt: str, data: bytes):
    """(tree, shape): shape "single" for one mapping/sequence root, "stream"
    for a multi-document YAML stream (tree is the list of documents), and
    "wrapped" for a scalar or empty root (tree is a one-element list, so
    the scalar has a path minimize() can shrink)."""
    if fmt == "yaml":
        import yaml

        docs = list(yaml.load_all(data, Loader=yaml.SafeLoader))
        if len(docs) != 1:
            return docs, "stream"
        value = docs[0]
    elif fmt == "toml":
        import tomllib

        value = tomllib.loads(data.decode("utf-8"))
    else:
        import json as _json

        value = _json.loads(data)
    if isinstance(value, (dict, list)) and value:
        return value, "single"
    return [value], "wrapped"


def _render_fn(fmt: str, shape: str = "single"):
    if fmt == "yaml":
        import yaml

        from conjdd.render import render_frontmatter

        if shape == "stream":
            def base(tree, style, width):
                return yaml.safe_dump_all(tree, sort_keys=False, allow_unicode=True, width=width).rstrip()
        else:
            base = render_frontmatter
        style = "plain"
    elif fmt == "toml":
        from conjdd.toml_render import render_toml

        base, style = render_toml, "canonical"
    else:
        def base(tree, style, width):
            text = json.dumps(tree, ensure_ascii=False, separators=(",", ":"))
            try:
                text.encode("utf-8")
            except UnicodeEncodeError:  # lone surrogate: keep it as an escape
                text = json.dumps(tree, separators=(",", ":"))
            return text

        style = "canonical"

    def render(tree, style_, width):
        try:
            if shape == "wrapped":
                return base(tree[0], style_, width) if tree else ""
            return base(tree, style_, width)
        except Exception:  # noqa: BLE001 -- unrenderable tree: never interesting
            return "\x00unrenderable"

    return render, style


def reduce_tree(fmt: str, data: bytes, oracle) -> dict:
    from conjdd.minimize import BudgetExceeded, minimize

    consumers = oracle.oracle.consumers
    if signature(consumers.outcomes(data))[1][0]:
        return {"applicable": False, "why": "python consumer rejects input"}
    try:
        tree, shape = _python_tree(fmt, data)
    except Exception as exc:  # noqa: BLE001
        return {"applicable": False, "why": f"python parse error: {exc}"}
    render, style = _render_fn(fmt, shape)
    rendered = render(tree, style, 80)
    if not oracle.oracle.triggers(rendered):
        return {"applicable": False, "why": "disagreement does not survive rendering"}
    try:
        result = minimize(tree, style, 80, oracle, max_oracle_calls=MAX_CALLS + 1, render_fn=render,
                          shrink_numbers=True)
        text = result.rendered(style, 80)
    except (BudgetExceeded, AssertionError):
        return {"applicable": True, "text": rendered, "capped": True}
    return {"applicable": True, "text": text}


def reduce_flat(text: str, oracle) -> dict:
    chars = ddmin(list(text), lambda cs: oracle.triggers("".join(cs)))
    return {"applicable": True, "text": "".join(chars)}


def reduce_hdd(fmt: str, text: str, oracle) -> dict:
    if fmt == "yaml":
        from conjdd.hdd_yaml_baseline import hdd_yaml

        try:
            return {"applicable": True, "text": hdd_yaml(text, lambda t: oracle.triggers(t))}
        except Exception as exc:  # noqa: BLE001 -- PyYAML cannot compose the input
            return {"applicable": False, "why": f"PyYAML cannot compose input: {type(exc).__name__}"}
    grammar = {
        "toml": ([GRAMMARS / "toml" / "TomlLexer.g4", GRAMMARS / "toml" / "TomlParser.g4"], "document"),
        "json": ([GRAMMARS / "json" / "JSON.g4"], "json"),
    }[fmt]
    _server_oracle[0] = oracle
    sock = _ensure_server()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src = tmp / f"input.{fmt}"
        src.write_bytes(to_bytes(text))
        test = tmp / "test.sh"
        test.write_text(f'#!/bin/sh\nexec /usr/bin/python3 "{CLIENT}" "$1"\n')
        test.chmod(0o755)
        out = tmp / "out"
        env = dict(os.environ, CONJDD_ORACLE_SOCKET=sock)
        proc = subprocess.run(
            [str(PICIRENY), "-i", str(src), "--test", str(test), "--encoding", "utf-8",
             "-g", *map(str, grammar[0]), "-s", grammar[1], "-o", str(out), "-q"],
            env=env, capture_output=True, timeout=1800,
        )
        result = out / src.name
        if proc.returncode != 0 or not result.exists():
            return {"applicable": False, "why": "picireny could not parse input with the grammar"}
        return {"applicable": True, "text": to_text(result.read_bytes())}


# -- one case ------------------------------------------------------------------------

def _keys_of(outcomes) -> set | None:
    accepted = [o for o in outcomes if o is not REJECT]
    if not accepted:
        return None
    keys: set = set()
    for o in accepted:
        map_keys(o, keys)
    return keys


def run_case(args) -> dict:
    fmt, path = args
    data = Path(path).read_bytes()
    text = to_text(data)
    consumers = _get_consumers(fmt)
    target = signature(consumers.outcomes(data))
    base = SignatureOracle(consumers, target)
    original_keys = _keys_of(consumers.outcomes(data)) or set()

    case = {"fmt": fmt, "file": str(Path(path).relative_to(UP)), "start_chars": len(text),
            "signature": [list(target[0]), list(target[1])]}
    for red in REDUCERS:
        oracle = Counted(base)
        t0 = time.perf_counter()
        try:
            if red == "tree":
                r = reduce_tree(fmt, data, oracle)
            elif red == "flat":
                r = reduce_flat(text, oracle)
            elif red == "hdd":
                r = reduce_hdd(fmt, text, oracle)
            else:
                first = reduce_hdd(fmt, text, oracle)
                r = reduce_flat(first["text"], oracle) if first.get("applicable") else first
        except subprocess.TimeoutExpired:
            r = {"applicable": False, "why": "timeout"}
        except Exception as exc:  # noqa: BLE001 -- record, do not abort the study
            r = {"applicable": False, "why": f"error: {type(exc).__name__}: {exc}"}
        r["s"] = time.perf_counter() - t0
        r["calls"] = oracle.calls
        r["capped"] = r.get("capped", False) or oracle.capped
        if r.get("applicable"):
            r["chars"] = len(r["text"])
            # Every reducer must end on an interesting input; check it.
            r["valid"] = base.triggers(r["text"])
            result_keys = _keys_of(consumers.outcomes(to_bytes(r["text"])))
            r["invented_keys"] = sorted(result_keys - original_keys) if result_keys is not None else None
            r["faithful"] = result_keys is not None and not (result_keys - original_keys)
        case[red] = r
    return case


def sweep(fmt: str) -> list[str]:
    consumers = Consumers(fmt)
    hits = [str(p) for p in corpus(fmt) if is_disagreement(signature(consumers.outcomes(p.read_bytes())))]
    consumers.close()
    return hits


if __name__ == "__main__":
    fmts = sys.argv[1:] or ["yaml", "toml", "json"]
    sizes, jobs = {}, []
    for fmt in fmts:
        hits = sweep(fmt)
        sizes[fmt] = {"corpus": len(corpus(fmt)), "disagreements": len(hits)}
        jobs += [(fmt, h) for h in hits]
        print(fmt, sizes[fmt], flush=True)
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as pool:
        cases = list(pool.map(run_case, jobs, chunksize=1))
    out = REPO / "benchmarks" / f"differential_study{'_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else ''}.json"
    out.write_text(json.dumps({"sizes": sizes, "cases": cases}, indent=2, default=str))
    print(f"wrote {out}")

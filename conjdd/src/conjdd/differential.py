"""Differential oracles over three independent parsers per format, and the
automatically derived predicate used by the differential study
(benchmarks/differential_study.py).

Consumers per format (Python in-process; Ruby and Node as persistent
worker processes, diff_workers/worker.{rb,js}, so one oracle call costs a
pipe round trip rather than a process start):

- YAML: PyYAML (SafeLoader), Ruby Psych, js-yaml
- TOML: tomllib, tomlrb, smol-toml
- JSON: Python json, Ruby json, Node JSON.parse

Each consumer maps input bytes to a *canonical value* or to REJECT (any
error). Canonical values are type-tagged and comparable across languages;
the encoding deliberately erases differences that are artifacts of the
host language rather than of the parser:

- numbers compare by exact value (JavaScript has no int/float split), so
  integers and integral floats both encode as their exact decimal value
  and other floats by IEEE-754 bits;
- mapping keys compare as strings (JavaScript object keys always are);
- date/time values compare by type only, since each language's date
  objects differ in precision and time-zone handling.

The *disagreement signature* of an input is the partition of consumers
into equivalence classes of their outcomes, plus which classes are
REJECT. It generalizes Shapes 1 and 2 of the paper: a reject disagreement
is a signature with a REJECT class; a silent-transport disagreement is one
where every consumer accepts but values differ. `SignatureOracle` is the
predicate "the candidate has exactly this signature", derived from the
original input with no hand-labelled target or controls.
"""

from __future__ import annotations

import base64
import datetime
import json
import math
import os
import select
import struct
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WORKERS = Path(__file__).resolve().parent / "diff_workers"
NODE_BIN = REPO / ".tools" / "node" / "bin" / "node"
NODE_MODULES_DIR = REPO / ".tools" / "diff-node"

CONSUMERS = {
    "yaml": ("pyyaml", "psych", "js-yaml"),
    "toml": ("tomllib", "tomlrb", "smol-toml"),
    "json": ("python-json", "ruby-json", "node-json"),
}

REJECT = None

sys.setrecursionlimit(20_000)


# -- canonical values ---------------------------------------------------------

def _canon_num(n) -> list:
    if isinstance(n, int):
        return ["num", str(n)]
    if math.isnan(n):
        return ["num", "nan"]
    if math.isinf(n):
        return ["num", "inf" if n > 0 else "-inf"]
    if n == math.floor(n) and abs(n) < 1e300:
        return ["num", str(int(n))]
    return ["num", "f:" + struct.pack(">d", n).hex()]


def _canon_key(k) -> str:
    if isinstance(k, str):
        return k
    if k is None:
        return "null"
    if isinstance(k, bool):
        return "true" if k else "false"
    if isinstance(k, (int, float)):
        return _canon_num(k)[1]
    return json.dumps(canon(k), separators=(",", ":"), ensure_ascii=False)


def canon(v) -> list:
    if v is None:
        return ["null"]
    if isinstance(v, bool):
        return ["bool", v]
    if isinstance(v, (int, float)):
        return _canon_num(v)
    if isinstance(v, str):
        return ["str", v]
    if isinstance(v, (bytes, bytearray)):
        return ["bytes", bytes(v).hex()]
    if isinstance(v, (list, tuple)):
        return ["list", [canon(x) for x in v]]
    if isinstance(v, dict):
        return ["map", [[_canon_key(k), canon(x)] for k, x in v.items()]]
    if isinstance(v, set):
        return ["map", [[_canon_key(k), ["null"]] for k in v]]
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return ["time"]
    return ["other", type(v).__name__]


def normalize(v):
    """Re-sort every map by key in one fixed order, so the three languages'
    own sort orders cannot matter; lists become tuples so values hash."""
    if _depth(v) > MAX_DEPTH:
        return ("deep",)
    return _normalize(v)


# Values nested deeper than this compare as ("deep",) whichever language
# produced them, so that each runtime's own stack limit cannot create a
# spurious disagreement. The JSON suite's nesting tests go to 100,000.
MAX_DEPTH = 200


def _depth(v) -> int:
    best, stack = 0, [(v, 0)]
    while stack:
        node, d = stack.pop()
        best = max(best, d)
        if best > MAX_DEPTH:
            return best
        if isinstance(node, list) and node:
            if node[0] == "map":
                stack.extend((x, d + 1) for _, x in node[1])
            elif node[0] == "list":
                stack.extend((x, d + 1) for x in node[1])
            elif node[0] == "deep":
                return MAX_DEPTH + 1
    return best


def _normalize(v):
    if not isinstance(v, list):
        return v
    tag = v[0]
    if tag == "map":
        return ("map", tuple(sorted((k, _normalize(x)) for k, x in v[1])))
    if tag == "list":
        return ("list", tuple(_normalize(x) for x in v[1]))
    return tuple(v)


def map_keys(v, out: set) -> set:
    """All mapping keys anywhere in a normalized value."""
    if isinstance(v, tuple) and v:
        if v[0] == "map":
            for k, x in v[1]:
                out.add(k)
                map_keys(x, out)
        elif v[0] == "list":
            for x in v[1]:
                map_keys(x, out)
    return out


# -- consumers ----------------------------------------------------------------

def _python_parse(fmt: str, data: bytes):
    """Parse errors propagate (REJECT); a parsed value too deep to
    canonicalize becomes ["deep"], mirroring the Ruby and Node workers."""
    if fmt == "yaml":
        import yaml

        docs = list(yaml.load_all(data, Loader=yaml.SafeLoader))
        value, wrap = docs, True
    elif fmt == "toml":
        import tomllib

        value, wrap = tomllib.loads(data.decode("utf-8")), False
    elif fmt == "json":
        value, wrap = json.loads(data), False
    else:
        raise ValueError(fmt)
    try:
        return ["list", [canon(d) for d in value]] if wrap else canon(value)
    except RecursionError:
        return ["deep"]


class _Worker:
    def __init__(self, argv: list[str], env: dict | None = None):
        self.argv, self.env = argv, env
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, env=self.env, bufsize=0,
        )
        self._buf = b""

    def _readline(self, timeout: float) -> bytes | None:
        while b"\n" not in self._buf:
            ready, _, _ = select.select([self.proc.stdout], [], [], timeout)
            if not ready:
                return None
            chunk = os.read(self.proc.stdout.fileno(), 1 << 16)
            if not chunk:
                return None
            self._buf += chunk
        line, self._buf = self._buf.split(b"\n", 1)
        return line

    def parse(self, fmt: str, data: bytes, timeout: float = 10.0):
        req = json.dumps({"fmt": fmt, "b64": base64.b64encode(data).decode()}) + "\n"
        try:
            self.proc.stdin.write(req.encode())
            line = self._readline(timeout)
        except (BrokenPipeError, OSError):
            line = None
        if line is None:  # hung or crashed: count as REJECT and restart
            self.close()
            self._start()
            return REJECT
        out = json.loads(line)
        return out["value"] if out["ok"] else REJECT

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()
        for stream in (self.proc.stdin,self.proc.stdout):
            if stream is not None and not stream.closed:
                stream.close()


class Consumers:
    """The three parsers for one format. outcomes(data) returns one
    normalized canonical value (or REJECT) per consumer, in CONSUMERS order."""

    def __init__(self, fmt: str):
        self.fmt = fmt
        self.ruby = _Worker(["ruby", str(WORKERS / "worker.rb")])
        self.node = _Worker(
            [str(NODE_BIN), str(WORKERS / "worker.js")],
            env=dict(os.environ, NODE_MODULES_DIR=str(NODE_MODULES_DIR)),
        )

    def outcomes(self, data: bytes) -> tuple:
        try:
            py = _python_parse(self.fmt, data)
        except Exception:  # noqa: BLE001 -- any error is a rejection
            py = REJECT
        results = [py, self.ruby.parse(self.fmt, data), self.node.parse(self.fmt, data)]
        return tuple(REJECT if r is REJECT else normalize(r) for r in results)

    def close(self):
        self.ruby.close()
        self.node.close()


def signature(outcomes: tuple) -> tuple:
    """Partition of consumers by outcome, and which classes are REJECT."""
    labels, rejects, seen = [], [], []
    for o in outcomes:
        for i, s in enumerate(seen):
            if s == o:
                labels.append(i)
                break
        else:
            seen.append(o)
            labels.append(len(seen) - 1)
        rejects.append(o is REJECT)
    return tuple(labels), tuple(rejects)


def is_disagreement(sig: tuple) -> bool:
    return len(set(sig[0])) > 1


def to_bytes(text: str) -> bytes:
    """Inverse of to_text for undecodable input bytes; a lone UTF-16
    surrogate that did not come from such a byte (e.g. one produced by
    shrinking a JSON \\uXXXX escape's decoded value) is written as its
    three-byte encoding, which every consumer then sees as invalid UTF-8."""
    try:
        return text.encode("utf-8", "surrogateescape")
    except UnicodeEncodeError:
        return text.encode("utf-8", "surrogatepass")


def to_text(data: bytes) -> str:
    return data.decode("utf-8", "surrogateescape")


class SignatureOracle:
    """Interesting iff the candidate has exactly the target signature.
    `triggers(text, tree=None)` matches minimize()'s oracle protocol."""

    def __init__(self, consumers: Consumers, target: tuple):
        self.consumers, self.target = consumers, target
        self.calls = 0

    def triggers(self, text: str, tree=None) -> bool:
        self.calls += 1
        return signature(self.consumers.outcomes(to_bytes(text))) == self.target

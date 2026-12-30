// Persistent Node.js parser worker for the differential study
// (conjdd.differential). Same line protocol and canonical encoding as
// worker.rb. Input bytes arrive base64-encoded and are decoded as UTF-8
// the way Node decodes a file read with the "utf8" encoding. NODE_MODULES_DIR points at a directory whose node_modules
// holds js-yaml and smol-toml.
const path = require("path");
const readline = require("readline");
const base = path.join(process.env.NODE_MODULES_DIR, "node_modules");
const yaml = require(path.join(base, "js-yaml"));
const toml = require(path.join(base, "smol-toml"));

function canonNum(n) {
  if (typeof n === "bigint") return ["num", n.toString()];
  if (Number.isNaN(n)) return ["num", "nan"];
  if (!Number.isFinite(n)) return ["num", n > 0 ? "inf" : "-inf"];
  if (Number.isInteger(n) && Math.abs(n) < 1e300) return ["num", BigInt(n).toString()];
  const buf = new DataView(new ArrayBuffer(8));
  buf.setFloat64(0, n);
  let hex = "";
  for (let i = 0; i < 8; i++) hex += buf.getUint8(i).toString(16).padStart(2, "0");
  return ["num", "f:" + hex];
}

function canon(v) {
  if (v === null || v === undefined) return ["null"];
  if (typeof v === "boolean") return ["bool", v];
  if (typeof v === "number" || typeof v === "bigint") return canonNum(v);
  if (typeof v === "string") return ["str", v];
  if (v instanceof Date) return ["time"];
  if (Array.isArray(v)) return ["list", v.map(canon)];
  if (v instanceof Uint8Array) return ["bytes", Buffer.from(v).toString("hex")];
  const proto = Object.getPrototypeOf(v);
  if (proto === Object.prototype || proto === null) {
    const pairs = Object.keys(v).map((k) => [k, canon(v[k])]);
    pairs.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
    return ["map", pairs];
  }
  return ["other", (v.constructor && v.constructor.name) || typeof v];
}

// A value nested too deeply to canonicalize was still accepted by the
// parser; it becomes ["deep"], never a rejection.
function deepCanon(f) {
  try {
    return f();
  } catch (e) {
    if (e instanceof RangeError) return ["deep"];
    throw e;
  }
}

function parse(fmt, text) {
  if (fmt === "yaml") { const docs = yaml.loadAll(text); return deepCanon(() => ["list", docs.map(canon)]); }
  if (fmt === "toml") { const v = toml.parse(text); return deepCanon(() => canon(v)); }
  if (fmt === "json") { const v = JSON.parse(text); return deepCanon(() => canon(v)); }
  throw new Error("unknown format");
}

const rl = readline.createInterface({ input: process.stdin });
rl.on("line", (line) => {
  const req = JSON.parse(line);
  let out;
  try {
    const text = Buffer.from(req.b64, "base64").toString("utf8");
    out = { ok: true, value: parse(req.fmt, text) };
  } catch (e) {
    out = { ok: false };
  }
  process.stdout.write(JSON.stringify(out) + "\n");
});

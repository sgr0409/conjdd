# Persistent Ruby parser worker for the differential study
# (conjdd.differential). One JSON request per line on stdin:
#   {"fmt": "yaml"|"toml"|"json", "b64": "<input bytes, base64>"}
# one JSON response per line on stdout:
#   {"ok": true, "value": <canonical encoding>} or {"ok": false}
# The canonical encoding matches conjdd/differential.py's _canon exactly.
require "json"
require "psych"
require "date"
require "tomlrb"

def canon_num(n)
  if n.is_a?(Integer)
    ["num", n.to_s]
  elsif n.nan?
    ["num", "nan"]
  elsif n.infinite?
    ["num", n > 0 ? "inf" : "-inf"]
  elsif n == n.floor && n.abs < 1e300
    ["num", n.to_i.to_s]
  else
    ["num", "f:" + [n].pack("G").unpack1("H*")]
  end
end

def canon_key(k)
  case k
  when String then k
  when nil then "null"
  when true then "true"
  when false then "false"
  when Integer, Float then canon_num(k)[1]
  else JSON.generate(canon(k))
  end
end

def canon(v)
  case v
  when nil then ["null"]
  when true, false then ["bool", v]
  when Integer, Float then canon_num(v)
  when String
    s = v.dup.force_encoding("UTF-8")
    s.valid_encoding? && v.encoding != Encoding::BINARY ? ["str", s] : ["bytes", v.unpack1("H*")]
  when Array then ["list", v.map { |x| canon(x) }]
  when Hash
    ["map", v.map { |k, x| [canon_key(k), canon(x)] }.sort_by { |pair| pair[0] }]
  when Time, Date, DateTime then ["time"]
  else
    if v.class.name.to_s.start_with?("Tomlrb::Local")
      ["time"]
    else
      ["other", v.class.name.to_s]
    end
  end
end

def parse(fmt, text)
  case fmt
  when "yaml"
    deep_canon(["docs", Psych.parse_stream(text).children.map(&:to_ruby)])
  when "toml"
    deep_canon(Tomlrb.parse(text))
  when "json"
    deep_canon(JSON.parse(text, quirks_mode: true))
  end
end

# A value nested too deeply to canonicalize was still accepted by the
# parser; it becomes ["deep"], never a rejection.
def deep_canon(v)
  if v.is_a?(Array) && v[0] == "docs"
    ["list", v[1].map { |d| canon(d) }]
  else
    canon(v)
  end
rescue SystemStackError
  ["deep"]
end

STDOUT.sync = true
STDIN.each_line do |line|
  req = JSON.parse(line)
  begin
    text = req["b64"].unpack1("m").force_encoding("UTF-8")
    STDOUT.puts JSON.generate({ "ok" => true, "value" => parse(req["fmt"], text) })
  rescue Exception
    STDOUT.puts JSON.generate({ "ok" => false })
  end
end

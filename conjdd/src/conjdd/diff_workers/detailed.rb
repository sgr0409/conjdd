require 'json'
require 'psych'
require 'date'
require 'tomlrb'
def wire(v,depth=0)
  raise RangeError,'canonical depth budget' if depth>512
  case v
  when nil then ['null']
  when true,false then ['bool',v]
  when Integer then ['integer',v.to_s]
  when Float then ['float',v.nan? ? 'nan' : v.infinite? ? (v>0 ? 'inf' : '-inf') : [v].pack('G').unpack1('H*')]
  when String
    s=v.dup.force_encoding('UTF-8');s.valid_encoding? && v.encoding!=Encoding::BINARY ? ['str',s] : ['bytes',v.unpack1('H*')]
  when Array then ['list',v.map{|x|wire(x,depth+1)}]
  when Hash then ['map',v.map{|k,x|[wire(k,depth+1),wire(x,depth+1)]}]
  when Time,DateTime then ['datetime',v.iso8601(9)]
  when Date then ['date',v.iso8601]
  else
    if v.class.name.to_s.start_with?('Tomlrb::Local')
      [v.class.name.end_with?('LocalDate') ? 'date' : v.class.name.end_with?('LocalTime') ? 'time' : 'datetime',v.to_s]
    else ['other',v.class.name.to_s] end
  end
end
STDOUT.sync=true
STDIN.each_line do |line|
  begin
    req=JSON.parse(line);text=req['b64'].unpack1('m').force_encoding('UTF-8')
    v=case req['fmt'];when 'yaml' then Psych.parse_stream(text).children.map(&:to_ruby);when 'toml' then Tomlrb.parse(text);when 'json' then JSON.parse(text,quirks_mode:true);end
    begin
      out={'status'=>'accept','value'=>wire(v)}
    rescue SystemStackError,RangeError=>e
      out={'status'=>'canonicalization-limit','error_class'=>e.class.name,'error_message'=>e.message}
    end
  rescue Exception=>e
    category=(e.is_a?(SystemStackError)||e.is_a?(NoMemoryError)) ? 'resource-exhaustion' : (e.is_a?(Psych::SyntaxError)||e.is_a?(JSON::ParserError)||e.class.name.start_with?('Tomlrb::')) ? 'reject' : 'crash'
    out={'status'=>category,'error_class'=>e.class.name,'error_message'=>e.message.to_s.scrub[0,400], 'site'=>(e.backtrace||[]).first.to_s.sub(/:\d+:.*/, '')}
  end
  STDOUT.puts(JSON.generate(out))
end

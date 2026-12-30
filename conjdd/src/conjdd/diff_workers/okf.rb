require 'json'
$LOAD_PATH.unshift(ARGV[0]);require 'okf'
STDOUT.sync=true
STDIN.each_line do |line|
 begin
  req=JSON.parse(line);text=req['b64'].unpack1('m').force_encoding('UTF-8')
  data,_body=OKF::Markdown::Frontmatter.parse("---\n#{text}\n---\n\n# body\n")
  out={'ok'=>true,'frontmatter'=>data}
 rescue StandardError=>e
  out={'ok'=>false,'error'=>e.class.name}
 end
 STDOUT.puts(JSON.generate(out))
end

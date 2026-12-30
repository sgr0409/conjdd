"""Isolated, pinned regression consumer. One dependency version per process."""
import sys,json,base64
sys.path.insert(0,sys.argv[1])
domain=sys.argv[2]
if domain=='markup':
 from markupsafe import Markup
else:
 import tomlkit
for line in sys.stdin:
 try:
  text=base64.b64decode(json.loads(line)['b64']).decode('utf8')
  try:
   value=Markup(text).striptags() if domain=='markup' else tomlkit.parse(text).unwrap()
   outcome={'status':'accept','value':value}
  except Exception as e:outcome={'status':'reject','error_class':type(e).__name__,'message':str(e)}
  print(json.dumps(outcome,default=str),flush=True)
 except Exception as e:print(json.dumps({'status':'protocol-error','error_class':type(e).__name__}),flush=True)

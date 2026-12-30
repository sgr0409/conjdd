"""Isolated, pinned regression consumer. One dependency version per process."""
import sys,json,base64,traceback
from pathlib import Path
sys.path.insert(0,sys.argv[1])
domain=sys.argv[2]
if domain=='markup':
 from markupsafe import Markup
else:
 import tomlkit
for line in sys.stdin:
 try:
  text=base64.b64decode(json.loads(line)['b64']).decode('utf8')
  covered=set();prefix=str(Path(sys.argv[1]).resolve())
  def trace(frame,event,arg):
   if event=='line' and str(Path(frame.f_code.co_filename).resolve()).startswith(prefix+'/'):
    covered.add((Path(frame.f_code.co_filename).name,frame.f_code.co_name,frame.f_lineno))
   return trace
  sys.settrace(trace)
  try:
   value=Markup(text).striptags() if domain=='markup' else tomlkit.dumps(tomlkit.parse(text)) if domain=='tomlroundtrip' else tomlkit.parse(text).unwrap()
   outcome={'status':'accept','value':value}
  except Exception as e:outcome={'status':'reject','error_class':type(e).__name__,'message':str(e),'failure_site':[(Path(t.filename).name,t.name,t.lineno) for t in traceback.extract_tb(e.__traceback__)[-1:]]}
  sys.settrace(None)
  outcome['coverage']=sorted(covered)
  print(json.dumps(outcome,default=str),flush=True)
 except Exception as e:print(json.dumps({'status':'protocol-error','error_class':type(e).__name__}),flush=True)

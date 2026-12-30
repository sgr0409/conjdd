"""Reduce every measurable disagreement under each explicit outcome policy."""
import base64,json,sys,time,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from conjdd.policies import DetailedConsumers
from conjdd.differential import map_keys,to_bytes
from conjdd.concrete import reduce_concrete
from conjdd.reduction import Engine,Config
from differential_study import _python_tree,_render_fn
P=R/'benchmarks/revision'; source=json.loads((P/'canonicalization.json').read_text());result=[]
for fmt,rows in source.items():
 c=DetailedConsumers(fmt)
 for row in rows:
  data=(R/'data/upstream'/row['file']).read_bytes()
  for policy,disagrees in row['disagreement'].items():
   if not disagrees:continue
   cp=P/('policy-'+hashlib.sha256((row['file']+policy).encode()).hexdigest()[:20]+'.json')
   if cp.exists():result.append(json.loads(cp.read_text()));continue
   target=c.signature(data,policy);keys=set()
   for i in range(3):
    try:map_keys(c.tree(data,i),keys)
    except (ValueError,TypeError):pass
   def pred(candidate,tree=None):
    candidate=to_bytes(candidate) if isinstance(candidate,str) else candidate
    if c.signature(candidate,policy)!=target:return False
    found=set()
    for i in range(3):
     try:map_keys(c.tree(candidate,i),found)
     except (ValueError,TypeError):pass
    return found<=keys
   initial=c.invocations;start=time.perf_counter();mode='cst'
   try:
    try:
     tree,shape=_python_tree(fmt,data);render,style=_render_fn(fmt,shape)
     renderer=lambda t:render(t,style,80)
     stable=pred(renderer(tree))
    except Exception:stable=False
    if stable:
     mode='tree';out=Engine(tree,renderer,pred,Config(reflow=fmt=='yaml',max_calls=1000)).run()
    else:out=reduce_concrete(data,fmt,pred,max_calls=1000,guarded=True)
    final=to_bytes(out['text']);out.pop('tree',None);out.pop('data',None);out.pop('byte_origins',None)
    out.update(valid=c.signature(final,policy)==target,result_b64=base64.b64encode(final).decode())
   except Exception as e:out={'error':type(e).__name__,'message':str(e)[:300]}
   out.update(file=row['file'],fmt=fmt,policy=policy,mode=mode,seconds=time.perf_counter()-start,actual_parser_invocations=c.invocations-initial)
   cp.write_text(json.dumps(out,indent=2,default=str));result.append(out)
   print(len(result),fmt,policy,flush=True)
 c.close()
(P/'policy-reductions.json').write_text(json.dumps(result,indent=2,default=str))

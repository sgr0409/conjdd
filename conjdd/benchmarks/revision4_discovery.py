"""Measure complete old/expanded discovery grids under one common contract.
Every primary input, fresh workers/cache per grid, alternating order by case.
Worker setup, initial observations, rendering, checks and total wall measured.
No reducer search is included. Discovery is not free preprocessing.
"""
import sys,json,base64,time,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import _python_tree,convert_value,_render_fn,to_bytes
from conjdd.policies import DetailedConsumers
from conjdd.profiles import expanded_profiles,exact_reference
P=R/'benchmarks/revision4';P.mkdir(exist_ok=True)
source=json.loads((R/'benchmarks/revision/matched.json').read_text());rows=[]
for index,row in enumerate(source):
 data=base64.b64decode(row['original_b64']);fmt=row['fmt'];result={'file':row['file'],'fmt':fmt,'grids':{}}
 for mode in (['original','expanded'] if index%2==0 else ['expanded','original']):
  start=time.perf_counter();c=DetailedConsumers(fmt);setup=time.perf_counter()-start
  target=c.signature(data,'semantic',True,None,True);decode_start=time.perf_counter();trees=[]
  for j in range(3):
   if c.details(data)[j]['status']!='accept':continue
   try:tree,shape=_python_tree(fmt,data) if j==0 else convert_value(fmt,c.tree(data,j));fingerprint=exact_reference(tree);trees.append((j,tree,shape,fingerprint))
   except Exception:continue
  decode_seconds=time.perf_counter()-decode_start;render_seconds=0;attempts=0;errors=0;stable=[];first_seconds=None;first_calls=None;unique=set()
  for j,tree,shape,fingerprint in trees:
   if mode=='expanded':profiles=expanded_profiles(fmt,shape)
   else:
    render,default=_render_fn(fmt,shape);styles=['plain','single_quoted','double_quoted','literal','folded'] if fmt=='yaml' and shape!='stream' else [default]
    profiles=[(f'{style}-{width}',lambda t,r=render,s=style,w=width:r(t,s,w)) for style in styles for width in ([40,80,120] if fmt=='yaml' else [80])]
   for name,render in profiles:
    attempts+=1;t=time.perf_counter()
    try:raw=to_bytes(render(tree))
    except Exception:errors+=1;render_seconds+=time.perf_counter()-t;continue
    render_seconds+=time.perf_counter()-t;unique.add(raw)
    if c.signature(raw,'semantic',True,None,True)!=target:continue
    try:after,aftershape=_python_tree(fmt,raw) if j==0 else convert_value(fmt,c.tree(raw,j));same=exact_reference(after)==fingerprint
    except Exception:same=False
    if same:
     stable.append([j,name])
     if first_seconds is None:first_seconds=time.perf_counter()-start;first_calls=c.invocations
  elapsed=time.perf_counter()-start
  result['grids'][mode]={'worker_setup_seconds':setup,'reference_decode_seconds':decode_seconds,'render_seconds':render_seconds,'wall_seconds':elapsed,'profile_attempts':attempts,'render_errors':errors,'unique_renderings':len(unique),'unique_inputs_observed':len(c.cache),'parser_invocations':c.invocations,'stable_count':len(stable),'applicable':bool(stable),'first_stable_seconds':first_seconds,'first_stable_parser_invocations':first_calls,'accounting':'includes fresh worker construction, baseline/reference observations, rendering, oracle and exact-tree checks; excludes worker shutdown and reducer search'}
  c.close()
 rows.append(result)
 if len(rows)%20==0:print(len(rows),flush=True)
(P/'discovery-cost.json').write_text(json.dumps(rows,indent=2)+'\n')
print('completed',len(rows),flush=True)

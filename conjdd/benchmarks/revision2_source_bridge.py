"""Verify the source-to-reference bridge on the controlled mapping fixtures.
Duplicated source key paths are explicitly ambiguous, never inferred by value.
"""
import sys,json,base64,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from conjdd.concrete import CST
from conjdd.source_audit import value_type
from conjdd.policies import DetailedConsumers
from conjdd.reduction import Origins,walk
import yaml
P=R/'benchmarks/revision2';rows=json.loads((P/'fidelity.json').read_text());out=[]
def paths(fmt,data):
 pairs=CST(fmt).pairs(CST(fmt).parse(data));by={k:(v,p) for k,v,p in pairs}
 def path(k):
  raw=data[k[0]:k[1]];key=json.loads(raw) if fmt=='json' else yaml.safe_load(raw)
  return (() if by[k][1] is None else path(by[k][1]))+(key,)
 groups=collections.defaultdict(list)
 for k in by:groups[path(k)].append(k)
 return groups
for fmt in ['json','yaml']:
 consumers=DetailedConsumers(fmt)
 for row in rows:
  if row['fmt']!=fmt:continue
  data=base64.b64decode(row['original_b64']);groups=paths(fmt,data);tree=json.loads(data) if fmt=='json' else yaml.safe_load(data);origins=Origins(tree);edges=[e for n,_,_ in walk(origins.root) for e in n.edges]
  assert all(len(groups[origins.paths[e.child.uid]])==1 for e in edges)
  record={'fmt':fmt,'family':row['family'],'replicate':row['replicate'],'unique_source_bridge':True,'source_pairs':sum(len(x) for x in groups.values()),'source_map':{str(e.uid):{'reference_path':origins.paths[e.child.uid],'source_key_span':groups[origins.paths[e.child.uid]][0]} for e in edges},'rendered_consumer_types':{}}
  # Type checks use surviving source-identified scalar slots when all consumers
  # accept. String/int/float distinctions remain native within each consumer.
  original=[consumers.tree(data,i) for i in range(3)]
  if fmt=='yaml':original=[v[0] if isinstance(v,list) and len(v)==1 else v for v in original]
  for method in ['tree-hoist','tree-parent']:
   result=row['reducers'][method];final=result['text'].encode();source_paths=result['provenance']['source_paths'];new=json.loads(final) if fmt=='json' else yaml.safe_load(final);origins_final=Origins(new)
   # Edit histories alone cannot invert arbitrary final identities from unwrap.
   # Re-run the deterministic producer so final UID -> path is directly observed.
   from conjdd.reduction import Engine,Config
   def contains(v):
    if isinstance(v,dict):return any(contains(x) for x in v.values())
    if isinstance(v,list):return any(contains(x) for x in v)
    return isinstance(v,str) and 'BUG'in v
   def pred(s,t):return isinstance(t,dict) and contains(t) and (row['family']!='scalar-type' or 'measure'in t)
   render=(lambda t:json.dumps(t,ensure_ascii=True,separators=(',',':'))) if fmt=='json' else (lambda t:yaml.safe_dump(t,sort_keys=False))
   engine=Engine(tree,render,pred,Config(hoist=method=='tree-hoist',reflow=False,max_calls=2000));replayed=engine.run();assert replayed['text']==result['text']
   after=[consumers.tree(final,i) for i in range(3)]
   if fmt=='yaml':after=[v[0] if isinstance(v,list) and len(v)==1 else v for v in after]
   checks=[]
   def at(value,path):
    for key in path:value=value[key]
    return value
   for node,_,newpath in walk(engine.root):
    if node.kind!='scalar':continue
    oldpath=engine.origins.paths[node.uid]
    for i,(a,b) in enumerate(zip(original,after)):
     try:before=at(a,oldpath);later=at(b,newpath);checks.append({'consumer':i,'source_path':oldpath,'result_path':newpath,'same_native_type':type(before) is type(later),'original_type':type(before).__name__,'result_type':type(later).__name__})
     except Exception:checks.append({'consumer':i,'same_native_type':None})
   record['rendered_consumer_types'][method]={'checks':checks,'violations':sum(x['same_native_type'] is False for x in checks),'unknown':sum(x['same_native_type'] is None for x in checks)}
  out.append(record)
 consumers.close()
(P/'source-bridge.json').write_text(json.dumps(out,indent=2));print(len(out),'source bridges verified')

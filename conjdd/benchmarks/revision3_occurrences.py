"""Nested duplicate selection, YAML, and simultaneous source associations.
Designed contract tasks, not naturally occurring failures or user trials.
Both pair producers share identical optional recursive deletions and budgets.
"""
import sys,json,base64,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
import yaml
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
P=R/'benchmarks/revision3';P.mkdir(exist_ok=True)
fixtures={
 'json':{
 'nested-duplicates':b'{"outer":{"k":"BUG","k":"BUG","noise":12},"padding":34}',
 'duplicate-parents':b'{"outer":{"k":"BUG"},"outer":{"k":"BUG"},"padding":34}',
 'sequence-parents':b'{"rows":[{"k":"BUG","noise":12},{"k":"BUG","noise":34}]}',
 'multiple-associations':b'{"left":{"k":"BUG","extra":"BUG"},"right":{"k":"BUG","extra":"BUG"}}'},
 'yaml':{
 'nested-duplicates':b'outer:\n  k: BUG\n  k: BUG\n  noise: 12\npadding: 34\n',
 'duplicate-parents':b'outer: {k: BUG}\nouter: {k: BUG}\npadding: 34\n',
 'sequence-parents':b'rows:\n  - {k: BUG, noise: 12}\n  - {k: BUG, noise: 34}\n',
 'multiple-associations':b'left: {k: BUG, extra: BUG}\nright: {k: BUG, extra: BUG}\n'}}
rows=[]
def has_bug(value):
 if isinstance(value,dict):return any(has_bug(v) for v in value.values())
 if isinstance(value,list):return any(has_bug(v) for v in value)
 return value=='BUG'
for fmt,shapes in fixtures.items():
 for shape,body in shapes.items():
  for context in range(3):
   # Different harmless context; repeated tasks do not count as independent bugs.
   data=(b' '*context+body) if fmt=='json' else b'# context '+str(context).encode()+b'\n'+body
   audit=SourceAudit(fmt,data)
   targets=[(k,v,p) for k,v,p in audit.original_pairs if data[v[0]:v[1]] in (b'"BUG"',b'BUG')]
   selections=[[targets[0]],[targets[-1]]] if shape!='multiple-associations' else [[targets[0],targets[-1]],[targets[1],targets[2]]]
   for choice,selected in enumerate(selections):
    required={k for k,_,_ in selected}
    def constraint(raw,ids):
     report=audit.report(raw,ids)
     return audit.strict(raw,ids) and required<={r['original_key_span'] for r in report['rows']} and all(set(range(*v))<=set(ids) for _,v,_ in selected)
    def predicate(raw):
     try:return has_bug(json.loads(raw) if fmt=='json' else yaml.safe_load(raw))
     except Exception:return False
    result={'format':fmt,'shape':shape,'context':context,'choice':choice,'original_b64':base64.b64encode(data).decode(),'required_spans':sorted(required),'reducers':{}}
    assert constraint(data,list(range(len(data)))) and predicate(data)
    for name in ['CST-K','Pair-K','Pair-source']:
     out=reduce_concrete(data,fmt,predicate,max_calls=3000,recursive_pairs=name.startswith('Pair'),origin_constraint=constraint if name=='Pair-source' else None)
     raw=out.pop('data');ids=out['byte_origins'];report=audit.report(raw,ids)
     out.update(result_b64=base64.b64encode(raw).decode(),selection_preserved=constraint(raw,ids),source_audit=report)
     result['reducers'][name]=out
    rows.append(result)
(P/'occurrences.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps({fmt:{name:sum(x['reducers'][name]['selection_preserved'] for x in rows if x['format']==fmt) for name in rows[0]['reducers']} for fmt in fixtures},indent=2))
print('tasks',len(rows),'caps',sum(r['capped'] for x in rows for r in x['reducers'].values()))

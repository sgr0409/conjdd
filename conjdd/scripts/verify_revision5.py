"""Fresh Python consumer replay of all expanded-census outputs, without network.
The separate general verifier covers the declared local certificate fixtures.
External Ruby/Node primary experiments require their documented runtimes.
"""
import sys,json,base64,importlib.util,collections,traceback
from pathlib import Path
sys.setrecursionlimit(20000)
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.source_audit import valid_deletion_trace
from conjdd.differential import _Worker
from conjdd.policies import canonical,wire
from conjdd.anchored_json import AnchoredJSON
P=R/'benchmarks/revision5';rows=json.loads((P/'assertion-census.json').read_text());mods=[];workers={};cache={};counts=collections.Counter()
for label in ['old','fixed']:
 spec=importlib.util.spec_from_file_location('replay_'+label,R/f'.tools/revision2-py/{label}/fastjsonschema/__init__.py',submodule_search_locations=[str(R/f'.tools/revision2-py/{label}/fastjsonschema')]);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);mods.append(m)
def observe(raw,row):
 key=(raw,row['kind'],row.get('pair'))
 if key in cache:return cache[key]
 if row['kind']=='schema':
  doc=json.loads(raw);out=[]
  for m in mods:
   try:m.compile(doc['schema'])(doc['instance']);out.append({'status':'accept','value':True})
   except m.JsonSchemaValueException as e:out.append({'status':'reject','value':False,'error_class':type(e).__name__,'message':str(e),'failure_site':[[Path(t.filename).name,t.name,t.lineno] for t in traceback.extract_tb(e.__traceback__)[-1:]]})
   except Exception as e:out.append({'status':'crash','error_class':type(e).__name__,'message':str(e),'failure_site':[[Path(t.filename).name,t.name,t.lineno] for t in traceback.extract_tb(e.__traceback__)[-1:]]})
 else:
  data=json.loads(raw)['html'].encode() if row['kind']=='markup' else raw;out=[]
  for folder in row.get('pair','tk116:tk118').split(':'):
   k=(folder,row['kind'])
   if k not in workers:workers[k]=_Worker([sys.executable,str(R/'src/conjdd/diff_workers/revision5_python.py'),str(R/'.tools/revision4-py'/folder),row['kind']])
   w=workers[k];w.proc.stdin.write((json.dumps({'b64':base64.b64encode(data).decode()})+'\n').encode());out.append(json.loads(w._readline(3)))
 counts['fresh_consumer_invocations']+=2;cache[key]=out;return out
for row in rows:
 if not row['eligible']:continue
 original=base64.b64decode(row['original_b64']);a,b=row['selected_span']
 for result in row['reducers'].values():
  raw=base64.b64decode(result['result_b64']);ids=result['byte_origins'];assert valid_deletion_trace(original,raw,ids)
  positions=[j for j,i in enumerate(ids) if a<=i<b]
  retained=bool(positions) and positions==list(range(positions[0],positions[0]+b-a)) and [ids[j] for j in positions]==list(range(a,b))
  assert retained==result['source_retained'];counts['census_traces_reconstructed']+=1
  actual=observe(raw,row)
  for x,y in zip(actual,result['final_outcomes']):
   assert x['status']==y['status']
   if y.get('failure_site') is not None:assert [list(t) for t in x['failure_site']]==[list(t) for t in y['failure_site']]
   if y.get('message') is not None:assert x.get('message')==y['message']
   assert canonical(wire(x.get('value')),'semantic')==canonical(wire(y.get('value')),'semantic')
  if row['kind']=='tomlroundtrip':gold=actual[1]['status']=='accept' and actual[1]['value']==raw.decode() and (actual[0]['status']!='accept' or actual[0]['value']!=raw.decode())
  else:
   expected=canonical(wire(row['expected']),'semantic');gold=canonical(wire(actual[1].get('value')),'semantic')==expected and canonical(wire(actual[0].get('value')),'semantic')!=expected
  assert gold==result['assertion_retained'];counts['fresh_assertion_checks']+=1
for row in json.loads((P/'anchored-primary.json').read_text()):
 if not row['applicable']:continue
 raw=base64.b64decode(row['original_b64']);anchor=AnchoredJSON(raw);assert anchor.render(anchor.origins.root).encode()==raw;counts['anchored_initial_bridges_reconstructed']+=1
ordered=json.loads((P/'compiled-cache-counterexample.json').read_text());messages=[]
for schema in ordered['schemas']:
 try:mods[1].compile(schema)(ordered['instance'])
 except mods[1].JsonSchemaValueException as error:messages.append(str(error))
assert len(messages)==2 and messages[0]!=messages[1]
assert messages==[o['message'] for o in ordered['outcomes']]
counts['compiled_schema_diagnostic_counterexample_replayed']+=1
for w in workers.values():w.close()
print(json.dumps({'checks':dict(counts),'scope':'fresh pinned Python consumers and exact traces; not a universal causal proof'},indent=2))

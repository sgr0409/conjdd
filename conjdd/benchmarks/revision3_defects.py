"""Prospective additional mechanism panel and source-localization tasks.
Inputs are adapted from pinned upstream regression tests/release notes.
Repetitions are contexts, never independent defects. No developer-time claim.
"""
import sys,json,base64,os,importlib.util,re,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.differential import _Worker
from conjdd.concrete import reduce_concrete
from conjdd.source_audit import SourceAudit
from conjdd.policies import canonical,wire,divergent_paths,diagnostic_reason
P=R/'benchmarks/revision3';P.mkdir(exist_ok=True)
mods=[]
for label in ['old','fixed']:
 spec=importlib.util.spec_from_file_location('r3'+label,R/f'.tools/revision2-py/{label}/fastjsonschema/__init__.py',submodule_search_locations=[str(R/f'.tools/revision2-py/{label}/fastjsonschema')]);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);mods.append(m)
worker=_Worker([str(R/'.tools/node/bin/node'),str(R/'src/conjdd/diff_workers/documented.js')],env=dict(os.environ,REVISION2_NODE=str(R/'.tools/revision2-node/node_modules')))
cache={}
def details(raw,domain):
 key=(raw,domain)
 if key in cache:return cache[key]
 if domain=='schema':
  try:d=json.loads(raw);s=d['schema'];v=d['instance']
  except Exception:return None
  out=[]
  for m in mods:
   try:m.compile(s)(v);out.append({'status':'accept','value':json.dumps(v)})
   except m.JsonSchemaValueException as e:out.append({'status':'reject','error_class':type(e).__name__,'message':str(e)})
   except Exception as e:out.append({'status':'crash','error_class':type(e).__name__,'message':str(e)})
 else:
  worker.proc.stdin.write((json.dumps({'b64':base64.b64encode(raw).decode(),'underscore':domain=='underscore'})+'\n').encode());out=json.loads(worker._readline(5))
 cache[key]=out;return out

def signature(out,guard='partition'):
 if not isinstance(out,list):return None
 values=[]
 for x in out:
  if x['status']=='accept':
   try:v=canonical(wire(json.loads(x['value'])),'semantic')
   except Exception:v=('empty',)
  else:v=('status',x['status'])
  values.append(v)
 labels=[];seen=[]
 for v in values:
  if v not in seen:seen.append(v)
  labels.append(seen.index(v))
 result=(tuple(labels),tuple(x['status'] for x in out))
 if guard!='partition':result+=(tuple(x.get('error_class') if x['status']!='accept' else None for x in out),divergent_paths(values,None))
 if guard=='reason':result+=(tuple(diagnostic_reason(x) if x['status']!='accept' else None for x in out),)
 return result

def known_mechanism(raw,domain,out):
 if not isinstance(out,list):return None
 if domain=='schema':
  try:
   d=json.loads(raw);s=d['schema'];v=d['instance']
   empty=(s.get('if')=={} and 'then' in s) or s.get('propertyNames')=={} or any(x=={} for x in s.get('dependencies',{}).values())
   if empty and out[0]['error_class']=='IndentationError' and out[1]['status'] in ('accept','reject'):return 'empty-subschema-code-generation'
  except (ValueError,TypeError,KeyError,AttributeError):pass
 elif out[0]['status']=='accept' and out[1]['status']=='reject' and 'bad indentation of a mapping entry' in out[1].get('message','') and re.search(rb':\s*["\'][^\n]*["\']\s*\w+\s*:',raw):return 'invalid-block-mapping'
 return None

# Mechanisms not used to choose or normalize the reason guard in the earlier panel.
# Pin inputs before running reducers; three empty-schema constructs share one cause.
mechanisms=[]
for i in range(4):
 for construct in ['if','propertyNames','dependencies']:
  schema={'if':{},'then':{'const':1},'else':{'const':2}} if construct=='if' else {'propertyNames':{}} if construct=='propertyNames' else {'dependencies':{'a':{}}}
  doc={'schema':schema,'instance':{'a':i} if construct!='if' else 2,'padding':'x'*(i*10)}
  mechanisms.append(('empty-'+construct+'-'+str(i),'schema',json.dumps(doc).encode(),'empty-subschema-code-generation','https://github.com/horejsek/python-fastjsonschema/blob/v2.22.0/CHANGELOG.txt'))
 for text in ['foo: "1" bar: "2"','foo: "text" bar: "other"']:
  mechanisms.append(('mapping-'+str(i)+'-'+str(len(text)),'yaml',('# context '+str(i)+'\n'+text+'\n').encode(),'invalid-block-mapping','https://github.com/nodeca/js-yaml/blob/4.1.0/test/issues/0418.js'))
results=[]
for name,domain,data,mechanism,source in mechanisms:
 before=details(data,domain);verified=known_mechanism(data,domain,before)==mechanism
 row={'name':name,'domain':domain,'mechanism':mechanism,'source':source,'original_b64':base64.b64encode(data).decode(),'initial_outcomes':before,'verified':verified,'reducers':{}}
 if verified:
  for guard in ['partition','paths','reason']:
   target=signature(before,guard)
   def predicate(raw):return signature(details(raw,domain),guard)==target
   out=reduce_concrete(data,'json' if domain=='schema' else 'yaml',predicate,max_calls=2000)
   raw=out.pop('data');out.pop('byte_origins');after=details(raw,domain)
   out.update(result_b64=base64.b64encode(raw).decode(),final_outcomes=after,verified_mechanism=known_mechanism(raw,domain,after),mechanism_preserved=known_mechanism(raw,domain,after)==mechanism)
   row['reducers'][guard]=out
 results.append(row)
(P/'additional-mechanisms.json').write_text(json.dumps(results,indent=2)+'\n')
print('additional mechanisms',len(results),'verified',sum(r['verified'] for r in results),flush=True)
# Source location requirements chosen from independent upstream tests.
# Preserve the original witness region exactly; this is byte-source evidence,
# not a semantic-tree certificate (particularly for aliases/error CSTs).
seeds=[('prototype','yaml',b'{ __proto__: {foo: bar} }',b'foo: bar','0164'),('anchor','yaml',b'foo: &a\nbar: *a\n',b'foo: &a\nbar: *a','0301'),('underscore','underscore',b'value: 123_\n',b'123_','0335'),('mapping','yaml',b'foo: "1" bar: "2"',b'bar: "2"','0418')]
source_rows=[]
for name,domain,seed,witness,issue in seeds:
 for context in range(3):
  prefix=b'' if context==0 else b'# surrounding context '+str(context).encode()+b'\n'
  data=prefix+seed+(b'' if context==0 else b'\n# trailing context\n')
  a=data.index(witness);required=list(range(a,a+len(witness)));before=details(data,domain);target=signature(before)
  row={'name':name,'context':context,'source':'https://github.com/nodeca/js-yaml/blob/4.1.0/test/issues/'+issue+'.js','input_kind':'verbatim regression input' if context==0 and name!='underscore' else 'adapted regression input','original_b64':base64.b64encode(data).decode(),'required_byte_span':[a,a+len(witness)],'initial_outcomes':before,'initial_disagreement':target[0][0]!=target[0][1],'original_cst_error':SourceAudit('yaml',data).root.has_error,'reducers':{}}
  assert row['initial_disagreement'],row
  def source_constraint(raw,ids):
   # All original witness bytes must remain contiguous and in source order.
   positions=[j for j,i in enumerate(ids) if a<=i<a+len(witness)]
   return bool(positions) and positions==list(range(positions[0],positions[0]+len(witness))) and [ids[j] for j in positions]==required
  for mode in ['partition','source-witness']:
   out=reduce_concrete(data,'yaml',lambda raw:signature(details(raw,domain))==target,max_calls=2000,origin_constraint=source_constraint if mode=='source-witness' else None)
   raw=out.pop('data');ids=out['byte_origins'];after=details(raw,domain)
   out.update(result_b64=base64.b64encode(raw).decode(),source_witness_preserved=source_constraint(raw,ids),final_outcomes=after)
   if name=='prototype':out['inherited_foo_witness']=bool(after[0].get('inheritedFoo')) and not after[1].get('inheritedFoo')
   row['reducers'][mode]=out
  source_rows.append(row)
(P/'source-defects.json').write_text(json.dumps(source_rows,indent=2)+'\n')
print('source tasks',len(source_rows),{m:sum(r['reducers'][m]['source_witness_preserved'] for r in source_rows) for m in ['partition','source-witness']},flush=True)
worker.close()

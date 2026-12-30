"""Predeclared census selectors and independent upstream assertion evidence.
Not all discrepancies are independently diagnosed defects; causal labels remain
unclassified unless separately documented. No favorable-case subsampling.
"""
import sys,json,ast,base64,time,hashlib,re,importlib.util,difflib,collections,traceback
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'));P=R/'benchmarks/revision5';U=R/'.tools/revision5-upstream'
from conjdd.differential import _Worker
from conjdd.concrete import reduce_concrete,CST
from conjdd.policies import canonical,wire,diagnostic_reason,divergent_paths
from conjdd.profiles import exact_reference
from conjdd.source_audit import SourceAudit
mods=[]
for label in ['old','fixed']:
 spec=importlib.util.spec_from_file_location('census_'+label,R/f'.tools/revision2-py/{label}/fastjsonschema/__init__.py',submodule_search_locations=[str(R/f'.tools/revision2-py/{label}/fastjsonschema')]);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);mods.append(m)
candidates=[]
for path in sorted((U/'jsonschema/tests/draft7').glob('*.json')):
 for gi,group in enumerate(json.loads(path.read_text())):
  for ti,test in enumerate(group['tests']):candidates.append({'project':'fastjsonschema','kind':'schema','file':str(path.relative_to(U)),'case':f'{gi}/{ti}','description':group['description']+' / '+test['description'],'original_b64':base64.b64encode(json.dumps({'schema':group['schema'],'instance':test['data']},ensure_ascii=True).encode()).decode(),'expected':test['valid']})
for path in sorted((U/'tomlkit/tests').rglob('*.toml')):
 for kind in ['toml','tomlroundtrip']:candidates.append({'project':'tomlkit','kind':kind,'file':str(path.relative_to(U)),'case':kind,'original_b64':base64.b64encode(path.read_bytes()).decode()})
for path in sorted((U/'tomlkit/tests').glob('*.py')):
 for node in ast.walk(ast.parse(path.read_text())):
  if not isinstance(node,ast.Call) or not node.args:continue
  name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ''
  if name not in ('parse','loads','Parser'):continue
  try:text=ast.literal_eval(node.args[0]);assert isinstance(text,str)
  except Exception:continue
  for kind in ['toml','tomlroundtrip']:candidates.append({'project':'tomlkit','kind':kind,'file':str(path.relative_to(U)),'case':'literal-'+str(node.lineno)+'-'+kind,'original_b64':base64.b64encode(text.encode()).decode()})
for path in sorted((U/'markupsafe/tests').glob('*.py')):
 tree=ast.parse(path.read_text())
 for node in ast.walk(tree):
  if not isinstance(node,ast.Compare) or len(node.comparators)!=1:continue
  left=node.left
  if not isinstance(left,ast.Call) or not isinstance(left.func,ast.Attribute) or left.func.attr!='striptags':continue
  try:source=ast.literal_eval(left.func.value.args[0]);expected=ast.literal_eval(node.comparators[0]);assert isinstance(source,str) and isinstance(expected,str)
  except Exception:continue
  for pair in ['ms211:ms215','ms214:ms215']:candidates.append({'project':'markupsafe','kind':'markup','file':str(path.relative_to(U)),'case':str(node.lineno)+':'+pair,'pair':pair,'original_b64':base64.b64encode(json.dumps({'html':source}).encode()).decode(),'expected':expected})
(P/'assertion-protocol.json').write_text(json.dumps({'candidate_count':len(candidates),'selection':'all direct draft7 test cases; all TOML fixtures in tagged tests with parse/roundtrip operations; all literal striptags equality assertions with both pinned old releases; no context variations','witness_rule':'schema: original instance field; markup: original html field; TOML roundtrip: original line at first changed output offset; TOML parse: reported rejection line or first pair linked to first differing key','eligibility':'old/fixed discrepancy with fixed version satisfying independent upstream/reference assertion and supported source interval','budget':128,'input_hashes':[hashlib.sha256(base64.b64decode(r['original_b64'])).hexdigest() for r in candidates]},indent=2)+'\n')
workers={};cache={};compiled={};accounting={'invocations':0,'cache_hits':0}
def worker(folder,kind):
 key=(folder,kind)
 if key not in workers:workers[key]=_Worker([sys.executable,str(R/'src/conjdd/diff_workers/revision5_python.py'),str(R/'.tools/revision4-py'/folder),kind])
 return workers[key]
def details(raw,row):
 key=(raw,row['kind'],row.get('pair'))
 if key in cache:accounting['cache_hits']+=1;return cache[key]
 if row['kind']=='schema':
  try:d=json.loads(raw);schema=d['schema'];instance=d['instance']
  except Exception:return None
  accounting['invocations']+=2
  outcomes=[]
  for m in mods:
   try:
    codekey=(m.__name__,json.dumps(schema,sort_keys=False))
    if codekey not in compiled:compiled[codekey]=m.compile(schema)
    compiled[codekey](instance);outcomes.append({'status':'accept','value':True})
   except m.JsonSchemaValueException as e:outcomes.append({'status':'reject','value':False,'error_class':type(e).__name__,'message':str(e),'failure_site':[(Path(t.filename).name,t.name,t.lineno) for t in traceback.extract_tb(e.__traceback__)[-1:]]})
   except Exception as e:outcomes.append({'status':'crash','error_class':type(e).__name__,'message':str(e),'failure_site':[(Path(t.filename).name,t.name,t.lineno) for t in traceback.extract_tb(e.__traceback__)[-1:]]})
 else:
  data=raw
  if row['kind']=='markup':
   try:data=json.loads(raw)['html'].encode()
   except Exception:return None
  accounting['invocations']+=2
  outcomes=[]
  for folder in row.get('pair','tk116:tk118').split(':'):
   w=worker(folder,row['kind']);w.proc.stdin.write((json.dumps({'b64':base64.b64encode(data).decode()})+'\n').encode());outcomes.append(json.loads(w._readline(3)))
 cache[key]=outcomes;return outcomes

def normalized(out):return (out['status'],canonical(wire(out.get('value')),'semantic'))
def signature(out,guard):
 if out is None:return None
 values=[normalized(o) for o in out];result=(values[0]==values[1],tuple(o['status'] for o in out))
 if guard in ('paths','reason','site'):result+=(tuple(o.get('error_class') if o['status']!='accept' else None for o in out),divergent_paths([v[1] for v in values],None))
 if guard in ('reason','site'):result+=(tuple(diagnostic_reason(o) if o['status']!='accept' else None for o in out),)
 if guard=='site':result+=(tuple(str(o.get('failure_site')) for o in out),)
 return result

def assertion(raw,row,out):
 if out is None:return None
 if row['kind']=='tomlroundtrip':return out[1]['status']=='accept' and out[1]['value']==raw.decode() and (out[0]['status']!='accept' or out[0]['value']!=raw.decode())
 expected=row.get('expected')
 return out[1]['status'] in ('accept','reject') and canonical(wire(out[1].get('value')),'semantic')==canonical(wire(expected),'semantic') and canonical(wire(out[0].get('value')),'semantic')!=canonical(wire(expected),'semantic')

def has_ref(value):return (isinstance(value,dict) and ('$ref'in value or any(has_ref(v) for v in value.values()))) or (isinstance(value,list) and any(has_ref(v) for v in value))
records=[]
for index,row in enumerate(candidates):
 cache={};compiled={}
 raw=base64.b64decode(row['original_b64']);record=dict(row,eligible=False)
 try:
  if row['kind']=='schema' and has_ref(json.loads(raw)['schema']):record['exclusion']='reference resolution excluded before compilation';records.append(record);continue
  if row['kind']=='toml':
   try:
    import tomllib;expected=tomllib.loads(raw.decode());row['expected']=json.loads(json.dumps(expected,default=str));record['expected']=row['expected']
   except Exception:record['exclusion']='stdlib reference does not accept source';records.append(record);continue
  before=details(raw,row);record['initial_outcomes']=before
  if normalized(before[0])==normalized(before[1]):record['exclusion']='old and fixed outcomes agree'
  elif not assertion(raw,row,before):record['exclusion']='fixed release does not satisfy independent assertion'
  else:
   span=None
   if row['kind'] in ('schema','markup'):
    wanted='instance' if row['kind']=='schema' else 'html'
    for k,v,parent in CST('json').pairs(CST('json').parse(raw)):
     if json.loads(raw[k[0]:k[1]])==wanted:span=(k[0],v[1]);break
   else:
    pos=None
    if row['kind']=='tomlroundtrip':
     outcome=before[0].get('value','').encode();pos=next((i for i,(a,b) in enumerate(zip(raw,outcome)) if a!=b),min(len(raw),len(outcome)))
    elif before[0]['status']!='accept':
     match=re.search(r'line (\d+)',before[0].get('message',''))
     if match:pos=sum(len(line) for line in raw.splitlines(keepends=True)[:max(0,int(match.group(1))-1)])
    if pos is not None:
     pos=min(pos,max(0,len(raw)-1));a=raw.rfind(b'\n',0,pos)+1;b=raw.find(b'\n',pos);span=(a,len(raw) if b<0 else b)
   if span is None or span[0]==span[1]:record['exclusion']='no supported automatic source interval'
   else:
    a,b=span;record.update(eligible=True,selected_span=span,reducers={})
    def fidelity(candidate,ids):
     positions=[j for j,i in enumerate(ids) if a<=i<b]
     return bool(positions) and positions==list(range(positions[0],positions[0]+b-a)) and [ids[j] for j in positions]==list(range(a,b))
    for mode in ['partition','paths','reason','site','assertion','source']:
     cache={};compiled={};invocations_before=accounting['invocations'];hits_before=accounting['cache_hits']
     target=signature(before,mode if mode in ('paths','reason','site') else 'partition');start=time.perf_counter();requests=[0];hits=[0];invoked=[0];seen=set()
     def predicate(candidate):
      requests[0]+=1
      if candidate in seen:hits[0]+=1
      else:seen.add(candidate);invoked[0]+=2
      outcome=details(candidate,row)
      return signature(outcome,mode if mode in ('paths','reason','site') else 'partition')==target and (mode!='assertion' or assertion(candidate,row,outcome))
     r=reduce_concrete(raw,'toml' if row['kind'].startswith('toml') else 'json',predicate,max_calls=128,origin_constraint=fidelity if mode=='source' else None)
     final=r.pop('data');ids=r['byte_origins'];after=details(final,row)
     r.update(result_b64=base64.b64encode(final).decode(),source_retained=fidelity(final,ids),assertion_retained=assertion(final,row,after),payload_exact=(exact_reference(json.loads(final).get('instance' if row['kind']=='schema' else 'html'))==exact_reference(json.loads(raw).get('instance' if row['kind']=='schema' else 'html'))) if row['kind'] in ('schema','markup') else None,wall_seconds=time.perf_counter()-start,predicate_requests=requests[0],byte_cache_hits=accounting['cache_hits']-hits_before,consumer_invocations=accounting['invocations']-invocations_before,final_outcomes=after)
     r['proxy_retained']={g:signature(after,g)==signature(before,g) for g in ('partition','paths','reason','site')}
     if row['kind'] in ('schema','markup'):r['source_metrics']=SourceAudit('json',raw).report(final,ids)
     else:r['source_metrics']={'association':'unverified for TOML in this byte-witness cohort','parent':'unverified'}
     record['reducers'][mode]=r
  records.append(record)
 except Exception as e:record['exclusion']='unclassified evaluation failure: '+type(e).__name__+': '+str(e);records.append(record)
 if (index+1)%100==0:print(index+1,'/',len(candidates),flush=True)
(P/'assertion-census.json').write_text(json.dumps(records,indent=2)+'\n')
print('candidates',len(records),'eligible',sum(r['eligible'] for r in records),collections.Counter(r['project'] for r in records if r['eligible']))
for w in workers.values():w.close()

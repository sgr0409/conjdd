"""Isolated serial scalability runs. All rows, failures and limits are retained.
Generated configuration tasks test framework costs, not new software defects.
Every method has the same observable predicate; fidelity scopes are reported
separately and sizes across distinct contracts are not superiority evidence.
"""
import sys,json,base64,time,resource,subprocess,hashlib,os,statistics
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
P=R/'benchmarks/revision5';P.mkdir(exist_ok=True)
METHODS=['Flat-K','CST-K','Strict-source','Tree','Hybrid','Picireny-source']
def generate():
 import yaml
 cases=[]
 for fmt in ['json','yaml']:
  for axis,levels in [('bytes',[1024,16384,131072,1048576]),('depth',[4,32,128]),('width',[4,32,256]),('collection',[4,32,256]),('duplicates',[2,8,32]),('witnesses',[1,4,16])]:
   for level in levels:
    tree={f'w{i}':f'BUG{i}' for i in range(level if axis=='witnesses' else 1)}
    tree.update(typed=123.45,padding='context'*64)
    if axis=='width':tree.update({f'noise{i}':i for i in range(level)})
    if axis=='collection':tree['items']=list(range(level))
    if axis=='depth':
     for d in range(level):tree={'wrapper':tree}
    if axis=='bytes':tree['padding']='x'*max(0,level-100)
    raw=json.dumps(tree,separators=(',',':')).encode() if fmt=='json' else yaml.safe_dump(tree,sort_keys=False,width=80).encode()
    if axis=='duplicates':
     duplicate=b','.join(b'"duplicate":1' for _ in range(level))
     raw=raw[:-1]+b','+duplicate+b'}' if fmt=='json' else raw+(b'duplicate: 1\n'*level)
    cases.append({'id':fmt+'-'+axis+'-'+str(level),'fmt':fmt,'axis':axis,'level':level,'source':'generated task','witness_count':level if axis=='witnesses' else 1,'original_b64':base64.b64encode(raw).decode(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 # One deterministic source per repository, selected by frozen manifest order.
 manifest=json.loads((R/'benchmarks/revision/production-manifest.json').read_text());seen=set()
 for item in manifest:
  if item.get('repository') in seen or not item.get('local'):continue
  path=R/item['local']
  if not path.exists():continue
  fmt=item['fmt']
  if fmt not in ('yaml','toml'):continue
  try:
   if fmt=='yaml':tree=yaml.safe_load(path.read_bytes())
   else:
    import tomllib;tree=tomllib.loads(path.read_text())
   if not isinstance(tree,dict):continue
  except Exception:continue
  seen.add(item['repository']);tree['_revision_probe']='BUG0'
  # Production carriers retain source bytes separately; injected task is labeled.
  from conjdd.toml_render import render_toml
  raw=yaml.safe_dump(tree,sort_keys=False).encode() if fmt=='yaml' else render_toml(tree,'canonical',80).encode()
  cases.append({'id':'production-'+item['repository'].replace('/','-'),'fmt':fmt,'axis':'production-carrier','level':1,'source':'frozen production configuration with injected sentinel task','upstream':item,'witness_count':1,'original_b64':base64.b64encode(raw).decode(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
  if len(seen)==3:break
 (P/'scalability-inputs.json').write_text(json.dumps(cases,indent=2)+'\n');return cases

def child(index,method,budget,compact,stream=False,type_cache=False):
 import yaml
 from conjdd.concrete import reduce_concrete,CST
 from conjdd.source_audit import SourceAudit,value_type_at
 from conjdd.reduction import Engine,Config
 from conjdd.picireny_adapter import reduce_picireny
 from conjdd.toml_render import render_toml
 row=json.loads((P/'scalability-inputs.json').read_text())[index];raw=base64.b64decode(row['original_b64']);fmt=row['fmt'];q=row['witness_count'];stats={'requests':0,'actual_invocations':0,'cache_hits':0,'constraint_seconds':0.,'oracle_seconds':0.};cache={}
 def parse(data):
  if fmt=='json':return json.loads(data)
  if fmt=='yaml':return yaml.safe_load(data)
  import tomllib;return tomllib.loads(data.decode())
 def sentinels(value):
  if isinstance(value,dict):return set().union(*(sentinels(v) for v in value.values())) if value else set()
  if isinstance(value,list):return set().union(*(sentinels(v) for v in value)) if value else set()
  return {value} if isinstance(value,str) else set()
 def keys(value):
  if isinstance(value,dict):return set(value).union(*(keys(v) for v in value.values()))
  if isinstance(value,list):return set().union(*(keys(v) for v in value)) if value else set()
  return set()
 start=time.perf_counter();tree=parse(raw);original_keys=keys(tree);wanted={f'BUG{i}' for i in range(q)}
 def predicate(candidate,unused=None):
  data=candidate.encode('utf8') if isinstance(candidate,str) else candidate;stats['requests']+=1;t=time.perf_counter()
  if data in cache:stats['cache_hits']+=1;yes=cache[data]
  else:
   stats['actual_invocations']+=1
   try:value=parse(data);yes=wanted<=sentinels(value) and keys(value)<=original_keys
   except Exception:yes=False
   cache[data]=yes
  stats['oracle_seconds']+=time.perf_counter()-t;return yes
 audit=SourceAudit(fmt,raw,cache_original_types=type_cache) if fmt in ('json','yaml') else None
 selected=[]
 if audit:
  selected=[(k,v) for k,v,_ in audit.original_pairs if value_type_at(fmt,raw,*v)=='str' and any(tag.encode() in raw[v[0]:v[1]] for tag in wanted)]
 def fidelity(data,ids):
  t=time.perf_counter()
  if audit is None:yes=False
  else:
   report=audit.report(data,ids);present={r['original_key_span'] for r in report['rows']}
   yes=audit.strict(data,ids) and all(k in present for k,v in selected)
  stats['constraint_seconds']+=time.perf_counter()-t;return yes
 setup=time.perf_counter()-start;discovery=0.;certificate_seconds=0.;abstention=None;result=None
 try:
  if method in ['Tree','Hybrid']:
   t=time.perf_counter()
   # Detect duplicate source paths before assigning dictionary identities.
   duplicate=False
   if audit:
    def path(key):
     val,parent=audit.key_origins[key]
     token=raw[key[0]:key[1]]
     try:name=json.loads(token) if fmt=='json' else yaml.safe_load(token)
     except Exception:name=repr(token)
     return (() if parent is None else path(parent))+(repr(name),)
    paths=[path(k) for k,v,p in audit.original_pairs];duplicate=len(paths)!=len(set(paths))
   render=(lambda t:json.dumps(t,separators=(',',':'))) if fmt=='json' else (lambda t:yaml.safe_dump(t,sort_keys=False)) if fmt=='yaml' else (lambda t:render_toml(t,'canonical',80))
   stable=not duplicate and predicate(render(tree))
   discovery=time.perf_counter()-t
   if not stable:
    if method=='Tree':abstention='ambiguous paths or unstable canonical reference'
    elif audit is not None:result=reduce_concrete(raw,fmt,predicate,max_calls=budget,origin_constraint=fidelity,compact_trace=compact)
    else:abstention='fallback source audit unsupported for format'
   else:
    class TimedEngine(Engine):
     def test(self,node):
      nonlocal certificate_seconds
      t=time.perf_counter()
      try:return super().test(node)
      finally:
       if self.phase=='certificate':certificate_seconds+=time.perf_counter()-t
    engine=TimedEngine(tree,render,predicate,Config(hoist=False,reflow=False,max_calls=budget,stream_structural=stream));result=engine.run();result['data']=result['text'].encode();result['byte_origins']=None
  elif method=='Picireny-source':
   if audit is None:abstention='source contract unsupported for format'
   else:result=reduce_picireny(raw,fmt,predicate,origin_constraint=fidelity,max_calls=budget)
  else:
   strong=method=='Strict-source'
   if strong and audit is None:abstention='source contract unsupported for format'
   else:result=reduce_concrete(raw,fmt,predicate,max_calls=budget,guarded=method!='Flat-K',token_first=method!='Flat-K',origin_constraint=fidelity if strong else None,compact_trace=compact)
 except Exception as e:abstention=type(e).__name__+': '+str(e)
 verification_start=time.perf_counter();verified_neighbors=0;independently_verified=None
 if result is not None:
  valid=predicate(result['data'])
  if result['certified']:
   independently_verified=True
   if result.get('byte_origins') is not None:
    ids=result['byte_origins']
    for pos in range(len(ids)):
     candidate_ids=ids[:pos]+ids[pos+1:];candidate=bytes(raw[i] for i in candidate_ids)
     allowed=(method=='Flat-K' or (fidelity(candidate,candidate_ids) if method in ('Strict-source','Picireny-source','Hybrid') else audit.permits(candidate,candidate_ids)))
     if allowed and predicate(candidate):independently_verified=False
     verified_neighbors+=1
   else:
    for _,_,neighbor in engine.neighbors():
     if predicate(engine.render(neighbor)):independently_verified=False
     verified_neighbors+=1
 independent_verification_seconds=time.perf_counter()-verification_start
 elapsed=time.perf_counter()-start;peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 # macOS ru_maxrss is bytes; other supported Unix systems use KiB.
 if sys.platform!='darwin':peak*=1024
 out={'protocol_version':2,'stream_structural':stream,'cache_original_types':type_cache,'independent_verification_seconds':independent_verification_seconds,'verified_neighbors':verified_neighbors,'independently_verified':independently_verified,'case':row['id'],'axis':row['axis'],'fmt':fmt,'input_bytes':len(raw),'method':method,'budget':budget,'compact_trace':compact,'wall_seconds':elapsed,'setup_seconds':setup,'discovery_seconds':discovery,'peak_python_process_rss_bytes':peak,'stats':stats,'abstention':abstention,'certificate_seconds':certificate_seconds,'certificate_time_scope':'separately measured final tree pass only; concrete final-pass timing unavailable','trace_storage_estimate_bytes':len(raw)*(4 if compact else 36),'trace_estimate_scope':'initial offset sequence payload estimate; excludes source bytes, containers, CST, caches and transient copies','fidelity_scope':'reference UID/edge/type and no-hoist parents' if method in ('Tree','Hybrid') and result is not None and result.get('byte_origins') is None else 'strict recognized source association/parent/type' if method in ('Strict-source','Picireny-source','Hybrid') else 'key vocabulary and recognized key spans' if method=='CST-K' else 'key vocabulary'}
 if result is not None:
  data=result['data'];ids=result.get('byte_origins');out.update(output_bytes=len(data),output_sha256=hashlib.sha256(data).hexdigest(),capped=result['capped'],certified=result['certified'],constraint_attempts=result.get('constraint_attempts'),valid=valid,payload_retention=all(tag.encode() in data for tag in wanted))
  if ids is not None and audit is not None:out['source_metrics']=audit.report(data,ids)
  else:out['reference_metrics']=result.get('provenance')
 print(json.dumps(out,default=str))

def run():
 cases=generate();records=[]
 jobs=[(i,m,64,rep,False) for i in range(len(cases)) for m in METHODS for rep in range(3)]
 # Budget sensitivity on one base case per format and the large size endpoints.
 subset=[i for i,r in enumerate(cases) if r['axis']=='bytes' and r['level'] in (1024,1048576)]
 jobs += [(i,m,b,0,False) for i in subset for m in METHODS for b in [16,128]]
 jobs += [(i,'Strict-source',64,rep,True) for i in subset for rep in range(3)]
 for j,(i,method,budget,rep,compact) in enumerate(jobs):
  cmd=[sys.executable,__file__,'child',str(i),method,str(budget),str(int(compact))];start=time.perf_counter()
  try:
   proc=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
   if proc.returncode==0:r=json.loads(proc.stdout.splitlines()[-1]);r['status']='completed'
   else:r={'case':cases[i]['id'],'method':method,'budget':budget,'compact_trace':compact,'status':'error','error':proc.stderr[-1500:]}
  except subprocess.TimeoutExpired:r={'case':cases[i]['id'],'method':method,'budget':budget,'compact_trace':compact,'status':'timeout','wall_limit_seconds':5}
  r.update(repeat=rep,total_process_seconds=time.perf_counter()-start);records.append(r)
  (P/'scalability.json').write_text(json.dumps(records,indent=2)+'\n')
  if (j+1)%30==0:print(j+1,'/',len(jobs),flush=True)
 print('completed',len(records),'runs on',len(cases),'cases',flush=True)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='child':child(int(sys.argv[2]),sys.argv[3],int(sys.argv[4]),bool(int(sys.argv[5])),bool(int(sys.argv[6])) if len(sys.argv)>6 else False,bool(int(sys.argv[7])) if len(sys.argv)>7 else False)
 else:run()

"""Actual Perses on an explicitly matched unique-path YAML contract.
The external predicate cannot recover occurrence traces for duplicate keys;
those tasks are NOT included or claimed to be an equivalent occurrence test.
Jackson-YAML frontend emits YAML; all methods use the same safe YAML consumer.
"""
import sys,json,base64,time,subprocess,tempfile,hashlib,os
import yaml
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
P=R/'benchmarks/revision6';JAR=R/'.tools/revision5-perses/perses_deploy.jar'
def nodes(value,path=()):
 yield path,value
 if isinstance(value,dict):
  for k,v in value.items():yield from nodes(v,path+(k,))
 elif isinstance(value,list):
  for i,v in enumerate(value):yield from nodes(v,path+(i,))
def contract(raw,original):
 try:
  value=yaml.safe_load(raw);old=dict(nodes(original));new=list(nodes(value))
  return any(v=='BUG' for p,v in new if isinstance(v,str)) and all(p in old and type(v) is type(old[p]) for p,v in new)
 except Exception:return False

def external(root):
 root=Path(root);state=json.loads((root/'state.json').read_text());raw=Path('input.yaml').read_bytes();state['attempts']+=1
 yes=False
 if state['calls']<256:
  state['calls']+=1;yes=contract(raw,json.loads((root/'original.json').read_text()))
 if yes and len(raw)<=state['best_bytes']:(root/'best.json').write_bytes(raw);state['best_bytes']=len(raw)
 (root/'state.json').write_text(json.dumps(state));raise SystemExit(0 if yes else 1)

def run():
 if not JAR.exists():
  import urllib.request
  record=json.loads((R/'benchmarks/revision5/perses.json').read_text());JAR.parent.mkdir(parents=True,exist_ok=True)
  urllib.request.urlretrieve(record['release_url'],JAR)
  if hashlib.sha256(JAR.read_bytes()).hexdigest()!=record['jar_sha256']:
   JAR.unlink();raise SystemExit('Perses release checksum mismatch; not executed')
 from conjdd.concrete import reduce_concrete
 from conjdd.picireny_adapter import reduce_picireny
 from conjdd.reduction import Engine,Config
 rows=json.loads((R/'benchmarks/revision2/fidelity.json').read_text());cases=[r for r in rows if r['fmt']=='yaml' and r['replicate']==0];out=[]
 extra=json.loads((R/'benchmarks/revision5/scalability-inputs.json').read_text())
 for item in extra:
  if item['fmt'] in ('json','yaml') and (item['axis'] in ('width','collection','witnesses') and item['level'] in (4,8,16) or item['axis']=='depth' and item['level']==4):
   cases.append({'fmt':item['fmt'],'family':item['id'],'original_b64':base64.b64encode(base64.b64decode(item['original_b64']).replace(b'BUG0',b'BUG')).decode()})
 cases=cases[:16]
 (P/'path-tools-protocol.json').write_text(json.dumps({'cases':cases,'selection':'four previous YAML fixtures followed by frozen scalability-manifest order over small width/collection/witness/depth tasks, first sixteen total; normalize BUG0 to the common BUG sentinel before freezing; no new bug claim','budget':256,'wall_limit_seconds':20},indent=2)+'\n')
 for row in cases:
  raw=base64.b64decode(row['original_b64']);original=yaml.safe_load(raw);result={'family':row['family'],'original_b64':row['original_b64'],'contract':'retained unique key/index paths, native types, BUG; no occurrence-span claim','budget':256,'methods':{}}
  for method in ['Perses','GTR','CST-path','Picireny','Tree']:
   start=time.perf_counter();calls=0;capped=False;error=None
   def pred(candidate,unused=None):
    nonlocal calls
    from conjdd.reduction import Budget
    if calls>=256:raise Budget('shared predicate budget')
    calls+=1;return contract(candidate.encode() if isinstance(candidate,str) else candidate,original)
   try:
    if method in ('Perses','GTR'):
     with tempfile.TemporaryDirectory() as directory:
      root=Path(directory).resolve();(root/'input.yaml').write_bytes(raw);(root/'best.json').write_bytes(raw);(root/'original.json').write_text(json.dumps(original));(root/'state.json').write_text(json.dumps({'calls':0,'attempts':0,'best_bytes':len(raw)}))
      script=root/'test.py';script.write_text('#!'+sys.executable+'\nimport sys\nsys.path[:0]='+repr([str(R/'benchmarks'),str(R/'src')])+'\nfrom revision6_path_tools import external\nexternal('+repr(str(root))+')\n');script.chmod(0o755)
      command=['java','-jar',str(JAR),'--input-file',str(root/'input.yaml'),'--test-script',str(script),'--lang','jackson-yaml','--code-format','YAML_FORMAT','--threads','1','--query-caching','false','--edit-caching','false','--pass-level-caching','false','--output-dir',str(root/'output')]
      if method=='GTR':command=[str(R/'.tools/node/bin/node'),str(R/'benchmarks/revision6_gtr.js'),str(root),sys.executable,str(script),str(R/'.tools/revision6-tools/GTR')]
      try:proc=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=20);error=None if proc.returncode==0 else proc.stderr[-12000:]
      except subprocess.TimeoutExpired:capped=True
      state=json.loads((root/'state.json').read_text());calls=state['calls'];best=(root/'best.json').read_bytes();capped|=calls>=256
      details={'external_attempts':state['attempts'],'frontend':'Jackson YAML' if method=='Perses' else 'new JSON tree adapter, original GTR tryAll=true, no trained grammar model','query_cache':False}
    elif method=='Tree':
     e=Engine(original,lambda t:yaml.safe_dump(t,sort_keys=False),pred,Config(hoist=False,reflow=False,max_calls=256));r=e.run();best=r['text'].encode();capped=r['capped'];details={}
    elif method=='Picireny':
     r=reduce_picireny(raw,'yaml',lambda candidate:contract(candidate,original),max_calls=256,byte_finish=False,guarded=False,configuration_cache=False);calls=r['calls'];best=r['data'];capped=r['capped'];details={}
    else:
     r=reduce_concrete(raw,'yaml',pred,max_calls=256,guarded=False);best=r['data'];capped=r['capped'];details={}
    # Same declared byte finish, using only remaining consumer budget.
    certified=False;before_finish=calls
    if calls<256:
     finish=reduce_concrete(best,'yaml',pred,max_calls=256-calls,guarded=False,token_first=False);best=finish['data'];certified=finish['certified'];capped|=finish['capped']
    result['methods'][method]={'bytes':len(best),'result_b64':base64.b64encode(best).decode(),'calls':calls,'valid':contract(best,original),'capped':capped,'certified_byte_finish':certified,'wall_seconds':time.perf_counter()-start,'error':error,'pre_finish_calls':before_finish,**details}
   except Exception as exc:result['methods'][method]={'error':type(exc).__name__+': '+str(exc),'wall_seconds':time.perf_counter()-start}
  out.append(result)
  (P/'path-tools-checkpoint.json').write_text(json.dumps(out,indent=2)+'\n')
  print(len(out),'/',len(cases),row['family'],flush=True)
 (P/'path-tools.json').write_text(json.dumps({'jar_sha256':hashlib.sha256(JAR.read_bytes()).hexdigest(),'release':'v2.8','release_url':'https://github.com/uw-pluverse/perses/releases/download/v2.8/perses_deploy.jar','cases':out},indent=2)+'\n');print('finished',len(out),'matched YAML path-contract cases')
if __name__=='__main__':run()

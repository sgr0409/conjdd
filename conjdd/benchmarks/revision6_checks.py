"""New controlled checks, independent exhaustive replay and conservative selection.
No constructed case is represented as an upstream defect or developer study.
The held-out inputs are new to prior revisions, not an independent human sample.
"""
import sys,json,base64,time,random,itertools,statistics,hashlib,inspect
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from conjdd.concrete import reduce_concrete
from conjdd.source_audit import SourceAudit
from conjdd.certification import replay_byte_neighborhood
from conjdd.stability import reduce_repeated,UnstableOracle
from conjdd.selection import select_configuration
from revision6_minimal import reduce_minimal
P=R/'benchmarks/revision6';P.mkdir(exist_ok=True);rng=random.Random(20261221)
b64=lambda x:base64.b64encode(x).decode()
# Freeze the complete designed corpus and eligibility/contract policy first.
cases=[]
for fmt in ['json','yaml','toml']:
 for family in ['nested','duplicates','mixed','malformed']:
  token='BUG'+str(rng.randrange(10**8))
  if fmt=='json':
   tree={'outer':{'target':token,'flag':True,'number':12.30},'noise':'unrelated '+str(rng.randrange(10**6))}
   raw=json.dumps(tree,separators=(',',':')).encode()
   if family=='duplicates':raw=raw[:-1]+b',"noise":"extra"}'
   if family=='malformed':raw=raw[:-1]
  elif fmt=='yaml':
   raw=f'outer:\n  target: {token}\n  flag: true\n  number: 12.30\nnoise: unrelated {rng.randrange(10**6)}\n'.encode()
   if family=='duplicates':raw+=b'noise: extra\n'
   if family=='mixed':raw+=b'alias: &a [true, 1, text]\nuse: *a\n'
   if family=='malformed':raw+=b'broken: [unclosed\n'
  else:
   raw=f'noise = "unrelated {rng.randrange(10**6)}"\n[outer]\ntarget = "{token}"\nflag = true\nnumber = 12.30\n'.encode()
   if family=='duplicates':raw+=f'target = "{token}"\n'.encode()
   if family=='malformed':raw+=b'broken = [\n'
  a=raw.index(token.encode());w=(a,a+len(token))
  for requirement in ['signature','source-interval','association']:
   cases.append({'id':fmt+'-'+family+'-'+requirement,'fmt':fmt,'family':family,'raw_b64':b64(raw),'token':token,'requirement':requirement,'witness':w,'sha256':hashlib.sha256(raw).hexdigest()})
(P/'selection-protocol.json').write_text(json.dumps({'seed':20261221,'frozen_before_execution':True,'origin':'new authored holdout from prior-revision tuning, not an independent defect/developer sample','requirements':'signature; exact token byte interval; supported source association/type/parent audit','budget':128,'cases':cases},indent=2)+'\n')
# Minimal producer comparison and global optima for short nonmonotonic predicates.
small=[]
for n in [6,8,10,12]:
 for family in ['monotonic','nonmonotonic','simultaneous']:
  for source in [False,True]:
   raw=bytes(range(65,65+n));required=n//2
   if family=='monotonic':pred=lambda x:raw[required] in x
   elif family=='simultaneous':pred=lambda x:x in (raw,raw[1:-1],raw[:1])
   else:
    accepted={raw,raw[required:required+1],raw[:3]}
    for mask in range(1<<n):
     data=bytes(raw[k] for k in range(n) if mask>>k&1)
     if rng.random()<.01:accepted.add(data)
    pred=lambda x:x in accepted
   fidelity=(lambda data,ids:required in ids) if source else (lambda data,ids:True)
   optimum=n;states=0;accepted_truth=[]
   for mask in range(1<<n):
    ids=[i for i in range(n) if mask>>i&1];data=bytes(raw[i] for i in ids);states+=1
    if pred(data):accepted_truth.append(b64(data))
    if fidelity(data,ids) and pred(data):optimum=min(optimum,len(data))
   row={'n':n,'family':family,'source_required':source,'original_b64':b64(raw),'required_offset':required if source else None,'predicate_true_b64':accepted_truth,'global_minimum_bytes':optimum,'exhaustive_states':states,'methods':{}}
   for name,run in [('minimal',lambda:reduce_minimal(raw,pred,fidelity,1000)),('framework',lambda:reduce_concrete(raw,'json',pred,1000,guarded=False,token_first=False,origin_constraint=fidelity))]:
    start=time.perf_counter();out=run();search=time.perf_counter()-start;t=time.perf_counter();replay=replay_byte_neighborhood(raw,out['data'],out['byte_origins'],pred,fidelity);verify=time.perf_counter()-t
    row['methods'][name]={'output_b64':b64(out['data']),'bytes':len(out['data']),'requests':out['calls'],'attempts':out['constraint_attempts'],'search_seconds':search,'verification_seconds':verify,'globally_optimal':len(out['data'])==optimum,'absolute_gap':len(out['data'])-optimum,'replay':replay,'claimed_certificate':out['certified'],'capped':out['capped']}
   small.append(row)
(P/'exhaustive-minimal.json').write_text(json.dumps({'cases':small,'scope':'All subsequences of each short unique-byte source; not all structured trees or predicates. Source cases have a required original offset.','minimal_source_nonblank_lines':sum(bool(x.strip()) and not x.lstrip().startswith('#') for x in inspect.getsource(reduce_minimal).splitlines()),'shared_verifier':'conjdd.certification.replay_byte_neighborhood; independently enumerates offsets, not search-generated candidates'},indent=2)+'\n')
print('exhaustive/minimal',len(small),flush=True)
# Controlled unstable outcomes: byte caches deliberately disabled.
unstable=[]
for probability in [0.,.05,.2]:
 for seed in range(12):
  for mode in ['unchecked','repeated']:
   rr=random.Random(seed);invocations=[0]
   def predicate(raw):
    invocations[0]+=1;yes=b'BUG' in raw
    return not yes if rr.random()<probability else yes
   row={'flip_probability':probability,'seed':seed,'mode':mode,'cache':'none'}
   try:
    if mode=='unchecked':out=reduce_concrete(b'{"k":"BUG"}','json',predicate,128,guarded=False)
    else:out=reduce_repeated(b'{"k":"BUG"}','json',predicate,repeats=3,max_calls=128,guarded=False)
    fresh=[predicate(out['data']) for _ in range(50)]
    row.update(returned=True,claimed_certificate=out['certified'],fresh_accepts=sum(fresh),fresh_observations=50,output_b64=b64(out['data']),capped=out['capped'],sampled_neighborhood_complete=out.get('sampled_neighborhood_complete'))
   except (UnstableOracle,ValueError,AssertionError) as e:row.update(returned=False,error=type(e).__name__+': '+str(e),claimed_certificate=False)
   row['invocations_including_fresh_checks']=invocations[0];unstable.append(row)
(P/'instability.json').write_text(json.dumps({'runs':unstable,'scope':'Independent Bernoulli flips around a synthetic substring predicate. Finite repetitions detect only observed instability; repeated mode never issues deterministic certificates.'},indent=2)+'\n')
print('instability',len(unstable),flush=True)
# Selection execution; all outputs independently checked against requested scope.
selected=[]
def execute(row,method):
 raw=base64.b64decode(row['raw_b64']);fmt=row['fmt'];token=row['token'].encode();wanted=tuple(row['witness']);audit=SourceAudit(fmt,raw) if fmt in ('json','yaml') else None
 pred=lambda data:token in data
 def interval(data,ids):
  return all(i in ids for i in range(*wanted))
 def requested(data,ids):
  if row['requirement']=='signature':return pred(data)
  if row['requirement']=='source-interval':return pred(data) and interval(data,ids)
  return pred(data) and audit is not None and bool(audit.report(data,ids)['rows']) and audit.strict(data,ids)
 options={'max_calls':128};begin=time.perf_counter();discovery=0;name=method
 if method=='selected':
  decision=select_configuration(raw,fmt,row['requirement'],witness=wanted)
  if decision['abstention']:return {'abstention':decision['abstention'],'seconds':time.perf_counter()-begin,'requested_verified':None,'selected':None,'discovery_calls':0}
  name=decision['configuration']
 try:
  if name=='Source-interval':options.update(origin_constraint=interval)
  elif name=='Strict-source':
   if audit is None:return {'abstention':'unsupported source audit','requested_verified':None,'seconds':time.perf_counter()-begin,'discovery_calls':0}
   options.update(origin_constraint=audit.strict)
  if name=='Hybrid':
   # Explicit canonical-only tree-first/CST control for these sentinel tasks.
   import yaml,tomllib
   from conjdd.reduction import Engine,Config
   from conjdd.toml_render import render_toml
   try:
    value=json.loads(raw) if fmt=='json' else yaml.safe_load(raw) if fmt=='yaml' else tomllib.loads(raw.decode())
    render=(lambda x:json.dumps(x,separators=(',',':'))) if fmt=='json' else (lambda x:yaml.safe_dump(x,sort_keys=False)) if fmt=='yaml' else (lambda x:render_toml(x,'canonical',80))
    discovery+=1;stable=pred(render(value).encode())
   except Exception:stable=False
   if stable:
    out=Engine(value,render,lambda text,tree:pred(text.encode()),Config(hoist=False,reflow=False,max_calls=128)).run()
    data=out['text'].encode();ids=None
   else:
    out=reduce_concrete(raw,fmt,pred,**options);data=out['data'];ids=out['byte_origins']
  else:
   out=reduce_concrete(raw,fmt,pred,**options);data=out['data'];ids=out['byte_origins']
  good=(requested(data,ids) if ids is not None else pred(data) if row['requirement']=='signature' else None)
  return {'selected':name,'requested_verified':good,'observable_valid':pred(data),'bytes':len(data),'result_b64':b64(data),'origins':list(ids) if ids is not None else None,'requests':out['calls'],'capped':out['capped'],'seconds':time.perf_counter()-begin,'discovery_calls':discovery,'unverified_reason':'canonical tree does not carry an original-source bridge' if good is None else None}
 except ValueError as error:return {'selected':name,'abstention':str(error),'requested_verified':None,'seconds':time.perf_counter()-begin,'discovery_calls':discovery}
for i,row in enumerate(cases):
 selected.append({**row,'methods':{m:execute(row,m) for m in ['selected','CST-K','Strict-source','Hybrid']}})
(P/'selection.json').write_text(json.dumps({'cases':selected,'scope':'New constructed holdout tasks; Hybrid here uses only one canonical renderer, not the historical multi-profile policy. Source contracts never inferred from tree-only output.'},indent=2)+'\n')
print('selection',len(selected),flush=True)
# Malformed/adversarial reports and negative source-witness controls.
malformed=[]
for fmt,raw in [('json',b'{"a":{"k":"BUG"},"b":'),('json',b'{"k":"BUG","k":'),('json',b'{"a":"BUG""b":1}'),('yaml',b'outer:\n  k: BUG\nbroken: [\n'),('yaml',b'a: &a {k: BUG}\nb: *a\n'),('json',b'"BUG"')]:
 a=SourceAudit(fmt,raw);report=a.report(raw,list(range(len(raw))));decision=select_configuration(raw,fmt,'association');malformed.append({'fmt':fmt,'raw_b64':b64(raw),'report':report,'strict':a.strict(raw,list(range(len(raw)))),'association_selection':decision})
(P/'malformed.json').write_text(json.dumps(malformed,indent=2)+'\n')
negative=[]
for padding in [0,16,128]:
 raw=json.dumps({'irrelevant':'x'*padding,'cause':'BUG','alternative':'BUG'}).encode();a=raw.index(b'"irrelevant"');b=raw.index(b',');w=set(range(a,b))
 def pred(data):
  try:return 'BUG' in json.loads(data).values()
  except Exception:return False
 def assertion(data):
  try:return json.loads(data).get('cause')=='BUG'
  except Exception:return False
 def fidelity(data,ids):return w<=set(ids)
 row={'padding':padding,'raw_b64':b64(raw),'witness_rule':'first original key/value field, deliberately irrelevant to the declared cause assertion','methods':{}}
 for method in ['ordinary','source-irrelevant','assertion']:
  out=reduce_concrete(raw,'json',lambda d:pred(d) and (method!='assertion' or assertion(d)),1000,origin_constraint=fidelity if method=='source-irrelevant' else None,recursive_pairs=True)
  row['methods'][method]={'bytes':out['bytes'],'assertion_retained':assertion(out['data']),'witness_retained':w<=set(out['byte_origins']),'calls':out['calls'],'result_b64':b64(out['data']),'certified':out['certified']}
 negative.append(row)
(P/'negative-witnesses.json').write_text(json.dumps({'cases':negative,'scope':'Designed counterexamples, not software defects. A retained arbitrary source interval is not sufficient to retain an independently specified assertion.'},indent=2)+'\n')
print('malformed/negative',len(malformed),len(negative),flush=True)

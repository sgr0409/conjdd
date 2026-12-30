"""Authors' ProbDD core (mechanical Python 2-to-3 syntax port), trace contract.
The original algorithm's PASS branch commits an admissible deletion. Its
internal original-offset history is retained; no byte-only oracle cache.
"""
import sys,json,base64,time,contextlib,random
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'.tools/revision6-tools')]
from probdd_port.prob_dd import ProbDD
from probdd_port.outcome_cache import OutcomeCache
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
from conjdd.reduction import Budget
from conjdd.certification import replay_byte_neighborhood
import yaml
P=R/'benchmarks/revision6';rows=json.loads((R/'benchmarks/revision3/occurrences.json').read_text());out=[]
def bug(v):return any(bug(x) for x in v.values()) if isinstance(v,dict) else any(bug(x) for x in v) if isinstance(v,list) else v=='BUG'
for i,row in enumerate(rows):
 raw=base64.b64decode(row['original_b64']);fmt=row['format'];audit=SourceAudit(fmt,raw);required={tuple(k) for k in row['required_spans']};values=[v for k,v,_ in audit.original_pairs if k in required]
 def fidelity(data,ids):return audit.strict(data,ids) and required<={r['original_key_span'] for r in audit.report(data,ids)['rows']} and all(set(range(*v))<=set(ids) for v in values)
 def predicate(data):
  try:return bug(json.loads(data) if fmt=='json' else yaml.safe_load(data))
  except Exception:return False
 stats={'calls':0,'attempts':0};state={'ids':list(range(len(raw)))};start=time.perf_counter();capped=False;random.seed(20261221)
 def test(ids,config_id):
  stats['attempts']+=1
  if stats['calls']>=3000 or stats['attempts']>12000:raise Budget('same request/constraint bound')
  data=bytes(raw[j] for j in ids)
  if not fidelity(data,ids):return 'FAIL'
  stats['calls']+=1;yes=predicate(data)
  if yes:state['ids']=list(ids)
  return 'PASS' if yes else 'FAIL'
 try:
  with (P/'probdd-algorithm.log').open('a') as log,contextlib.redirect_stdout(log):
   ids=ProbDD(test,cache=OutcomeCache())(list(range(len(raw))))
  state['ids']=list(ids)
 except Budget:capped=True
 ids=state['ids'];data=bytes(raw[j] for j in ids);before=stats.copy();certified=False
 if stats['calls']<3000 and stats['attempts']<12000:
  def composed(d,local):return fidelity(d,[ids[k] for k in local])
  finish=reduce_concrete(data,fmt,predicate,max_calls=3000-stats['calls'],origin_constraint=composed,guarded=True,token_first=False)
  data=finish['data'];ids=[ids[j] for j in finish['byte_origins']];stats['calls']+=finish['calls'];stats['attempts']+=finish['constraint_attempts'];certified=finish['certified'];capped|=finish['capped']
 replay=replay_byte_neighborhood(raw,data,ids,predicate,fidelity) if certified else None
 out.append({'case':i,'format':fmt,'shape':row['shape'],'context':row['context'],'choice':row['choice'],'budget':3000,'original_b64':row['original_b64'],'required_spans':row['required_spans'],'result_b64':base64.b64encode(data).decode(),'byte_origins':ids,'bytes':len(data),'valid':predicate(data),'retained':fidelity(data,ids),'certified':certified,'capped':capped,'calls':stats['calls'],'constraint_attempts':stats['attempts'],'pre_finish':before,'wall_seconds_including_replay':time.perf_counter()-start,'replay':replay})
 if i%8==0:print(i+1,'/',len(rows),flush=True)
(P/'probdd-occurrences.json').write_text(json.dumps({'cases':out,'implementation':'Amocy-Wang/ProbDD core b01969ebf47fc35cb9cbd4c074227d84c097794e; mechanical lib2to3 syntax conversion','cache_scope':'No added byte outcome cache; official original-offset inference/history remains. Budget counts callback consumer requests; internal inferred outcomes are not parser calls.','certificate_scope':'Only the added shared remaining-budget single-byte finish is independently replayed; no certificate is attributed to the official algorithm itself.'},indent=2)+'\n')
print('official ProbDD completed',len(out))

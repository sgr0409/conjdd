"""Published Picireny under the exact nested source-occurrence contract.
Same 48 originals, required spans, original selected scalar bytes, budget,
key-span guard, strict association audit and single-byte final certificate.
"""
import sys,json,base64,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
import yaml
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
from conjdd.picireny_adapter import reduce_picireny
P=R/'benchmarks/revision4';P.mkdir(exist_ok=True)
rows=json.loads((R/'benchmarks/revision3/occurrences.json').read_text());results=[]
def has_bug(v):
 return any(has_bug(x) for x in v.values()) if isinstance(v,dict) else any(has_bug(x) for x in v) if isinstance(v,list) else v=='BUG'
for i,row in enumerate(rows):
 data=base64.b64decode(row['original_b64']);fmt=row['format'];audit=SourceAudit(fmt,data);required={tuple(k) for k in row['required_spans']};values=[v for k,v,_ in audit.original_pairs if k in required]
 def fidelity(raw,ids):return audit.strict(raw,ids) and required<={r['original_key_span'] for r in audit.report(raw,ids)['rows']} and all(set(range(*v))<=set(ids) for v in values)
 def predicate(raw):
  try:return has_bug(json.loads(raw) if fmt=='json' else yaml.safe_load(raw))
  except Exception:return False
 result={k:v for k,v in row.items() if k!='reducers'};result['budget']=3000;result['methods']={}
 for method in ['Pair-source','Picireny-source','Picireny-source+bytes']:
  out=reduce_concrete(data,fmt,predicate,max_calls=3000,origin_constraint=fidelity,recursive_pairs=True) if method=='Pair-source' else reduce_picireny(data,fmt,predicate,origin_constraint=fidelity,max_calls=3000,byte_finish=method.endswith('+bytes'))
  raw=out.pop('data');out.update(result_b64=base64.b64encode(raw).decode(),retained=fidelity(raw,out['byte_origins']),valid=predicate(raw))
  if method=='Pair-source':assert raw==base64.b64decode(row['reducers']['Pair-source']['result_b64'])
  result['methods'][method]=out
 results.append(result)
(P/'picireny-occurrences.json').write_text(json.dumps(results,indent=2)+'\n')
print({m:{'retained':sum(r['methods'][m]['retained'] for r in results),'capped':sum(r['methods'][m]['capped'] for r in results)} for m in results[0]['methods']})

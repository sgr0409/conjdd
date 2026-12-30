"""Same bytes, distinguishable source occurrence: producer-aware controls."""
import sys,json,base64,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
P=R/'benchmarks/revision2';examples=json.loads((P/'occurrence-ambiguity.json').read_text())
expanded=[]
for item in examples:
 data=base64.b64decode(item['original_b64']);audit=SourceAudit('json',data)
 for index,(span,_,_) in enumerate(audit.original_pairs):
  row=copy.deepcopy(item);row['required_source_occurrence']=span;row['requested_occurrence']=index;expanded.append(row)
examples=expanded
for row in examples:
 data=base64.b64decode(row['original_b64']);audit=SourceAudit('json',data);required=tuple(row['required_source_occurrence']);row['reductions']={}
 keyset=set(json.loads(data))
 def pred(raw):
  try:return isinstance(json.loads(raw),dict) and set(json.loads(raw))<=keyset and 'BUG'in json.loads(raw).values()
  except Exception:return False
 for name in ['Flat-K','CST-K','Pair-K','Pair-source-chosen']:
  def chosen(raw,ids):return audit.strict(raw,ids) and any(r['original_key_span']==required for r in audit.report(raw,ids)['rows'])
  out=reduce_concrete(data,'json',pred,guarded=name!='Flat-K',token_first=name!='Flat-K',origin_constraint=chosen if name=='Pair-source-chosen' else None,pair_first=name.startswith('Pair'))
  passed=chosen(out['data'],out['byte_origins']) and len(audit.report(out['data'],out['byte_origins'])['rows'])==1;out.pop('data',None);out['chosen_source_occurrence_retained']=passed;row['reductions'][name]=out
(P/'occurrence-reductions.json').write_text(json.dumps(examples,indent=2));print('source occurrence controls completed')

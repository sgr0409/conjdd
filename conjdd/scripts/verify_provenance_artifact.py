"""Independent executable checks of recorded traces and declared certificates.
Run from the extracted conjdd root: PYTHONPATH=src python scripts/verify_provenance_artifact.py
Requires the declared PyYAML/Tree-sitter environment; no network or consumers.
This finite check is not a machine-checked proof or a universal causal claim.
"""
import sys,json,base64,copy,collections
from pathlib import Path
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
import yaml
from conjdd.source_audit import SourceAudit,valid_deletion_trace
from conjdd.concrete import reduce_concrete
from conjdd.reduction import Engine,Config,unwrap,walk

def verify():
 counts=collections.Counter()
 # Enumerate genuine enabled operators, then adversarially corrupt identities.
 for value in [{'outer':{'k':'BUG','n':12},'keep':['BUG',1.2]}, {'a':True,'b':'BUG'}, ['a','BUG',{'k':3}]]:
  for hoist in [False,True]:
   engine=Engine(value,lambda t:json.dumps(t),lambda text,tree:'BUG'in text,Config(hoist=hoist,reflow=False))
   for _,_,candidate in engine.neighbors():
    audit=engine.origins.audit(candidate)
    assert all(audit[k] for k in ['node_provenance','key_value_binding','scalar_type'])
    if not hoist:assert audit['original_parent']
    counts['constructed_tree_neighbors']+=1
   result=engine.run();assert result['certified'] and not result['capped']
   for _,_,candidate in engine.neighbors():
    assert 'BUG' not in engine.render(candidate);counts['independently_replayed_tree_neighbors']+=1
   bad=replace(engine.root,uid=10**9);assert not engine.origins.audit(bad)['node_provenance'];counts['corrupted_nodes_rejected']+=1
 engine=Engine({'a':'BUG','b':'other'},json.dumps,lambda text,tree:'BUG'in text,Config(reflow=False))
 root=engine.root;e0,e1=root.edges
 rebound=replace(root,edges=(replace(e0,child=e1.child),))
 assert not engine.origins.audit(rebound)['key_value_binding'];counts['corrupted_edge_binding_rejected']+=1
 numeric=Engine({'a':1,'b':'BUG'},json.dumps,lambda text,tree:True,Config(reflow=False))
 e=numeric.root.edges[0];wrong=replace(numeric.root,edges=(replace(e,child=replace(e.child,value=1.0)),)+numeric.root.edges[1:])
 assert not numeric.origins.audit(wrong)['scalar_type'];counts['corrupted_scalar_type_rejected']+=1
 # Actual reducer: trace-dependent fidelity must run before byte-only memoization.
 original=b'{"k":"BUG","k":"BUG"}';audit=SourceAudit('json',original);wanted=audit.original_pairs[1][0];decisions=[];cache={}
 def fidelity(raw,ids):
  yes=audit.strict(raw,ids) and wanted in [r['original_key_span'] for r in audit.report(raw,ids)['rows']]
  decisions.append((raw,tuple(ids),yes));return yes
 def oracle(raw):
  if raw not in cache:
   try:cache[raw]=json.loads(raw).get('k')=='BUG'
   except Exception:cache[raw]=False
  return cache[raw]
 result=reduce_concrete(original,'json',oracle,origin_constraint=fidelity,pair_first=True)
 candidate=b'{"k":"BUG"}'
 assert oracle(candidate) # prime only the trace-independent consumer cache
 for key,value,_ in audit.original_pairs:
  ids=[0]+list(range(key[0],value[1]))+[len(original)-1]
  assert bytes(original[i] for i in ids)==candidate
  fidelity(candidate,ids) # explicitly replay both producer traces
 same=[(ids,yes) for raw,ids,yes in decisions if raw==b'{"k":"BUG"}']
 assert any(yes for ids,yes in same) and any(not yes for ids,yes in same)
 # A deliberately unsafe full-predicate byte cache must disagree with the
 # fresh trace-aware decision. This regression detects conflating those caches.
 false_trace=next(ids for ids,yes in same if not yes);true_trace=next(ids for ids,yes in same if yes)
 unsafe={candidate:fidelity(candidate,false_trace) and oracle(candidate)}
 assert unsafe[candidate] is False and fidelity(candidate,true_trace) and oracle(candidate)
 counts['unsafe_full_predicate_byte_cache_counterexample']+=1
 assert fidelity(result['data'],result['byte_origins']) and result['certified'];counts['same_bytes_opposite_trace_decisions']+=1
 # Adversarial trace and unmeasurable YAML value types must not certify.
 assert not audit.strict(b'{"k":"BUG"}',list(range(11)))
 assert not valid_deletion_trace(original,original,list(reversed(range(len(original)))))
 assert not audit.strict(original,[0]*len(original));counts['corrupted_source_traces_rejected']+=3
 alias=b'a: &x 1\nb: *x\n';assert not SourceAudit('yaml',alias).strict(alias,list(range(len(alias))));counts['unmeasurable_alias_association_abstained']+=1
 # Replay every committed single-byte certificate in the matched comparison.
 p=R/'benchmarks/revision4/picireny-occurrences.json'
 assert p.is_file(),'recorded matched source comparison is required'
 if p.exists():
  for row in json.loads(p.read_text()):
   original=base64.b64decode(row['original_b64']);fmt=row['format'];a=SourceAudit(fmt,original);required={tuple(k) for k in row['required_spans']};regions=[v for k,v,_ in a.original_pairs if k in required]
   def contains(v):return any(contains(x) for x in v.values()) if isinstance(v,dict) else any(contains(x) for x in v) if isinstance(v,list) else v=='BUG'
   def interesting(raw,ids):
    if not a.strict(raw,ids) or not required<={r['original_key_span'] for r in a.report(raw,ids)['rows']} or not all(set(range(*v))<=set(ids) for v in regions):return False
    try:return contains(json.loads(raw) if fmt=='json' else yaml.safe_load(raw))
    except Exception:return False
   for mode,out in row['methods'].items():
    raw=base64.b64decode(out['result_b64']);ids=out['byte_origins'];assert valid_deletion_trace(original,raw,ids) and interesting(raw,ids);counts['matched_valid_traces']+=1
    if not out['certified']:continue
    assert not out['capped']
    for i in range(len(ids)):
     reduced=ids[:i]+ids[i+1:];candidate=bytes(original[j] for j in reduced)
     assert not interesting(candidate,reduced),(row['shape'],mode,i)
     counts['independently_replayed_single_byte_neighbors']+=1
    counts['independently_replayed_byte_certificates']+=1
 # Budget and disabled verification cannot carry local certificates.
 capped=reduce_concrete(b'{"k":"BUG"}','json',lambda raw:True,max_calls=1)
 assert capped['capped'] and not capped['certified']
 unverified=Engine({'k':'BUG'},json.dumps,lambda text,tree:'BUG'in text,Config(post_window=0,reflow=False)).run()
 assert not unverified['certified'];counts['uncertified_states_checked']+=2
 return dict(counts)
if __name__=='__main__':
 report={'checks':verify(),'scope':'finite independent replay and adversarial checks; formal operator arguments are in the manuscript'}
 print(json.dumps(report,indent=2))

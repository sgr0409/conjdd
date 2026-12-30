"""96 controlled source-fidelity fixtures; not 96 software defects."""
import sys,json,random,copy,base64,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
from conjdd.reduction import Engine,Config,walk
import yaml
P=R/'benchmarks/revision2';results=[]
def parse(fmt,data):return json.loads(data) if fmt=='json' else yaml.safe_load(data)
def flatkeys(value):
 if isinstance(value,dict):return set(value).union(*(flatkeys(v) for v in value.values()))
 if isinstance(value,list):return set().union(*(flatkeys(v) for v in value))
 return set()
def contains(value):
 if isinstance(value,dict):return any(contains(v) for v in value.values())
 if isinstance(value,list):return any(contains(v) for v in value)
 return isinstance(value,str) and 'BUG' in value
for fmt in ['json','yaml']:
 for family in ['parent-hoist','value-root-kind','scalar-type','repeated-names']:
  for i in range(12):
   tree={'service':{'port':8080,'message':'BUG'},'database':{'port':5432},'noise':i}
   if family=='value-root-kind':tree={'required':{'payload':'BUG'},'other':{'payload':'unused'},'noise':i}
   elif family=='scalar-type':tree={'required':'BUG','measure':float(1000+i),'noise':i}
   elif family=='repeated-names':tree={'left':{'token':'BUG'},'right':{'token':str(i)},'noise':i}
   tree['padding']='unrelated '+str(i)*((i+1)*2)
   render=(lambda t:json.dumps(t,ensure_ascii=True,separators=(',',':'))) if fmt=='json' else (lambda t:yaml.safe_dump(t,sort_keys=False))
   data=render(tree).encode();audit=SourceAudit(fmt,data);keys=flatkeys(tree)
   def predicate(candidate,unused=None):
    try:
     t=parse(fmt,candidate)
     return isinstance(t,dict) and contains(t) and flatkeys(t)<=keys and (family!='scalar-type' or 'measure'in t)
    except Exception:return False
   case={'fmt':fmt,'family':family,'replicate':i,'original_b64':base64.b64encode(data).decode(),'reducers':{}}
   for method in ['flat-K','CST-K','CST-strict','tree-hoist','tree-parent']:
    if method.startswith('tree'):
     engine=Engine(tree,render,predicate,Config(hoist=method=='tree-hoist',reflow=False,max_calls=2000));r=engine.run();source=r['provenance'];report={
      'source_occurrence':{'verified':source['retained_edges'],'violations':0,'unknown':0},
      'key_value_association':{'verified':source['retained_edges'],'violations':0,'unknown':0},
      'original_parent':{'verified':source['retained_nodes'],'violations':sum(engine.origins.parents[n.uid]!=parent for n,parent,_ in walk(engine.root)),'unknown':0},
      'scalar_type':{'verified':sum(n.kind=='scalar' for n,_,_ in walk(engine.root)),'violations':0,'unknown':0},
      'scope':'unique source key paths bridged to internal identities; emitted parser types separately checked'}
     r.pop('tree',None)
     # Verify rendered reference types match internal tree, rather than infer it.
     r['rendered_reference_matches_internal']=parse(fmt,r['text'])==__import__('conjdd.reduction',fromlist=['unwrap']).unwrap(engine.root)
    else:
     r=reduce_concrete(data,fmt,predicate,max_calls=2000,guarded=method!='flat-K',token_first=method!='flat-K',origin_constraint=audit.strict if method=='CST-strict' else None)
     report=audit.report(r['data'],r['byte_origins']);r.pop('data',None);r.pop('byte_origins',None)
    r.update(valid=predicate(r['text']),fidelity=report);case['reducers'][method]=r
   results.append(case);print(len(results),fmt,family,flush=True)
(P/'fidelity.json').write_text(json.dumps(results,indent=2,default=str))
# Indistinguishable output bytes with different source occurrences.
examples=[]
for key in ['port','token','message','name']:
 data=json.dumps({key:'BUG'},separators=(',',':')).encode();pair=data[1:-1];original=b'{'+pair+b','+pair+b'}';audit=SourceAudit('json',original);spans=[k for k,_,_ in audit.original_pairs]
 left=list(range(1,1+len(pair)));right=list(range(2+len(pair),2+2*len(pair)));a=[0]+left+[len(original)-1];b=[0]+right+[len(original)-1]
 assert bytes(original[i] for i in a)==bytes(original[i] for i in b)==data
 required=spans[1]
 def source_contract(candidate,ids):return any(r['original_key_span']==required for r in audit.report(candidate,ids)['rows'])
 examples.append({'original_b64':base64.b64encode(original).decode(),'same_output_b64':base64.b64encode(data).decode(),'left_trace':a,'right_trace':b,'required_source_occurrence':required,'left_passes':source_contract(data,a),'right_passes':source_contract(data,b),'semantic_tree_status':'duplicate-key source occurrences collapsed; source bridge must abstain'})
(P/'occurrence-ambiguity.json').write_text(json.dumps(examples,indent=2))

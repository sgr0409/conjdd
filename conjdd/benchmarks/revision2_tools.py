"""Equal 6000 predicate-request budgets, cold caches, shared observable oracle.
On the 160 fallback cases all methods additionally enforce the same source-key
span guard; tool-produced token origin traces make this directly testable.
"""
import sys,json,time,base64,hashlib,os
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import Consumers,DetailedConsumers,signature,keys_of,Meter,references,Engine,Config,to_bytes
from conjdd.concrete import CST,SpanGuard,reduce_concrete
from conjdd.reduction import Budget
import picire
from picireny.hdd import hddmin
from picireny.hdd_tree import HDDRule,HDDToken
P=R/'benchmarks/revision2';rows=json.loads((R/'benchmarks/revision/matched.json').read_text());results=[];BUDGET=6000
class TracedRoot(HDDRule):
 def unparse(self,with_whitespace=True,transform=None):
  ids=[]
  def emit(node):
   if transform:node=transform(node)
   if node.state!=node.KEEP:return ''
   if isinstance(node,HDDToken):ids.extend(node.origin_ids);return node.text
   return ''.join(emit(c) for c in node.children)
  text=emit(self);self.last_ids=ids;return text
for row in rows:
 cp=P/('tools-'+row['input_sha256'][:16]+'.json')
 if cp.exists():results.append(json.loads(cp.read_text()));continue
 data=base64.b64decode(row['original_b64']);fmt=row['fmt'];c=Consumers(fmt);d=DetailedConsumers(fmt);target=signature(c.outcomes(data));keys=keys_of(c.outcomes(data));options,_=references(fmt,data,c,d,target);case={'file':row['file'],'fmt':fmt,'tree_available':bool(options),'input_bytes':len(data),'budget':BUDGET,'methods':{}}
 guard=SpanGuard(fmt,data)
 for method in ['Hybrid','CST-K','Picireny','Picireny+bytes']:
  meter=Meter(c,target,keys);best=data;best_calls=0;anytime={};constraint_attempts=0;fidelity_rejections=0;tree=None
  def monitored(candidate,unused=None):
   # State lives in mutable containers to avoid loop-scope nonlocal bindings.
   if meter.calls>=BUDGET:raise Budget('common consumer-predicate request budget')
   raw=to_bytes(candidate) if isinstance(candidate,str) else candidate;yes=meter(raw)
   if yes and len(raw)<len(state['best']):state['best']=raw
   for n in [50,100,500,1000,6000]:
    if meter.calls==n:anytime[str(n)]=len(state['best'])
   return yes
  state={'best':data};start=time.perf_counter();capped=False;certificate=False;tool_completed=False;error=None
  try:
   assert monitored(data)
   if method=='Hybrid' and options:
    t,renderer,*_=options[0];out=Engine(t,renderer,monitored,Config(reflow=fmt=='yaml',max_calls=BUDGET)).run();certificate=out['certified'];capped=out['capped']
   elif method in ['Hybrid','CST-K']:
    out=reduce_concrete(data,fmt,monitored,max_calls=BUDGET,guarded=True);certificate=out['certified'];capped=out['capped'];constraint_attempts=out['constraint_attempts'];fidelity_rejections=out['fidelity_rejections']
   else:
    def token(name,a,b):
     t=HDDToken(name,data[a:b].decode('latin1'),replace='');t.origin_ids=list(range(a,b));return t
    def adapt(node):
     if not node.children:return token(node.type,node.start_byte,node.end_byte)
     root=HDDRule(node.type,replace='');cursor=node.start_byte
     for child in node.children:
      if child.start_byte>cursor:root.add_child(token('gap',cursor,child.start_byte))
      root.add_child(adapt(child));cursor=child.end_byte
     if cursor<node.end_byte:root.add_child(token('gap',cursor,node.end_byte))
     return root
    node=CST(fmt).parse(data);tree=TracedRoot('input',replace='')
    if node.start_byte:tree.add_child(token('prefix',0,node.start_byte))
    tree.add_child(adapt(node))
    if node.end_byte<len(data):tree.add_child(token('suffix',node.end_byte,len(data)))
    assert tree.unparse(False).encode('latin1')==data
    counts={'attempts':0,'rejections':0}
    class Tester:
     def __init__(self,test_builder):self.builder=test_builder
     def __call__(self,config,config_id):
      raw=self.builder(config).encode('latin1');counts['attempts']+=1
      if not row['multi_reference_stable'] and not guard.permits(raw,tree.last_ids):counts['rejections']+=1;return picire.Outcome.PASS
      return picire.Outcome.FAIL if monitored(raw) else picire.Outcome.PASS
    hddmin(tree,reduce_class=picire.DD,reduce_config={},tester_class=Tester,tester_config={},unparse_with_whitespace=False);tool_completed=True
    constraint_attempts=counts['attempts'];fidelity_rejections=counts['rejections']
    if method=='Picireny+bytes':
     initial=tree.unparse(False).encode('latin1');initial_ids=tree.last_ids[:]
     out=reduce_concrete(initial,fmt,monitored,max_calls=BUDGET,guarded=False,origin_constraint=(lambda raw,ids:guard.permits(raw,[initial_ids[i] for i in ids])) if not row['multi_reference_stable'] else None)
     certificate=out['certified'];capped=out['capped'];constraint_attempts+=out['constraint_attempts'];fidelity_rejections+=out['fidelity_rejections']
  except Budget:capped=True
  except Exception as e:error=type(e).__name__+': '+str(e)
  elapsed=time.perf_counter()-start;final=state['best'];validation_start=meter.invocations;valid=signature(c.outcomes(final))==target
  case['methods'][method]={'best_bytes':len(final),'best_b64':base64.b64encode(final).decode(),'valid':valid,'calls':meter.calls,'actual_parser_invocations':meter.invocations,'wall_seconds':elapsed,'capped':capped,'search_certificate':certificate,'best_result_certificate':False,'tool_completed':tool_completed,'error':error,'constraint_attempts':constraint_attempts,'fidelity_rejections':fidelity_rejections,'anytime_bytes':anytime,'contract':'signature and key vocabulary; original key spans also required on fallback-only cohort'}
 c.close();d.close();cp.write_text(json.dumps(case,indent=2));results.append(case);print(len(results),flush=True)
(P/'tools.json').write_text(json.dumps(results,indent=2))

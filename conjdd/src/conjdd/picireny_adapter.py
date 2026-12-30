"""Optional Picireny adapter preserving original byte offsets.

The published HDD implementation is unchanged; Tree-sitter supplies a lossless
hierarchy. No byte-only outcome cache is used for trace-dependent constraints.
"""
from .concrete import CST,SpanGuard,reduce_concrete
from .reduction import Budget

def reduce_picireny(data,fmt,predicate,origin_constraint=None,max_calls=3000,byte_finish=True,guarded=True,configuration_cache=True):
 import picire
 from picireny.hdd import hddmin
 from picireny.hdd_tree import HDDRule,HDDToken
 import time
 class Root(HDDRule):
  def unparse(self,with_whitespace=True,transform=None):
   ids=[]
   def emit(node):
    if transform:node=transform(node)
    if node.state!=node.KEEP:return ''
    if isinstance(node,HDDToken):ids.extend(node.origin_ids);return node.text
    return ''.join(emit(c) for c in node.children)
   text=emit(self);self.last_ids=ids;return text
 def token(name,a,b):
  t=HDDToken(name,data[a:b].decode('latin1'),replace='');t.origin_ids=list(range(a,b));return t
 def adapt(node):
  if not node.children:return token(node.type,node.start_byte,node.end_byte)
  result=HDDRule(node.type,replace='');cursor=node.start_byte
  for child in node.children:
   if child.start_byte>cursor:result.add_child(token('gap',cursor,child.start_byte))
   result.add_child(adapt(child));cursor=child.end_byte
  if cursor<node.end_byte:result.add_child(token('gap',cursor,node.end_byte))
  return result
 guard=SpanGuard(fmt,data);node=guard.root;tree=Root('input',replace='')
 if node.start_byte:tree.add_child(token('prefix',0,node.start_byte))
 tree.add_child(adapt(node))
 if node.end_byte<len(data):tree.add_child(token('suffix',node.end_byte,len(data)))
 assert tree.unparse(False).encode('latin1')==data
 stats={'calls':0,'attempts':0,'rejections':0};start=time.perf_counter();capped=False;certified=False
 state={'raw':data,'ids':list(range(len(data)))}
 def permitted(raw,ids):
  stats['attempts']+=1
  if stats['calls']>=max_calls or stats['attempts']>max_calls*4:raise Budget('common request/constraint budget')
  yes=(not guarded or guard.permits(raw,ids)) and (origin_constraint is None or origin_constraint(raw,ids))
  if not yes:stats['rejections']+=1
  return yes
 def oracle(raw):
  if stats['calls']>=max_calls:raise Budget('common request budget')
  stats['calls']+=1
  return bool(predicate(raw))
 def test(raw,ids):return permitted(raw,ids) and oracle(raw)
 if not test(data,state['ids']):raise ValueError('original fails requested contract')
 class Tester:
  def __init__(self,test_builder):self.builder=test_builder
  def __call__(self,config,config_id):
   raw=self.builder(config).encode('latin1');ids=tree.last_ids[:]
   yes=test(raw,ids)
   # This retained state is a valid fallback if a budget interrupts the tool.
   if yes and len(raw)<=len(state['raw']):state.update(raw=raw,ids=ids)
   return picire.Outcome.FAIL if yes else picire.Outcome.PASS
 try:
  hddmin(tree,reduce_class=picire.DD,reduce_config={},tester_class=Tester,tester_config={},unparse_with_whitespace=False,cache=None if configuration_cache else picire.OutcomeCache())
  raw=tree.unparse(False).encode('latin1');ids=tree.last_ids[:]
  # Verify the committed state instead of transferring a best-seen certificate.
  if not test(raw,ids):raise RuntimeError('tool committed a state outside the contract')
  state.update(raw=raw,ids=ids)
  if byte_finish:
   seed_ids=ids[:]
   if stats['calls']>=max_calls:raise Budget('no budget for final byte verification')
   out=reduce_concrete(raw,fmt,oracle,guarded=False,token_first=False,max_calls=max_calls-stats['calls'],
      origin_constraint=lambda candidate,relative:permitted(candidate,[seed_ids[i] for i in relative]))
   state.update(raw=out['data'],ids=[seed_ids[i] for i in out['byte_origins']]);certified=out['certified'];capped=out['capped']
 except Budget:capped=True
 raw=state['raw'];ids=state['ids']
 return {'data':raw,'byte_origins':ids,'bytes':len(raw),'calls':stats['calls'],'constraint_attempts':stats['attempts'],'fidelity_rejections':stats['rejections'],'capped':capped,'certified':certified,'seconds':time.perf_counter()-start,'certificate_scope':'all single-byte deletions of returned committed state' if certified else None}

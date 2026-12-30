"""UID-aware JSON renderer preserving unchanged source lexemes.

This is a restricted source/reference bridge, not a lossless YAML/TOML parser.
Duplicate keys, CST errors, graph aliases and unsupported JSON values abstain.
Changed containers reuse original key spelling; changed scalars use typed JSON.
Every candidate must still pass the consumer oracle and transfer checks.
"""
import json,time
from .concrete import CST
from .reduction import Engine,Origins,unwrap,walk
from .profiles import exact_reference
class AnchoredJSON:
 def __init__(self,data):
  self.data=data;self.value=json.loads(data);self.origins=Origins(self.value)
  parser=CST('json');root=parser.parse(data)
  if root.has_error:raise ValueError('source CST has errors')
  if root.type=='document':
   if len(root.named_children)!=1:raise ValueError('expected one JSON value')
   root=root.named_children[0]
  self.spans={};self.key_prefixes={};self.paths={path:n for n,_,path in walk(self.origins.root)}
  def bind(node,path):
   ref=self.paths.get(path)
   if ref is None:raise ValueError('unsupported source/reference path')
   self.spans[ref.uid]=(node.start_byte,node.end_byte)
   if node.type=='object':
    pairs=[c for c in node.named_children if c.type=='pair'];seen=set()
    if len(pairs)!=len(ref.edges):raise ValueError('duplicate or collapsed fields')
    for pair,edge in zip(pairs,ref.edges):
     key=pair.child_by_field_name('key');val=pair.child_by_field_name('value');name=json.loads(data[key.start_byte:key.end_byte])
     if name in seen or name!=edge.key:raise ValueError('ambiguous source occurrence')
     seen.add(name);self.key_prefixes[edge.uid]=data[key.start_byte:val.start_byte];bind(val,path+(name,))
   elif node.type=='array':
    if len(node.named_children)!=len(ref.items):raise ValueError('list bridge mismatch')
    for i,child in enumerate(node.named_children):bind(child,path+(i,))
   elif ref.kind!='scalar':raise ValueError('representation mismatch')
  exact_reference(self.value);bind(root,())
  if len(self.spans)!=len(self.origins.nodes):raise ValueError('incomplete source bridge')
  self.prefix=data[:root.start_byte];self.suffix=data[root.end_byte:]
 def unchanged(self,node,old):
  if node.uid!=old.uid or node.kind!=old.kind:return False
  if node.kind=='scalar':return exact_reference(node.value)==exact_reference(old.value)
  if node.kind=='map':return len(node.edges)==len(old.edges) and all(a.uid==b.uid and self.unchanged(a.child,b.child) for a,b in zip(node.edges,old.edges))
  return len(node.items)==len(old.items) and all(self.unchanged(a,b) for a,b in zip(node.items,old.items))
 def render_node(self,node):
  old=self.origins.nodes.get(node.uid)
  if old is None:raise ValueError('new UID')
  if self.unchanged(node,old):
   a,b=self.spans[node.uid];return self.data[a:b]
  if node.kind=='map':return b'{'+b','.join(self.key_prefixes[e.uid]+self.render_node(e.child) for e in node.edges)+b'}'
  if node.kind=='list':return b'['+b','.join(self.render_node(c) for c in node.items)+b']'
  raw=json.dumps(node.value,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
  if type(json.loads(raw)) is not type(old.value):raise ValueError('scalar type transfer failed')
  return raw
 def render(self,node):
  audit=self.origins.audit(node)
  if node.uid!=self.origins.root.uid or not all(audit.get(k,False) for k in ('node_provenance','key_value_binding','scalar_type')):raise ValueError('corrupt reference identity or type')
  return (self.prefix+self.render_node(node)+self.suffix).decode('utf8')
class AnchoredEngine(Engine):
 def __init__(self,data,predicate,config):
  self.anchor=AnchoredJSON(data)
  # Engine builds identifiers deterministically over the identical reference.
  super().__init__(self.anchor.value,None,predicate,config)
 def render(self,node):
  start=time.perf_counter()
  try:return self.anchor.render(node)
  finally:self.renderer_seconds+=time.perf_counter()-start;self.render_calls+=1

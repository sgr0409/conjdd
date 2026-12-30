import unittest,json,sys
from pathlib import Path
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from conjdd.anchored_json import AnchoredJSON,AnchoredEngine
from conjdd.reduction import Config
from conjdd.concrete import reduce_concrete
class AnchoredTests(unittest.TestCase):
 def test_exact_source_and_original_key_spelling(self):
  raw=b' { "\\u006b": [12.3,"BUG"], "noise": 4 }\n';a=AnchoredJSON(raw)
  self.assertEqual(a.render(a.origins.root).encode(),raw)
  root=replace(a.origins.root,edges=a.origins.root.edges[:1]);text=a.render(root)
  self.assertIn('"\\u006b"',text);self.assertEqual(json.loads(text),{'k':[12.3,'BUG']})
 def test_duplicates_and_errors_abstain(self):
  for raw in [b'{"k":1,"k":2}',b'{"k":1,}']:
   with self.assertRaises(ValueError):AnchoredJSON(raw)
 def test_corrupted_identity_rejected(self):
  a=AnchoredJSON(b'{"a":1,"b":2}');root=a.origins.root
  with self.assertRaises(ValueError):a.render(replace(root,uid=99999))
  with self.assertRaises(ValueError):a.render(replace(root,edges=(replace(root.edges[0],child=root.edges[1].child),)))
 def test_typed_edit_can_introduce_new_scalar_spelling(self):
  raw=b'{"value":12.3,"keep":"BUG"}'
  def predicate(text,tree):return isinstance(tree,dict) and tree.get('keep')=='BUG' and type(tree.get('value')) is float
  result=AnchoredEngine(raw,predicate,Config(hoist=False,reflow=False)).run()
  self.assertTrue(result['certified']);self.assertIs(type(json.loads(result['text'])['value']),float)
  self.assertIn('0',result['text']);self.assertNotIn(b'0',raw)
 def test_compact_trace_matches_list_producer(self):
  raw=b'{"k":"BUG","padding":"noise"}'
  def pred(data):
   try:return json.loads(data).get('k')=='BUG'
   except Exception:return False
  a=reduce_concrete(raw,'json',pred);b=reduce_concrete(raw,'json',pred,compact_trace=True)
  self.assertEqual(a['data'],b['data']);self.assertEqual(a['byte_origins'],list(b['byte_origins']));self.assertEqual(a['certified'],b['certified'])
 def test_streamed_structural_search_matches_eager(self):
  from conjdd.reduction import Engine
  tree={'outer':{'msg':'BUG','noise':123},'list':[1,2,3]}
  def predicate(text,value):return 'BUG' in text
  a=Engine(tree,json.dumps,predicate,Config(reflow=False,stream_structural=False)).run()
  b=Engine(tree,json.dumps,predicate,Config(reflow=False,stream_structural=True)).run()
  self.assertEqual(a['text'],b['text']);self.assertEqual(a['calls'],b['calls'])
  self.assertEqual(a['events'],b['events']);self.assertEqual(a['certified'],b['certified'])
 def test_original_type_cache_preserves_trace_decisions(self):
  from conjdd.source_audit import SourceAudit
  raw=b'{"k":"BUG","k":"BUG"}'
  slow=SourceAudit('json',raw);cached=SourceAudit('json',raw,cache_original_types=True)
  origins=[]
  for key,value,_ in slow.original_pairs:origins.append([0]+list(range(key[0],value[1]))+[len(raw)-1])
  candidate=b'{"k":"BUG"}'
  for ids in origins:
   self.assertEqual(slow.report(candidate,ids),cached.report(candidate,ids))
  self.assertNotEqual(cached.report(candidate,origins[0])['rows'][0]['original_key_span'],cached.report(candidate,origins[1])['rows'][0]['original_key_span'])
  self.assertTrue(cached._original_types)
 def test_nan_key_payload_corruption_is_not_repr_equivalence(self):
  import struct
  from conjdd.reduction import Origins
  a=struct.unpack('>d',bytes.fromhex('7ff8000000000001'))[0]
  b=struct.unpack('>d',bytes.fromhex('7ff8000000000002'))[0]
  origin=Origins({a:'BUG'});root=origin.root
  corrupt=replace(root,edges=(replace(root.edges[0],key=b),))
  self.assertFalse(origin.audit(corrupt)['key_value_binding'])
 def test_duplicate_reference_identity_is_rejected(self):
  from conjdd.reduction import Origins
  origin=Origins({'a':'BUG','b':'other'});root=origin.root
  corrupt=replace(root,edges=(root.edges[0],replace(root.edges[1],child=root.edges[0].child)))
  self.assertFalse(origin.audit(corrupt)['node_provenance'])
 def test_negative_zero_edit_is_not_unchanged(self):
  import math
  a=AnchoredJSON(b'{"n":-0.0}');root=a.origins.root;edge=root.edges[0]
  changed=replace(root,edges=(replace(edge,child=replace(edge.child,value=0.0)),))
  self.assertFalse(a.unchanged(changed,root))
  value=json.loads(a.render(changed))['n']
  self.assertEqual(math.copysign(1,value),1)
if __name__=='__main__':unittest.main()

import json,sys,unittest
from dataclasses import replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from conjdd.reduction import Engine,Config,Origins,unwrap,walk
from conjdd.concrete import SpanGuard,reduce_concrete
from conjdd.policies import canonical

class RevisionTests(unittest.TestCase):
 def test_hdd_level_deletes_nonmonotone_subset(self):
  tree={'a':0,'b':0,'keep':'BUG'}
  pred=lambda text,value:'keep' in value and (('a' in value)==('b' in value))
  result=Engine(tree,json.dumps,pred,Config(hoist=False,hierarchical=True)).run()
  self.assertEqual(set(result['tree']),{'keep'})
  self.assertTrue(result['certified'])
  self.assertTrue(any(e['operation']=='hdd-level' for e in result['events']))

 def test_binding_detects_reviewer_transplant(self):
  origins=Origins({'service':{'port':8080},'database':{'port':5432}})
  root=origins.root;service,database=root.edges
  port=database.child.edges[0]
  swapped=replace(database.child,edges=(replace(port,child=service.child.edges[0].child),))
  result=replace(root,edges=(replace(database,child=swapped),))
  self.assertFalse(origins.audit(result)['key_value_binding'])
 def test_hoist_collision_is_rejected(self):
  tree={'port':1,'db':{'port':2}}
  e=Engine(tree,json.dumps,lambda s,t:t==tree,Config())
  self.assertFalse(any(op=='hoist' for op,_,_ in e.structural()))
 def test_list_arbitrary_element_kept(self):
  r=Engine({'a':['unused','BUG','other']},json.dumps,lambda s,t:'BUG' in s).run()
  self.assertEqual(r['tree'],{'a':['BUG']});self.assertTrue(r['certified'])
 def test_structural_revisited_after_scalar(self):
  # b is removable only once a has shrunk, so a one-pass structure-then-value
  # schedule would miss the final removal.
  def predicate(s,t):return isinstance(t,dict) and 'a' in t and (t['a']=='X' or t.get('b')==1)
  r=Engine({'a':'longX','b':1},json.dumps,predicate,Config(hoist=False,reflow=False)).run()
  self.assertNotIn('b',r['tree']);self.assertTrue(r['certified'])
 def test_budget_is_not_certificate(self):
  r=Engine({'a':'BUG extra'},json.dumps,lambda s,t:'BUG' in s,Config(max_calls=2)).run()
  self.assertTrue(r['capped']);self.assertFalse(r['certified']);self.assertIn('BUG',r['text'])
 def test_type_preserved_numeric(self):
  r=Engine({'value':123456},json.dumps,lambda s,t:isinstance(t,dict) and t.get('value',0)>10,Config(hoist=False,reflow=False)).run()
  self.assertIs(type(r['tree']['value']),int);self.assertTrue(r['provenance']['scalar_type'])
 def test_parent_relationship_explicit(self):
  r=Engine({'outer':{'message':'BUG'}},json.dumps,lambda s,t:'BUG' in s).run()
  self.assertTrue(r['provenance']['key_value_binding']);self.assertFalse(r['provenance']['original_parent'])
  p=Engine({'outer':{'message':'BUG'}},json.dumps,lambda s,t:'BUG' in s,Config(hoist=False)).run()
  self.assertTrue(p['provenance']['original_parent'])
 def test_cst_rejects_key_splice(self):
  data=b'{"original":1}'
  guard=SpanGuard('json',data)
  candidate=b'{"gin":1}'
  ids=[0,1,5,6,7,10,11,12,13]
  self.assertEqual(bytes(data[i] for i in ids),candidate)
  self.assertFalse(guard.permits(candidate,ids))
 def test_cst_comment_and_quote_spelling_kept(self):
  data=b'a: "BUG" # keep syntax\nb: 2\n'
  def interesting(s):
   import yaml
   try:return yaml.safe_load(s).get('a')=='BUG'
   except Exception:return False
  r=reduce_concrete(data,'yaml',interesting)
  self.assertTrue(interesting(r['data']));self.assertTrue(r['cst']['recognized_key_provenance'])
 def test_canonical_policies_expose_type_and_date(self):
  a=['map',[[['integer','1'],['date','2001-01-01']]]]
  b=['map',[[['str','1'],['date','2002-01-01']]]]
  self.assertNotEqual(canonical(a,'semantic'),canonical(b,'semantic'))
  self.assertEqual(canonical(['date','2001-01-01'],'relaxed'),canonical(['date','2002-01-01'],'relaxed'))
 def test_probability_strategy_certifies(self):
  r=Engine({'a':'prefix BUG suffix'},json.dumps,lambda s,t:'BUG' in s,Config(strategy='probability',reflow=False)).run()
  self.assertTrue(r['certified']);self.assertIn('BUG',r['text'])
if __name__=='__main__':unittest.main()

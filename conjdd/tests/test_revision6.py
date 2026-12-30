import unittest,json
from dataclasses import replace
from conjdd.certification import replay_byte_neighborhood
from conjdd.stability import RepeatedPredicate,reduce_repeated,UnstableOracle
from conjdd.selection import select_configuration

class Revision6Tests(unittest.TestCase):
 def test_replay_rejects_fabricated_and_reordered_traces(self):
  for data,ids in [(b'A',[1]),(b'AB',[1,0]),(b'A',[True]),(b'A',[-1])]:
   self.assertFalse(replay_byte_neighborhood(b'AB',data,ids,lambda raw:True)['state_valid'])
 def test_certificate_cannot_transfer_to_best_observed_other_state(self):
  pred=lambda raw:raw in (b'A',b'AB')
  self.assertTrue(replay_byte_neighborhood(b'AB',b'A',[0],pred)['irreducible'])
  self.assertFalse(replay_byte_neighborhood(b'AB',b'AB',[0,1],pred)['irreducible'])
 def test_certificate_is_not_global_optimality(self):
  pred=lambda raw:raw in (b'ABC',b'A')
  self.assertTrue(replay_byte_neighborhood(b'ABC',b'ABC',[0,1,2],pred)['irreducible'])
  self.assertTrue(pred(b'A'))
 def test_incomplete_replay_is_never_irreducible(self):
  out=replay_byte_neighborhood(b'AB',b'AB',[0,1],lambda raw:raw==b'AB',limit=1)
  self.assertFalse(out['complete']);self.assertFalse(out['irreducible'])
 def test_repeated_detects_alternation(self):
  n=[0]
  def pred(raw):n[0]+=1;return n[0]%2==1
  with self.assertRaises(UnstableOracle):RepeatedPredicate(pred)(b'x')
 def test_repeated_detects_revisited_change(self):
  values=iter([True]*3+[False]*3);p=RepeatedPredicate(lambda raw:next(values))
  self.assertTrue(p(b'x'))
  with self.assertRaises(UnstableOracle):p(b'x')
 def test_context_and_transient_failures_abstain(self):
  context=[0];p=RepeatedPredicate(lambda raw:True,context=lambda:context[0]);context[0]=1
  with self.assertRaises(UnstableOracle):p(b'x')
  for exc in [TimeoutError,MemoryError]:
   def pred(raw):raise exc('transient')
   with self.assertRaises(UnstableOracle):RepeatedPredicate(pred)(b'x')
 def test_finite_stability_does_not_issue_deterministic_certificate(self):
  out=reduce_repeated(b'{"k":"BUG"}','json',lambda raw:b'BUG' in raw,max_calls=256,guarded=False)
  self.assertFalse(out['certified']);self.assertTrue(out['sampled_neighborhood_complete'])
 def test_contract_selection_never_weakens_missing_witness(self):
  for raw,fmt in [(b'{"k":1}','json'),(b'broken: [','yaml')]:
   self.assertIsNone(select_configuration(raw,fmt,'source-interval')['configuration'])
 def test_malformed_empty_and_alias_association_abstain(self):
  for raw,fmt in [(b'{"a":','json'),(b'"BUG"','json'),(b'a: &a {k: BUG}\nb: *a\n','yaml')]:
   self.assertIsNone(select_configuration(raw,fmt,'association')['configuration'])
 def test_typed_bridge_rejects_duplicate_paths(self):
  self.assertIsNone(select_configuration(b'{"k":1,"k":2}','json','typed-reference')['configuration'])
  self.assertEqual(select_configuration(b'{"k":1}','json','typed-reference')['configuration'],'Anchored-tree')
class IntervalAndBudgetTests(unittest.TestCase):
 def test_interval_trace_slicing_and_join(self):
  from conjdd.interval_trace import IntervalTrace
  expected=[0,1,2,6,7,12];trace=IntervalTrace(expected)
  for start in range(-8,9):
   for end in range(-8,9):self.assertEqual(list(trace[start:end]),expected[start:end])
  self.assertEqual(list(trace[:3]+trace[3:]),expected)
 def test_all_trace_representations_have_identical_decisions(self):
  from conjdd.concrete import reduce_concrete
  raw=b'{"k":"BUG","padding":"other"}'
  outs=[reduce_concrete(raw,'json',lambda x:b'BUG' in x,256,**kw) for kw in [{},{'compact_trace':True},{'interval_trace':True}]]
  self.assertEqual(len({(x['data'],x['calls'],tuple(x['byte_origins']),x['certified']) for x in outs}),1)
 def test_interrupted_best_observed_is_valid_but_uncertified(self):
  from conjdd.concrete import reduce_concrete
  out=reduce_concrete(b'ABCDEFGH','json',lambda x:bool(x),max_calls=3,guarded=False,token_first=False,best_on_budget=True)
  self.assertTrue(out['capped']);self.assertFalse(out['certified']);self.assertLess(len(out['data']),8)
 def test_cooperative_limit_retains_preflight_valid_state(self):
  import time
  from conjdd.concrete import reduce_concrete
  def slow(raw):time.sleep(.003);return bool(raw)
  out=reduce_concrete(b'AB','json',slow,guarded=False,max_seconds=.001,best_on_budget=True,profile_costs=True)
  self.assertTrue(out['capped']);self.assertFalse(out['certified']);self.assertEqual(out['data'],b'AB')
if __name__=='__main__':unittest.main()

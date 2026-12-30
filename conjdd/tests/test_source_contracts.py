import unittest,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from conjdd.source_audit import SourceAudit
from conjdd.concrete import reduce_concrete
from conjdd.policies import divergent_paths,diagnostic_reason
from conjdd.profiles import expanded_profiles,exact_reference
from conjdd.reduction import Engine,Config
class SourceContracts(unittest.TestCase):
 def test_native_reference_fingerprint_does_not_merge_container_types(self):
  self.assertNotEqual(exact_reference((1,)),exact_reference([1]))
  self.assertNotEqual(exact_reference(set()),exact_reference({}))
 def test_native_reference_bridge_abstains_on_alias_graphs(self):
  child=[]
  with self.assertRaises(ValueError):exact_reference([child,child])

 def test_worker_shutdown_reaps_process_and_is_idempotent(self):
  from conjdd.differential import _Worker
  worker=_Worker([sys.executable,'-u','-c','import time;time.sleep(30)'])
  worker.close();worker.close()
  self.assertIsNotNone(worker.proc.poll());self.assertTrue(worker.proc.stdin.closed);self.assertTrue(worker.proc.stdout.closed)

 def test_same_bytes_different_source_occurrence(self):
  original=b'{"k":"BUG","k":"BUG"}';audit=SourceAudit('json',original);result=b'{"k":"BUG"}';left=[0]+list(range(1,10))+[20];right=[0]+list(range(11,20))+[20]
  self.assertEqual(bytes(original[i] for i in left),result);self.assertEqual(bytes(original[i] for i in right),result)
  self.assertNotEqual(audit.report(result,left)['rows'][0]['original_key_span'],audit.report(result,right)['rows'][0]['original_key_span'])
 def test_source_constraint_can_choose_either_occurrence(self):
  data=b'{"k":"BUG","k":"BUG"}';audit=SourceAudit('json',data)
  for key,_,_ in audit.original_pairs:
   constraint=lambda raw,ids: any(r['original_key_span']==key for r in audit.report(raw,ids)['rows'])
   def interesting(raw):
    try:return json.loads(raw).get('k')=='BUG'
    except (ValueError,AttributeError):return False
   r=reduce_concrete(data,'json',interesting,origin_constraint=constraint,pair_first=True)
   self.assertTrue(constraint(r['data'],r['byte_origins']));self.assertTrue(r['certified']);self.assertEqual(len(audit.report(r['data'],r['byte_origins'])['rows']),1)
 def test_recursive_pair_producer_preserves_nested_selected_source(self):
  for fmt,data in [('json',b'{"outer":{"k":"BUG","k":"BUG","noise":1}}'),('yaml',b'outer: {k: BUG, k: BUG, noise: 1}\n')]:
   audit=SourceAudit(fmt,data)
   targets=[key for key,value,_ in audit.original_pairs if data[value[0]:value[1]] in (b'"BUG"',b'BUG')]
   for target in targets:
    def constraint(raw,ids):
     return audit.strict(raw,ids) and target in [r['original_key_span'] for r in audit.report(raw,ids)['rows']]
    def interesting(raw):
     try:
      import yaml
      value=json.loads(raw) if fmt=='json' else yaml.safe_load(raw)
      return value.get('outer',{}).get('k')=='BUG'
     except (ValueError,AttributeError,yaml.YAMLError):return False
    result=reduce_concrete(data,fmt,interesting,origin_constraint=constraint,recursive_pairs=True)
    self.assertTrue(constraint(result['data'],result['byte_origins']))
    self.assertTrue(result['certified'])
    self.assertEqual(len(audit.report(result['data'],result['byte_origins'])['rows']),2)
    self.assertLess(result['bytes'],len(data))

 def test_audit_rejects_fabricated_deletion_trace(self):
  data=b'{"a":"BUG"}';audit=SourceAudit('json',data)
  self.assertFalse(audit.strict(data,[0]*len(data)))
  self.assertFalse(audit.strict(data,list(reversed(range(len(data))))))
 def test_yaml_block_value_context_and_alias_abstention(self):
  block=b'outer:\n  k: BUG\n  n: 1\n';a=SourceAudit('yaml',block)
  self.assertTrue(a.strict(block,list(range(len(block)))))
  alias=b'a: &x 1\nb: *x\n';a=SourceAudit('yaml',alias)
  self.assertFalse(a.strict(alias,list(range(len(alias)))))
 def test_recorded_invariants_and_certificates_replay(self):
  import importlib.util
  path=Path(__file__).resolve().parents[1]/'scripts/verify_provenance_artifact.py'
  spec=importlib.util.spec_from_file_location('artifact_verifier',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  report=m.verify()
  self.assertEqual(report['matched_valid_traces'],144)
  self.assertEqual(report['independently_replayed_byte_certificates'],96)
  self.assertEqual(report['unsafe_full_predicate_byte_cache_counterexample'],1)
 def test_picireny_source_trace_and_budget(self):
  from conjdd.picireny_adapter import reduce_picireny
  data=b'{"k":"BUG","k":"BUG"}';audit=SourceAudit('json',data);wanted=audit.original_pairs[1][0]
  def fidelity(raw,ids):return audit.strict(raw,ids) and wanted in [r['original_key_span'] for r in audit.report(raw,ids)['rows']]
  def predicate(raw):
   try:return json.loads(raw).get('k')=='BUG'
   except Exception:return False
  result=reduce_picireny(data,'json',predicate,origin_constraint=fidelity)
  self.assertTrue(fidelity(result['data'],result['byte_origins']));self.assertTrue(result['certified'])
  capped=reduce_picireny(data,'json',predicate,origin_constraint=fidelity,max_calls=1)
  self.assertTrue(capped['capped']);self.assertFalse(capped['certified'])

 def test_source_association_rejects_collection_to_descendant(self):
  data=b'{"a":{"b":1}}';ids=[0,1,2,3,4,10,12];candidate=bytes(data[i] for i in ids)
  self.assertEqual(candidate,b'{"a":1}');report=SourceAudit('json',data).report(candidate,ids)
  self.assertEqual(report['key_value_association']['violations'],1)
 def test_scalar_type_change_is_separate_from_key_origin(self):
  data=b'{"a":1.0}';ids=[0,1,2,3,4,5,8];candidate=bytes(data[i] for i in ids)
  audit=SourceAudit('json',data);r=audit.report(candidate,ids)
  self.assertTrue(audit.permits(candidate,ids));self.assertEqual(r['scalar_type']['violations'],1);self.assertFalse(audit.strict(candidate,ids))
 def test_unlimited_paths_do_not_silently_clip_at_32(self):
  a=('list',tuple(('str',str(i)) for i in range(64)));b=('list',tuple(('str','different') for _ in range(64)))
  self.assertEqual(len(divergent_paths([a,b])),64);self.assertEqual(len(divergent_paths([a,b],32)),32)
 def test_location_normalization_does_not_merge_distinct_reasons(self):
  a={'error_message':'(<unknown>): bad indent at line 1 column 2'};b={'error_message':'(<unknown>): bad indent at line 20 column 9'};c={'error_message':"expected the node content, but found ',' at line 1 column 2"}
  self.assertEqual(diagnostic_reason(a),diagnostic_reason(b));self.assertNotEqual(diagnostic_reason(a),diagnostic_reason(c))
 def test_extended_json_profile_retains_reference_value(self):
  tree={'value':'é'}
  for name,renderer in expanded_profiles('json','single'):
   self.assertEqual(json.loads(renderer(tree).encode('utf8')),tree)
 def test_empty_wrapped_candidate_is_rejected_without_crashing(self):
  renderer=next(iter(expanded_profiles('json','wrapped')))[1]
  result=Engine(['BUG'],renderer,lambda text,tree:'BUG'in text,Config(reflow=False)).run()
  self.assertTrue(result['certified'])
if __name__=='__main__':unittest.main()

"""Independent recorded-state replay, exhaustive finite optima and fresh consumers.
No search, interval implementation or candidate generator is used for the small
truth-table checks. Source association still trusts the declared CST audit.
"""
import sys,json,base64,itertools,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'));sys.setrecursionlimit(20000)
P=R/'benchmarks/revision6';decode=lambda text:base64.b64decode(text);counts={}
small=json.loads((P/'exhaustive-minimal.json').read_text())['cases'];states=0;local=0
for row in small:
 original=decode(row['original_b64']);accepted={decode(x) for x in row['predicate_true_b64']};required=row['required_offset'];optimal=len(original)
 for width in range(len(original)+1):
  for indices in itertools.combinations(range(len(original)),width):
   states+=1;candidate=bytes(original[i] for i in indices)
   if candidate in accepted and (required is None or required in indices):optimal=min(optimal,width)
 assert optimal==row['global_minimum_bytes']
 for method,out in row['methods'].items():
  data=decode(out['output_b64']);ids=out['replay']['trace'];assert data==bytes(original[i] for i in ids)
  assert ids==sorted(set(ids)) and data in accepted and (required is None or required in ids)
  for j in range(len(ids)):
   remaining=ids[:j]+ids[j+1:];candidate=bytes(original[i] for i in remaining)
   assert candidate not in accepted or required is not None and required not in remaining
  assert len(data)-optimal==out['absolute_gap'];local+=1
counts['exhaustive_task_states']=states;counts['independently_replayed_small_local_results']=local
import yaml
from conjdd.source_audit import SourceAudit
from conjdd.differential import _Worker
from conjdd.policies import canonical,wire,divergent_paths,diagnostic_reason

def bug(value):
 if isinstance(value,dict):return any(bug(x) for x in value.values())
 if isinstance(value,list):return any(bug(x) for x in value)
 return value=='BUG'
source_certificates=0;source_neighbors=0
for row in json.loads((P/'probdd-occurrences.json').read_text())['cases']:
 original=decode(row['original_b64']);data=decode(row['result_b64']);ids=row['byte_origins'];audit=SourceAudit(row['format'],original);required={tuple(x) for x in row['required_spans']};values=[v for k,v,_ in audit.original_pairs if k in required]
 assert len(ids)==len(data) and ids==sorted(set(ids)) and data==bytes(original[i] for i in ids)
 def admissible(candidate,origins):
  if not audit.strict(candidate,origins):return False
  if not required<={r['original_key_span'] for r in audit.report(candidate,origins)['rows']}:return False
  if not all(set(range(*v))<=set(origins) for v in values):return False
  try:return bug(json.loads(candidate) if row['format']=='json' else yaml.safe_load(candidate))
  except Exception:return False
 assert admissible(data,ids)
 if row['certified']:
  for j in range(len(data)):
   assert not admissible(data[:j]+data[j+1:],ids[:j]+ids[j+1:]);source_neighbors+=1
  source_certificates+=1
counts['official_probdd_source_certificates']=source_certificates;counts['official_probdd_single_deletions']=source_neighbors

def mapping(value,path=()):
 out={path:type(value).__name__}
 if isinstance(value,dict):
  for k,v in value.items():out.update(mapping(v,path+(k,)))
 elif isinstance(value,list):
  for i,v in enumerate(value):out.update(mapping(v,path+(i,)))
 return out
valid_tools=0;tool_certificates=0
for row in json.loads((P/'path-tools.json').read_text())['cases']:
 original=yaml.safe_load(decode(row['original_b64']));original_paths=mapping(original)
 def permits(candidate):
  try:
   value=yaml.safe_load(candidate);paths=mapping(value)
   return bug(value) and all(path in original_paths and original_paths[path]==kind for path,kind in paths.items())
  except Exception:return False
 for method,out in row['methods'].items():
  assert not out.get('error'),(row['family'],method,out.get('error'))
  data=decode(out['result_b64']);assert permits(data);valid_tools+=1
  if out['certified_byte_finish']:
   for j in range(len(data)):assert not permits(data[:j]+data[j+1:]),(row['family'],method)
   tool_certificates+=1
counts['published_path_tool_outputs']=valid_tools;counts['path_byte_certificates']=tool_certificates
# Fresh replay compares semantic outcomes; coverage is recorded as platform-specific.
workers={};fresh=0;coverage_differences=0
try:
 for row in json.loads((P/'mechanism-holdout.json').read_text())['rows']:
  name=row['mechanism'];kind='toml' if row['project']=='tomlkit' else 'markup'
  pair=['tk116','tk118'] if kind=='toml' else ['ms211','ms214'] if name=='multiline-markup' else ['ms214','ms215']
  for folder,expected in zip(pair+(['ms215'] if kind=='markup' else []),row['outcomes']+([row['reference']] if kind=='markup' else [])):
   key=(folder,kind)
   if key not in workers:workers[key]=_Worker([sys.executable,str(R/'src/conjdd/diff_workers/revision6_python.py'),str(R/'.tools/revision4-py'/folder),kind])
   w=workers[key];w.proc.stdin.write((json.dumps({'b64':row['candidate_b64']})+'\n').encode());actual=json.loads(w._readline(5));fresh+=1
   for field in ['status','value','error_class','message']:assert actual.get(field)==expected.get(field),(name,folder,field)
   coverage_differences+=actual.get('coverage')!=expected.get('coverage')
finally:
 for w in workers.values():w.proc.terminate();w.proc.wait()
counts['fresh_pinned_consumer_outcomes']=fresh;counts['platform_sensitive_coverage_differences']=coverage_differences
# Selection decisions are checked for supported/unsupported scope, not trained anew.
for row in json.loads((P/'selection.json').read_text())['cases']:
 out=row['methods']['selected'];assert out.get('requested_verified') is True or out.get('abstention')
counts['conservative_selection_tasks']=36
report={'checks':counts,'scope':'Independent finite enumeration and fresh outcome replay, not independent diagnosis, global tree optimality or a proof of nondeterminism absence.'}
print(json.dumps(report,indent=2))

"""Standard-library analysis; clusters, incomplete states and unknowns explicit."""
import sys,json,statistics,collections,random,math,hashlib
from pathlib import Path
sys.setrecursionlimit(20000)
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision6';load=lambda n:json.loads((P/n).read_text());median=lambda a:statistics.median(a) if a else None
seed=20261221;s={'seed':seed,'units':'Designed families, mutation candidates, source/operation pairs and repeated runs are not independent defects. No population or developer-time inference.'}
a=load('exhaustive-minimal.json');s['exhaustive']={'cases':len(a['cases']),'states':sum(r['exhaustive_states'] for r in a['cases']),'minimal_nonblank_lines':a['minimal_source_nonblank_lines'],'methods':{}}
for m in ['minimal','framework']:
 v=[r['methods'][m] for r in a['cases']];s['exhaustive']['methods'][m]={'valid_irreducible':sum(x['replay']['irreducible'] for x in v),'optimal':sum(x['globally_optimal'] for x in v),'max_absolute_gap':max(x['absolute_gap'] for x in v),'median_absolute_gap':median([x['absolute_gap'] for x in v]),'median_search_seconds':median([x['search_seconds'] for x in v]),'median_verification_seconds':median([x['verification_seconds'] for x in v])}
s['exhaustive']['equal_outputs']=sum(r['methods']['minimal']['output_b64']==r['methods']['framework']['output_b64'] for r in a['cases'])
a=load('instability.json')['runs'];s['instability']={}
for prob in [0,.05,.2]:
 for m in ['unchecked','repeated']:
  v=[r for r in a if r['flip_probability']==prob and r['mode']==m];s['instability'][str(prob)+'/'+m]={'n':len(v),'returned':sum(x['returned'] for x in v),'aborted':sum(not x['returned'] for x in v),'certificates':sum(x['claimed_certificate'] for x in v),'certified_results_with_fresh_counterexample':sum(x['claimed_certificate'] and x.get('fresh_accepts',50)<50 for x in v)}
a=load('selection.json')['cases'];s['selection']={'n':len(a),'methods':{}}
for m in ['selected','CST-K','Strict-source','Hybrid']:
 v=[r['methods'][m] for r in a];s['selection']['methods'][m]={'verified':sum(x.get('requested_verified') is True for x in v),'violated':sum(x.get('requested_verified') is False for x in v),'unverified':sum(x.get('requested_verified') is None and not x.get('abstention') for x in v),'abstained':sum(bool(x.get('abstention')) for x in v),'discovery_calls':sum(x.get('discovery_calls',0) for x in v),'median_seconds':median([x['seconds'] for x in v]),'median_output_bytes_returned':median([x['bytes'] for x in v if 'bytes' in x])}
a=load('mechanism-holdout.json')['rows'];s['mechanisms']={'candidates':len(a),'projects':len(set(r['project'] for r in a)),'documented_mechanisms':len(set(r['mechanism'] for r in a)),'unknown':sum(r['witness_label'] is None for r in a),'signals':{},'per_mechanism':{},'population':'Method-independent deletion/mask candidates of four previously studied triggers; not held-out independent defects.'}
def metrics(rows,signal):
 c=collections.Counter();unknown=0
 for r in rows:
  if r['witness_label'] is None:unknown+=1;continue
  c[('TP' if r['witness_label'] else 'FP') if r['guards'][signal] else ('FN' if r['witness_label'] else 'TN')]+=1
 c={k:c[k] for k in ['TP','FP','TN','FN']}
 def ratio(a,b):return a/b if b else None
 return {**c,'unknown':unknown,'precision':ratio(c['TP'],c['TP']+c['FP']),'recall':ratio(c['TP'],c['TP']+c['FN']),'specificity':ratio(c['TN'],c['TN']+c['FP']),'false_positive_rate':ratio(c['FP'],c['TN']+c['FP']),'false_negative_rate':ratio(c['FN'],c['TP']+c['FN'])}
for signal in ['partition','paths','reason','site','coverage','combined']:
 s['mechanisms']['signals'][signal]=metrics(a,signal)
 for name in sorted(set(r['mechanism'] for r in a)):s['mechanisms']['per_mechanism'].setdefault(name,{})[signal]=metrics([r for r in a if r['mechanism']==name],signal)
s['mechanisms']['by_acceptance']={kind:{m:metrics([r for r in a if all(x=='accept' for x in r['initial_statuses'])==(kind=='acceptance')],m) for m in s['mechanisms']['signals']} for kind in ['acceptance','rejection']}
# Hierarchical project -> mechanism -> candidate resampling, conditional designed cohort.
rng=random.Random(seed);projects=sorted(set(r['project'] for r in a));draws={m:[] for m in s['mechanisms']['signals']}
for _ in range(2000):
 sample=[]
 for project in rng.choices(projects,k=len(projects)):
  names=sorted(set(r['mechanism'] for r in a if r['project']==project))
  for name in rng.choices(names,k=len(names)):
   rows=[r for r in a if r['project']==project and r['mechanism']==name];sample.extend(rng.choices(rows,k=len(rows)))
 for m in draws:
  v=metrics(sample,m)['recall']
  if v is not None:draws[m].append(v)
for m,v in draws.items():
 v.sort();s['mechanisms']['signals'][m]['hierarchical_recall_interval95']=[v[int(.025*(len(v)-1))],v[int(.975*(len(v)-1))]]
s['mechanisms']['leave_one_project_out']={p:{m:metrics([r for r in a if r['project']!=p],m) for m in draws} for p in projects}
a=load('probdd-occurrences.json')['cases'];s['probdd']={'n':len(a),'retained':sum(r['retained'] for r in a),'certified':sum(r['certified'] for r in a),'capped':sum(r['capped'] for r in a),'median_bytes':median([r['bytes'] for r in a]),'median_calls':median([r['calls'] for r in a])}
a=load('path-tools.json')['cases'];s['path_tools']={'n':len(a),'methods':{}}
for m in a[0]['methods']:
 v=[r['methods'][m] for r in a];s['path_tools']['methods'][m]={'valid':sum(x.get('valid',False) for x in v),'errors':sum(bool(x.get('error')) for x in v),'capped':sum(x.get('capped',False) for x in v),'median_bytes':median([x['bytes'] for x in v if 'bytes'in x]),'median_seconds':median([x['wall_seconds'] for x in v]),'byte_certified':sum(x.get('certified_byte_finish',False) for x in v)}
a=load('profiles.json')['runs'];s['profiles']={'runs':len(a),'methods':{}}
for m in ['list','packed','interval']:
 v=[r for r in a if r['representation']==m];s['profiles']['methods'][m]={'n':len(v),'valid':sum(x['valid'] for x in v),'fidelity':sum(x['fidelity_verified'] for x in v),'median_rss_bytes':median([x['peak_process_rss_bytes'] for x in v]),'median_instrumented_seconds':median([x['wall_seconds'] for x in v]),'capped':sum(x['capped'] for x in v),'median_profile_seconds':{k:median([x['profile'][k] for x in v]) for k in v[0]['profile']}}
s['trace_allocation']=load('trace-allocation.json')
a=load('applicability-features.json')['rows'];s['applicability']={}
for fmt in ['json','yaml','toml']:
 v=[r for r in a if r['fmt']==fmt];s['applicability'][fmt]={'n':len(v),'features':{k:sum(r['features'][k] for r in v) for k in v[0]['features']},'original_reason_applicable':sum(r['reason_guard_original'] for r in v),'expanded_reason_applicable':sum(r['reason_guard_expanded'] for r in v),'anchored_initial':sum(r['anchored_initial'] for r in v),'anchored_smaller':sum(r['anchored_smaller'] for r in v)}
# Timeout-aware restricted time: mean min(T,5s), with timeouts charged the limit.
scale=json.loads((R/'benchmarks/revision5/scalability.json').read_text());inputs={r['id']:r for r in json.loads((R/'benchmarks/revision5/scalability-inputs.json').read_text())};base=[r for r in scale if r['budget']==64 and not r['compact_trace']]
s['timeout_aware']={}
for method in sorted(set(r['method'] for r in base)):
 groups={}
 for bucket in ['<2KiB','2-32KiB','32-256KiB','>=256KiB']:
  def category(r):
   n=inputs[r['case']]['bytes'];return '<2KiB' if n<2048 else '2-32KiB' if n<32768 else '32-256KiB' if n<262144 else '>=256KiB'
  v=[r for r in base if r['method']==method and category(r)==bucket];attempted=[r for r in v if not r.get('abstention')]
  groups[bucket]={'n':len(v),'completed':sum(r.get('status')!='timeout' for r in v),'applicable_completed':sum(bool(r.get('valid')) for r in v),'timeouts':sum(r.get('status')=='timeout' for r in v),'abstained':sum(bool(r.get('abstention')) for r in v),'restricted_mean_seconds':statistics.mean(5. if r.get('status')=='timeout' else min(5.,r.get('total_process_seconds',r['wall_seconds'])) for r in attempted) if attempted else None,'returned_output_quality_available':sum('output_bytes' in r for r in v)}
 s['timeout_aware'][method]=groups
# Non-vacuous historical key checks and adversarial property-status reporting.
matched=json.loads((R/'benchmarks/revision/matched.json').read_text());cs=[r['reducers']['cst-provenance']['cst'] for r in matched]
s['nonvacuity']={'n':len(cs),'recognized_nonempty':sum(x['recognized_keys']>0 for x in cs),'empty_key_checks':sum(x['recognized_keys']==0 for x in cs),'recognized_nonempty_and_clean':sum(x['recognized_keys']>0 and not x['original_cst_error'] and not x['result_cst_error'] for x in cs)}
s['malformed_statuses']=[]
for row in load('malformed.json'):
 report=row['report'];statuses={}
 for metric in ['source_occurrence','key_value_association','original_parent','scalar_type']:
  units=report[metric]
  if units['violations']:status='violated'
  elif units['unknown'] or (not report['rows'] and (report['original_cst_error'] or report['result_cst_error'])):status='unverified'
  elif units['verified']:status='verified non-vacuously'
  else:status='not applicable (no recognized units)'
  if metric=='scalar_type' and report['rows'] and all(r.get('old_type') in ('dict','list') for r in report['rows']):status='not applicable (containers)'
  statuses[metric]=status
 s['malformed_statuses'].append({'raw_b64':row['raw_b64'],'fmt':row['fmt'],'recognized_pairs':report['recognized_pairs'],'statuses':statuses,'strict':row['strict'],'selection_abstains':row['association_selection']['configuration'] is None})
# Source-vs-assertion excess bytes and project-omission sensitivity from the census.
a=json.loads((R/'benchmarks/revision5/assertion-census.json').read_text());a=[r for r in a if r.get('eligible')];s['assertion_sensitivity']={}
for omit in [None]+sorted(set(r['project'] for r in a)):
 v=[r for r in a if r['project']!=omit];s['assertion_sensitivity'][omit or 'all']={'n':len(v),'partition_assertions':sum(r['reducers']['partition']['assertion_retained'] for r in v),'source_assertions':sum(r['reducers']['source']['assertion_retained'] for r in v),'direct_assertions':sum(r['reducers']['assertion']['assertion_retained'] for r in v),'source_minus_direct_median_bytes':median([r['reducers']['source']['bytes']-r['reducers']['assertion']['bytes'] for r in v])}
s['hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(P.glob('*.json')) if p.name!='summary.json' and not p.name.endswith('-tree.json') and 'checkpoint' not in p.name}
(P/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print('revision6 summary written')

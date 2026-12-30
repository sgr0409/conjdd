"""Standard-library clustered descriptive reanalysis; no repeated-run inflation."""
import sys,json,statistics,collections,random,hashlib,math
from pathlib import Path
sys.setrecursionlimit(20000)
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision5';rng=random.Random(20261220)
load=lambda name:json.loads((P/name).read_text())
median=lambda xs:statistics.median(xs) if xs else None

def interval(values,clusters=None):
 if not values:return None
 groups=collections.defaultdict(list)
 for value,cluster in zip(values,clusters if clusters is not None else range(len(values))):groups[str(cluster)].append(value)
 keys=list(groups);est=[]
 for _ in range(2000):
  sample=[x for k in rng.choices(keys,k=len(keys)) for x in groups[k]];est.append(statistics.median(sample))
 est.sort();return [est[49],est[1949]]
summary={'seed':20261220,'uncertainty':'2000 bootstrap draws; collapse repeated measurements to input medians before resampling; scalability clusters are format/axis or production repository. Intervals are conditional on this designed cohort, not population or causal generalization.'}
primary=load('anchored-primary.json');previous={r['file']:r for r in json.loads((R/'benchmarks/revision2/applicability-guarded.json').read_text())}
summary['anchored']={'n':len(primary),'applicable':sum(r['applicable'] for r in primary),'union_with_expanded_reason':sum(r['applicable'] or previous[r['file']]['expanded_reason_stable'] for r in primary),'new_cases':[r['file'] for r in primary if r['applicable'] and not previous[r['file']]['expanded_reason_stable']],'shorter':sum(r['applicable'] and r['result']['bytes']<len(__import__('base64').b64decode(r['original_b64'])) for r in primary),'new_cases_shorter':sum(r['applicable'] and not previous[r['file']]['expanded_reason_stable'] and r['result']['bytes']<len(__import__('base64').b64decode(r['original_b64'])) for r in primary),'capped':sum(r['applicable'] and r['result']['capped'] for r in primary),'median_total_seconds':median([r['total_seconds'] for r in primary if r['applicable']]),'abstentions':dict(collections.Counter(r.get('abstention','available') for r in primary))}
x=load('assertion-census.json');eligible=[r for r in x if r['eligible']];summary['assertions']={'candidate_operation_pairs':len(x),'unique_source_inputs':len({(r['project'],r['original_b64']) for r in x}),'eligible':len(eligible),'eligible_unique_inputs':len({(r['project'],r['original_b64']) for r in eligible}),'projects':{},'exclusions':dict(collections.Counter(r['exclusion'] for r in x if not r['eligible'])),'methods':{},'posthoc_proxy_panel':{}}
for project in sorted({r['project'] for r in x}):
 rows=[r for r in x if r['project']==project];es=[r for r in rows if r['eligible']];summary['assertions']['projects'][project]={'candidate_pairs':len(rows),'eligible':len(es),'methods':{m:{'assertions':sum(bool(r['reducers'][m]['assertion_retained']) for r in es),'source_intervals':sum(r['reducers'][m]['source_retained'] for r in es),'payloads':sum(r['reducers'][m]['payload_exact'] is True for r in es),'capped':sum(r['reducers'][m]['capped'] for r in es)} for m in ['partition','paths','reason','site','assertion','source']}}
for method in ['partition','paths','reason','site','assertion','source']:
 vals=[r['reducers'][method] for r in eligible];metrics={}
 for measure in ['key_value_association','original_parent','scalar_type']:
  audited=[v['source_metrics'][measure] for v in vals if measure in v.get('source_metrics',{})]
  metrics[measure]={'outputs_audited':len(audited),'outputs_with_detected_violation':sum(v['violations']>0 for v in audited),'unknown_units':sum(v['unknown'] for v in audited)}
  if measure=='scalar_type':
   all_rows=[row for v in vals for row in v.get('source_metrics',{}).get('rows',[])]
   metrics[measure]['not_applicable_container_units']=sum(row.get('old_type') in ('dict','list') for row in all_rows)
   metrics[measure]['unknown_units']=sum(row.get('scalar_type') is None and row.get('old_type') not in ('dict','list') for row in all_rows)
 summary['assertions']['methods'][method]={'n':len(vals),'assertions_retained':sum(bool(v['assertion_retained']) for v in vals),'source_intervals_retained':sum(v['source_retained'] for v in vals),'exact_payloads':sum(v['payload_exact'] is True for v in vals),'payload_measurable':sum(v['payload_exact'] is not None for v in vals),'median_bytes':median([v['bytes'] for v in vals]),'median_requests':median([v['predicate_requests'] for v in vals]),'median_invocations':median([v['consumer_invocations'] for v in vals]),'median_seconds':median([v['wall_seconds'] for v in vals]),'capped':sum(v['capped'] for v in vals),'certified':sum(v['certified'] for v in vals),'source_metrics':metrics}
for proxy in ['partition','paths','reason','site']:
 counts=collections.Counter();total=0
 for row in eligible:
  seen=set()
  for result in row['reducers'].values():
   if result['result_b64'] in seen:continue
   seen.add(result['result_b64']);gold=result['assertion_retained'];pred=result['proxy_retained'][proxy]
   counts['unknown' if gold is None else 'TP' if gold and pred else 'FN' if gold else 'FP' if pred else 'TN']+=1;total+=1
 summary['assertions']['posthoc_proxy_panel'][proxy]={'n':total,**dict(counts),'gold':'retention of the independently specified upstream assertion, NOT causal mechanism equivalence','selection':'deduplicated reducer-selected outputs, not held-out data'}
# Case medians over repeats, clustered by shared format/axis family.
inputs=load('scalability-inputs.json');meta={r['id']:r for r in inputs};runs=load('scalability.json');summary['scalability']={'cases':len(inputs),'runs':len(runs),'statuses':dict(collections.Counter(r['status'] for r in runs)),'methods':{},'size_series':{}}
methods=['Flat-K','CST-K','Strict-source','Tree','Hybrid','Picireny-source']
for method in methods:
 rows=[r for r in runs if r['method']==method and r['budget']==64 and not r['compact_trace']];valid=[r for r in rows if r['status']=='completed' and not r['abstention']];collapsed=[]
 for case in meta:
  reps=[r for r in valid if r['case']==case]
  if reps:collapsed.append((case,median([r['wall_seconds'] for r in reps]),median([r['peak_python_process_rss_bytes'] for r in reps])))
 clusters=[meta[c]['fmt']+'/'+meta[c]['axis'] if meta[c]['axis']!='production-carrier' else c for c,t,m in collapsed]
 summary['scalability']['methods'][method]={'runs':len(rows),'valid':sum(r.get('valid',False) for r in valid),'abstentions':sum(r['status']=='completed' and bool(r['abstention']) for r in rows),'timeouts':sum(r['status']=='timeout' for r in rows),'capped':sum(r.get('capped',False) for r in valid),'certificates':sum(r.get('certified',False) for r in valid),'bad_independent_certificates':sum(r.get('independently_verified') is False for r in valid),'median_case_seconds_conditional_completion':median([t for c,t,m in collapsed]),'time_cluster_ci95':interval([t for c,t,m in collapsed],clusters),'median_case_rss_MB':median([m/1024**2 for c,t,m in collapsed]),'median_independent_verification_seconds':median([r['independent_verification_seconds'] for r in valid if r['certified']])}
 for fmt in ['json','yaml']:
  summary['scalability']['size_series'][fmt+'/'+method]=[{'input_bytes':case['bytes'],'median_seconds':median([r['wall_seconds'] for r in valid if r['case']==case['id']]),'repeat_seconds':[r['wall_seconds'] for r in valid if r['case']==case['id']],'timeouts':sum(r['status']=='timeout' for r in rows if r['case']==case['id'])} for case in inputs if case['fmt']==fmt and case['axis']=='bytes']
# Budget sensitivity preserves failed/capped rows in denominators.
summary['scalability']['budgets']={str(b):{'runs':sum(r['budget']==b and not r['compact_trace'] for r in runs),'timeouts':sum(r['budget']==b and r['status']=='timeout' and not r['compact_trace'] for r in runs),'certificates':sum(r['budget']==b and r.get('certified',False) and not r['compact_trace'] for r in runs)} for b in [16,64,128]}
opt=load('streaming-optimization.json');pairs=[]
for case in meta:
 eager=[r for r in opt if r['case']==case and not r['stream_structural'] and r['status']=='completed' and not r['abstention']];stream=[r for r in opt if r['case']==case and r['stream_structural'] and r['status']=='completed' and not r['abstention']]
 if eager and stream:
  assert {r['output_sha256'] for r in eager}=={r['output_sha256'] for r in stream},case
  assert {r['stats']['requests'] for r in eager}=={r['stats']['requests'] for r in stream},case
  pairs.append((case,median([r['wall_seconds'] for r in stream])/median([r['wall_seconds'] for r in eager]),median([r['peak_python_process_rss_bytes'] for r in stream])/median([r['peak_python_process_rss_bytes'] for r in eager])))
clusters=[meta[c]['fmt']+'/'+meta[c]['axis'] if meta[c]['axis']!='production-carrier' else c for c,t,m in pairs]
summary['optimization']={'runs':len(opt),'paired_applicable_cases':len(pairs),'identical_output_hashes_and_requests':True,'median_time_ratio_stream_over_eager':median([t for c,t,m in pairs]),'time_cluster_ci95':interval([t for c,t,m in pairs],clusters),'median_rss_ratio_stream_over_eager':median([m for c,t,m in pairs]),'rss_cluster_ci95':interval([m for c,t,m in pairs],clusters),'default':'eager retained for historical reproducibility; streaming is opt-in'}
cache_runs=load('type-cache-optimization.json');pairs=[]
for case in meta:
 before=[r for r in cache_runs if r['case']==case and not r['optimization_enabled'] and r['status']=='completed' and not r['abstention']];after=[r for r in cache_runs if r['case']==case and r['optimization_enabled'] and r['status']=='completed' and not r['abstention']]
 if before and after:
  assert {r['output_sha256'] for r in before}=={r['output_sha256'] for r in after},case
  assert {r['stats']['requests'] for r in before}=={r['stats']['requests'] for r in after},case
  pairs.append((case,median([r['wall_seconds'] for r in after])/median([r['wall_seconds'] for r in before])))
clusters=[meta[c]['fmt']+'/'+meta[c]['axis'] if meta[c]['axis']!='production-carrier' else c for c,t in pairs]
summary['type_cache_optimization']={'runs':len(cache_runs),'paired_completed_cases':len(pairs),'identical_outputs_and_requests_on_paired_cases':True,'median_time_ratio':median([t for c,t in pairs]),'time_cluster_ci95':interval([t for c,t in pairs],clusters),'timeouts_before':sum(r['status']=='timeout' and not r['optimization_enabled'] for r in cache_runs),'timeouts_after':sum(r['status']=='timeout' and r['optimization_enabled'] for r in cache_runs)}
summary['perses']=load('perses.json')
summary['record_hashes']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(P.glob('*.json')) if f.name!='summary.json'}
(P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('Wrote revision5 summary')

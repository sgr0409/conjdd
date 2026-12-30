"""Standard-library reanalysis of second-review experiments and clustered timings."""
import json,statistics,collections,math,random
from pathlib import Path
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision2'
def load(name):return json.loads((P/name).read_text())
def median(xs):return statistics.median(xs) if xs else None
def ci_median(values):
 values=sorted(values)
 rng=random.Random(20261211);sample=sorted(statistics.median(rng.choices(values,k=len(values))) for _ in range(4000));return [sample[99],sample[3899]]
s={'paired':load('paired.json')};f=load('fidelity.json');s['fidelity']={'cases':len(f),'formats':dict(collections.Counter(x['fmt'] for x in f)),'families':dict(collections.Counter(x['family'] for x in f)),'methods':{}}
for method in f[0]['reducers']:
 rows=[x['reducers'][method] for x in f];s['fidelity']['methods'][method]={'n':len(rows),'valid':sum(x['valid'] for x in rows),'median_bytes':median([x['bytes'] for x in rows]),'median_calls':median([x['calls'] for x in rows]),'metrics':{}}
 for metric in ['source_occurrence','key_value_association','original_parent','scalar_type']:
  s['fidelity']['methods'][method]['metrics'][metric]={'cases_with_violations':sum(x['fidelity'][metric]['violations']>0 for x in rows),'verified_units':sum(x['fidelity'][metric]['verified'] for x in rows),'violating_units':sum(x['fidelity'][metric]['violations'] for x in rows),'unknown_units':sum(x['fidelity'][metric]['unknown'] for x in rows)}
a=load('occurrence-reductions.json');s['occurrence']={'cases':len(a),'retained':{m:sum(x['reductions'][m]['chosen_source_occurrence_retained'] for x in a) for m in a[0]['reductions']}}
a=load('source-bridge.json');s['source_bridge']={'cases':len(a),'unique':sum(x['unique_source_bridge'] for x in a),'consumer_scalar_checks':sum(len(v['checks']) for x in a for v in x['rendered_consumer_types'].values()),'native_type_violations':sum(v['violations'] for x in a for v in x['rendered_consumer_types'].values()),'unknown':sum(v['unknown'] for x in a for v in x['rendered_consumer_types'].values())}
a=load('applicability-guarded.json');s['applicability']={'n':len(a),'python_rejects':sum(not x['reference_accept'][0] for x in a),'canonical_change':dict(collections.Counter(x['best_canonical_change'] for x in a)),'same_tree_loss_witnesses':sum(x['canonical_loss_same_tree_witness'] for x in a),'native_tree_loss_witnesses':sum(x['canonical_loss_strict_tree_witness'] for x in a),'original_profile_stable':sum(x['old_grid_stable'] for x in a),'expanded_profile_stable':sum(x['expanded_grid_stable'] for x in a),'old_reason_stable':sum(x['old_reason_stable'] for x in a),'expanded_reason_stable':sum(x['expanded_reason_stable'] for x in a),'expanded_by_format':dict(collections.Counter(x['fmt'] for x in a if x['expanded_grid_stable']))}
a=load('expanded-reductions.json');s['applicability']['reductions']={'n':len(a),'valid':sum(x['valid'] for x in a),'certified':sum(x['certified'] for x in a),'capped':sum(x['capped'] for x in a),'new_vs_old_grid':sum(x['new_to_old_grid'] for x in a)}
a=load('documented-defects.json');verified=[x for x in a if x['initial_verified']];s['defects']={'attempted':len(a),'verified_inputs':len(verified),'documented_mechanisms':len(set(x['mechanism'] for x in verified)),'mechanisms':dict(collections.Counter(x['mechanism'] for x in verified)),'guards':{}}
for guard in verified[0]['reducers']:
 rows=[x['reducers'][guard] for x in verified];s['defects']['guards'][guard]={'n':len(rows),'mechanism_preserved':sum(x['mechanism_preserved'] for x in rows),'unclassified':sum(x['mechanism']=='other' for x in rows),'known_mechanism_changed':sum(not x['mechanism_preserved'] and x['mechanism']!='other' for x in rows),'capped':sum(x['capped'] for x in rows),'median_bytes':median([x['bytes'] for x in rows]),'median_calls':median([x['calls'] for x in rows])}
panel=load('proxy-classification.json');s['proxy_classification']={'unique_case_outputs':len(panel),'unknown_gold':sum(x['gold_preserved'] is None for x in panel),'classifiers':{}}
for key in ['32','all','reason']:
 rows=[x for x in panel if x['gold_preserved'] is not None];tp=sum(x['proxy_retained'][key] and x['gold_preserved'] for x in rows);fp=sum(x['proxy_retained'][key] and not x['gold_preserved'] for x in rows);tn=sum(not x['proxy_retained'][key] and not x['gold_preserved'] for x in rows);fn=sum(not x['proxy_retained'][key] and x['gold_preserved'] for x in rows);den=(tp+fp)*(tp+fn)*(tn+fp)*(tn+fn)
 s['proxy_classification']['classifiers'][key]={'tp':tp,'fp':fp,'tn':tn,'fn':fn,'conditional_precision':tp/(tp+fp) if tp+fp else None,'phi':(tp*tn-fp*fn)/math.sqrt(den) if den else None}
a=load('tools.json');s['tools']={'n':len(a),'fallback_n':sum(not x['tree_available'] for x in a),'methods':{}}
for m in a[0]['methods']:
 rows=[x['methods'][m] for x in a];s['tools']['methods'][m]={'valid':sum(x['valid'] for x in rows),'capped':sum(x['capped'] for x in rows),'errors':sum(x['error'] is not None for x in rows),'median_bytes':median([x['best_bytes'] for x in rows]),'median_calls':median([x['calls'] for x in rows]),'median_parser_invocations':median([x['actual_parser_invocations'] for x in rows]),'median_seconds':median([x['wall_seconds'] for x in rows])}
 for name,cohort in [('all',a),('fallback',[x for x in a if not x['tree_available']])]:
  pairs=[(r['methods']['Hybrid']['best_bytes'],r['methods'][m]['best_bytes']) for r in cohort];s['tools']['methods'][m][name+'_hybrid_wtl']=[sum(x<y for x,y in pairs),sum(x==y for x,y in pairs),sum(x>y for x,y in pairs)]
a=load('performance-grid.json');s['performance']={'runs':len(a),'valid':sum(x.get('valid',False) for x in a),'capped':sum(x.get('capped',False) for x in a),'inputs':len(set(x['file'] for x in a)),'cells':[],'paired':[],'size_strata':[]}
for delay in [0.,.0002,.002]:
 for reuse in ['cold','reuse']:
  cell={'delay':delay,'reuse':reuse,'methods':{}}
  by={}
  for m in ['Flat-K','CST-K','Hybrid']:
   rows=[x for x in a if x['delay_seconds']==delay and x['reuse']==reuse and x['method']==m];by[m]={}
   for file in set(x['file'] for x in rows):by[m][file]=median([x['total_seconds'] for x in rows if x['file']==file])
   vals=list(by[m].values());cell['methods'][m]={'runs':len(rows),'inputs':len(vals),'median_seconds':median(vals),'case_bootstrap_median_ci95':ci_median(vals),'capped':sum(x['capped'] for x in rows),'median_triples':median([x['base_consumer_triples'] for x in rows])}
  for baseline in ['Flat-K','CST-K']:
   ratios=[by['Hybrid'][file]/by[baseline][file] for file in by['Hybrid']];s['performance']['paired'].append({'delay':delay,'reuse':reuse,'baseline':baseline,'n':len(ratios),'hybrid_faster':sum(x<1 for x in ratios),'median_ratio':median(ratios),'ratio_ci95':ci_median(ratios)})
  s['performance']['cells'].append(cell)
for low,high in [(0,20),(21,100),(101,10**9)]:
 rows=[x for x in a if x['delay_seconds']==0 and low<=x['input_bytes']<=high];s['performance']['size_strata'].append({'input_bytes':[low,high],'cases':len(set(x['file'] for x in rows)),'cells':[{ 'method':m,'reuse':reuse,'median_seconds':median([x['total_seconds'] for x in rows if x['method']==m and x['reuse']==reuse])} for m in ['Flat-K','CST-K','Hybrid'] for reuse in ['cold','reuse']]})
cold=load('cold-processes.json');s['cold_processes']={'runs':len(cold),'inputs':len(set(x['file'] for x in cold)),'valid':sum(x.get('valid',False) for x in cold),'capped':sum(x.get('capped',False) for x in cold),'methods':{},'hybrid_vs_cst':{}}
by={}
for method in ['flat-key','cst-provenance','hybrid']:
 rows=[x for x in cold if x['method']==method];groups={file:[x for x in rows if x['file']==file] for file in set(x['file'] for x in rows)};times=[median([x['process_wall_seconds'] for x in rs]) for rs in groups.values()];memory=[median([x['sampled_peak_process_tree_rss_bytes'] for x in rs]) for rs in groups.values()];by[method]={file:median([x['process_wall_seconds'] for x in rs]) for file,rs in groups.items()}
 s['cold_processes']['methods'][method]={'runs':len(rows),'median_seconds':median(times),'case_bootstrap_ci95':ci_median(times),'median_rss_bytes':median(memory),'capped':sum(x.get('capped',False) for x in rows)}
ratios=[by['hybrid'][file]/by['cst-provenance'][file] for file in by['hybrid']];s['cold_processes']['hybrid_vs_cst']={'n':len(ratios),'median_ratio':median(ratios),'ratio_ci95':ci_median(ratios),'hybrid_faster':sum(x<1 for x in ratios)}
(P/'summary.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))

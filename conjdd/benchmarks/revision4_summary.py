"""Standard-library reanalysis; preserves study units and unknown mechanisms."""
import json,statistics,collections,hashlib,math
from pathlib import Path
P=Path(__file__).resolve().parent/'revision4'
load=lambda n:json.loads((P/n).read_text())
summary={}
x=load('picireny-occurrences.json');summary['matched_occurrences']={}
for m in x[0]['methods']:
 vals=[r['methods'][m] for r in x]
 summary['matched_occurrences'][m]={'n':len(vals),'retained':sum(v['retained'] for v in vals),'valid':sum(v['valid'] for v in vals),'capped':sum(v['capped'] for v in vals),'certified':sum(v['certified'] for v in vals),'median_bytes':statistics.median(v['bytes'] for v in vals),'median_requests':statistics.median(v['calls'] for v in vals),'median_constraint_attempts':statistics.median(v['constraint_attempts'] for v in vals),'median_fidelity_rejections':statistics.median(v['fidelity_rejections'] for v in vals)}
a=[r['methods']['Pair-source']['bytes'] for r in x];b=[r['methods']['Picireny-source+bytes']['bytes'] for r in x]
summary['matched_occurrence_paired_bytes']={'pair_smaller':sum(i<j for i,j in zip(a,b)),'ties':sum(i==j for i,j in zip(a,b)),'picireny_smaller':sum(i>j for i,j in zip(a,b)),'unit':'designed correlated tasks, not independent bugs'}
x=load('selected-upstream.json');eligible=[r for r in x if r['eligible']]
summary['selection']={'candidates':len(x),'eligible':len(eligible),'issues':sorted({r['issue'] for r in eligible}),'exclusions':dict(collections.Counter(r['exclusion'] for r in x if not r['eligible'])),'selector_types':dict(collections.Counter(r['selection_kind'] for r in eligible)),'methods':{m:{'retained':sum(r['reducers'][m]['source_witness_preserved'] for r in eligible),'median_bytes':statistics.median(r['reducers'][m]['bytes'] for r in eligible),'median_requests':statistics.median(r['reducers'][m]['calls'] for r in eligible),'capped':sum(r['reducers'][m]['capped'] for r in eligible)} for m in ['partition','source-witness']}}
x=load('additional-projects.json');summary['additional_projects']={'projects':sorted({r['project'] for r in x}),'mechanisms':len({r['mechanism'] for r in x}),'inputs':len(x),'initial_verified':sum(r['initial_verified'] for r in x),'by_mechanism':{}}
for mechanism in sorted({r['mechanism'] for r in x}):
 rows=[r for r in x if r['mechanism']==mechanism]
 summary['additional_projects']['by_mechanism'][mechanism]={'project':rows[0]['project'],'n':len(rows),'both_accept_initial':all(all(o['status']=='accept' for o in r['initial_outcomes']) for r in rows),'methods':{m:{'witness_retained':sum(r['methods'][m]['mechanism_witness']==mechanism for r in rows),'unknown':sum(r['methods'][m]['mechanism_witness'] is None for r in rows),'capped':sum(r['methods'][m]['capped'] for r in rows)} for m in ['partition','paths','reason']}}
x=load('fixed-pair-mechanism-drift.json');summary['fixed_pair_search']={m:{'n':len(x),'retained':sum(r['methods'][m]['mechanism_preserved'] for r in x)} for m in x[0]['methods']};summary['reason_counterexample']=load('reason-counterexample.json')['same_unlimited_reason_proxy']
x=load('discovery-cost.json');summary['discovery']={}
for mode in ['original','expanded']:
 vals=[r['grids'][mode] for r in x];byfmt={}
 for fmt in ['json','yaml','toml']:
  vs=[r['grids'][mode] for r in x if r['fmt']==fmt]
  byfmt[fmt]={'n':len(vs),'median_ms':1000*statistics.median(v['wall_seconds'] for v in vs),'median_profile_attempts':statistics.median(v['profile_attempts'] for v in vs),'applicable':sum(v['applicable'] for v in vs)}
 summary['discovery'][mode]={'n':len(vals),'applicable':sum(v['applicable'] for v in vals),'median_ms':1000*statistics.median(v['wall_seconds'] for v in vals),'total_seconds':sum(v['wall_seconds'] for v in vals),'render_seconds':sum(v['render_seconds'] for v in vals),'setup_seconds':sum(v['worker_setup_seconds'] for v in vals),'parser_invocations':sum(v['parser_invocations'] for v in vals),'profile_attempts':sum(v['profile_attempts'] for v in vals),'by_format':byfmt}
summary['invariant_verification']=load('invariant-verification.json')['checks']
summary['project_source_witness']={m:{'bytes':v['bytes'],'source_retained':v['source_witness_retained'],'inherited_admin_witness':v['inherited_admin_witness']} for m,v in load('project-source-witness.json')['methods'].items()}
summary['record_hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(P.glob('*.json')) if p.name!='summary.json'}
(P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))

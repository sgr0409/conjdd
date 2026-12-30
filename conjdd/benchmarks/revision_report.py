"""Compact standard-library-only revision evidence report."""
import json,statistics
from pathlib import Path
P=Path(__file__).resolve().parent/'revision';s=json.loads((P/'summary.json').read_text())
out={'matched':{'inputs':s['matched']['n'],'tree_stable':s['matched']['multi_stable'],'hybrid_vs_flat_size':s['matched']['paired']['hybrid/flat-key/chars']},'ablation_cases':s['ablation']['cases'],'policy_reductions':{},'performance':{}}
for policy in ['strict','semantic','relaxed']:
 rows=[r for r in json.loads((P/'policy-reductions.json').read_text()) if r['policy']==policy];out['policy_reductions'][policy]={'n':len(rows),'valid':sum(r.get('valid',False) for r in rows),'certified':sum(r.get('certified',False) for r in rows),'capped':sum(r.get('capped',False) for r in rows)}
for method in ['flat-key','hybrid']:
 rows=[r for r in json.loads((P/'performance.json').read_text()) if r['method']==method];out['performance'][method]={'n':len(rows)}
 for metric in ['process_wall_seconds','end_to_end_seconds','setup_seconds','search_seconds','sampled_peak_process_tree_rss_bytes','renderer_seconds','parser_invocations']:
  values=sorted(r[metric] for r in rows if metric in r);at=(len(values)-1)*.95;i=int(at)
  out['performance'][method][metric]={'median':statistics.median(values),'p95':values[i]+(values[min(i+1,len(values)-1)]-values[i])*(at-i)}
rows=json.loads((P/'picireny.json').read_text());out['picireny']={'inputs':len(rows),'completed':sum(r['completed'] for r in rows),'failures':[r for r in rows if not r['completed']]}
r=json.loads((P/'intermediate-node-validation.json').read_text());out['intermediate_node']={k:r[k] for k in ['sample_size','real_triggered','ported_triggered','mismatches']}
print(json.dumps(out,indent=2))

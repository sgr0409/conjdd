"""Regenerate review-response tables and robust paired summaries from raw evidence."""
from pathlib import Path
import json,statistics,math,collections,hashlib
REPO=Path(__file__).resolve().parents[1];OUT=REPO/'benchmarks/revision'
def percentile(xs,p):
 if not xs:return None
 xs=sorted(xs);at=(len(xs)-1)*p;i=int(at);return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(at-i)
def stats(xs):return {'n':len(xs),'median':statistics.median(xs) if xs else None,'p95':percentile(xs,.95),'mean':statistics.mean(xs) if xs else None}
def summary(rows):
 names=list(rows[0]['reducers']) if rows else []
 result={'n':len(rows),'single_stable':sum(x['single_reference_stable'] for x in rows),'multi_stable':sum(x['multi_reference_stable'] for x in rows),'reducers':{}}
 for name in names:
  rs=[r['reducers'][name] for r in rows];ap=[r for r in rs if r.get('applicable')]
  result['reducers'][name]={'applicable':len(ap),'valid':sum(r.get('valid',False) for r in ap),'key_vocabulary':sum(r.get('key_vocabulary',False) for r in ap),
    'certified':sum(r.get('certified',False) for r in ap),'capped':sum(r.get('capped',False) for r in ap),
    'cause_proxy_measurable':sum(r.get('cause_proxy_preserved') is not None for r in ap),'cause_proxy_preserved':sum(r.get('cause_proxy_preserved') is True for r in ap),
    'node_provenance':sum(r.get('provenance',{}).get('node_provenance',False) for r in ap),
    'key_value_binding':sum(r.get('provenance',{}).get('key_value_binding',False) for r in ap),
    'original_parent':sum(r.get('provenance',{}).get('original_parent',False) for r in ap),
    'cst_keys':sum(r.get('cst',{}).get('recognized_key_provenance',False) for r in ap),
    'cst_error_results':sum(r.get('cst',{}).get('result_cst_error',False) for r in ap),
    'errors':dict(collections.Counter(r.get('reason','unknown') for r in rs if not r.get('applicable')))}
  for field in ['chars','bytes','calls','wall_seconds','peak_python_bytes','peak_rss_bytes','renderer_seconds','parser_invocations','reduction_ratio_chars','reduction_ratio_bytes']:
   result['reducers'][name][field]=stats([r[field] for r in ap if field in r])
 result['families']={}
 for family in sorted({r['category'] for r in rows}):
  rs=[r for r in rows if r['category']==family]
  result['families'][family]={'inputs':len(rs),'key_preserving':{n:sum(x['reducers'][n].get('key_vocabulary',False) for x in rs) for n in names},'cause_proxy_preserved':{n:sum(x['reducers'][n].get('cause_proxy_preserved') is True for x in rs) for n in names}}
 # Paired ratio and win/tie/loss; rank-biserial effect size on nonzero paired differences.
 result['paired']={}
 for a,b in [('tree-full','flat-key-profile'),('tree-full','hdd-render-scalar'),('hybrid','flat-key'),('cause-hybrid','hybrid')]:
  for metric in ['chars','calls','wall_seconds']:
   pairs=[(r['reducers'][a],r['reducers'][b]) for r in rows if r['reducers'][a].get('applicable') and r['reducers'][b].get('applicable')]
   diffs=[x[metric]-y[metric] for x,y in pairs];nz=[d for d in diffs if d]
   ranks=[]
   for v in nz:
    vals=[abs(x) for x in nz];rank=1+sum(x<abs(v) for x in vals)+.5*(sum(x==abs(v) for x in vals)-1);ranks.append(rank if v>0 else -rank)
   effect=sum(ranks)/sum(abs(x) for x in ranks) if ranks else 0.
   result['paired'][a+'/'+b+'/'+metric]={'n':len(pairs),'a_smaller':sum(d<0 for d in diffs),'equal':sum(d==0 for d in diffs),'b_smaller':sum(d>0 for d in diffs),
     'median_ratio_a_over_b':statistics.median([x[metric]/y[metric] for x,y in pairs if y[metric]]) if pairs else None,'rank_biserial_a_minus_b':effect}
 return result

def corr(rows,x,y):
 xs=[r[x] for r in rows];ys=[r[y] for r in rows];mx=statistics.mean(xs);my=statistics.mean(ys)
 return sum((a-mx)*(b-my) for a,b in zip(xs,ys))/math.sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys))

def main():
 matched=json.loads((OUT/'matched.json').read_text());s={'matched':summary(matched),'by_format':{fmt:summary([r for r in matched if r['fmt']==fmt]) for fmt in ['yaml','toml','json']}}
 policies=json.loads((OUT/'canonicalization.json').read_text());s['canonicalization']={}
 for fmt,rows in policies.items():
  s['canonicalization'][fmt]={'inputs':len(rows),'statuses':dict(collections.Counter(x for r in rows for x in r['statuses'])),
   'policies':{p:{'disagreements':sum(r['disagreement'][p] for r in rows),'render_stable':sum(r['render_stable'].get(p,False) for r in rows),'unmeasurable':sum(r['signatures'][p] is None for r in rows)} for p in ['strict','semantic','relaxed']}}
 external=json.loads((OUT/'external-study.json').read_text());s['external']={}
 for name,rows in external.items():
  differences=[r for r in rows if r.get('disagreement')];reduced=[r['reduction'] for r in differences if 'reduction'in r]
  s['external'][name]={'inputs':sum('local'in r for r in rows),'fetch_failures':[r for r in rows if 'fetch_error'in r],'disagreements':len(differences),
   'single_stable':sum(r.get('reference_stable',False) for r in differences),'multi_stable':sum(r.get('any_stable',False) for r in differences),
   'reducers':summary(reduced) if reduced else {}}
 legacy=json.loads((REPO/'benchmarks/efficiency_distribution.json').read_text())['per_document'];without=[r for r in legacy if r['cve_id']!='CVE-2026-28318']
 s['correlations']={n:{k:corr(rs,k,'oracle_calls') for k in ['start_chars','floor_chars']} for n,rs in [('all',legacy),('without_outlier',without)]}
 abl=[]
 for p in sorted(OUT.glob('ablation-CVE-*.json'))+sorted(OUT.glob('suite-ablation-*.json')):abl.append(json.loads(p.read_text()))
 s['ablation']={'cases':len(abl),'cohort':{'okf':sum(x['case'].startswith('CVE') for x in abl),'conformance':sum(not x['case'].startswith('CVE') for x in abl)},'variants':{}}
 if abl:
  names=set().union(*(set(x['results']) for x in abl))
  for name in sorted(names):
   rs=[(x['results'].get(name),x['results']['full']) for x in abl];rs=[(x,y) for x,y in rs if x and 'chars'in x]
   s['ablation']['variants'][name]={'n':len(rs),'chars':stats([x['chars'] for x,y in rs]),'calls':stats([x['calls'] for x,y in rs]),
      'full_smaller':sum(y['chars']<x['chars'] for x,y in rs),'equal':sum(y['chars']==x['chars'] for x,y in rs),'variant_smaller':sum(y['chars']>x['chars'] for x,y in rs),
      'certified':sum(x['certified'] for x,y in rs),'capped':sum(x['capped'] for x,y in rs),
      'postpass_calls':sum(x.get('component_calls',{}).get('verify-neighborhood',0)+x.get('component_calls',{}).get('certificate',0) for x,y in rs)}
 (OUT/'summary.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
if __name__=='__main__':main()

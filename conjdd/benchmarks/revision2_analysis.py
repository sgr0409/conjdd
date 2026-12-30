"""Paired input-level uncertainty, deterministic bootstrap; no defect-independence claim."""
import json,math,random,statistics
from pathlib import Path
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision2'
def quantile(xs,p):
 s=sorted(xs);at=(len(s)-1)*p;i=int(at);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(at-i)
def paired(rows,a,b,metric,reps=4000):
 pairs=[(r['reducers'][a][metric],r['reducers'][b][metric],r['fmt']) for r in rows if r['reducers'][a].get('applicable') and r['reducers'][b].get('applicable')]
 strata=[[p for p in pairs if p[2]==f] for f in sorted(set(p[2] for p in pairs))];rng=random.Random(20261211);boot=[]
 def measure(ps):
  ratios=[x/y for x,y,_ in ps if y>0];return statistics.median(ratios) if ratios else None
 for _ in range(reps):boot.append(measure([p for group in strata for p in rng.choices(group,k=len(group))]))
 wins=sum(x<y for x,y,_ in pairs);n=len(pairs);ph=wins/n;z=1.95996398454;den=1+z*z/n;center=(ph+z*z/(2*n))/den;radius=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/den
 return {'n':n,'first_smaller':wins,'ties':sum(x==y for x,y,_ in pairs),'second_smaller':sum(x>y for x,y,_ in pairs),'median_paired_ratio':measure(pairs),'ratio_ci95':[quantile(boot,.025),quantile(boot,.975)],'first_smaller_wilson_ci95':[center-radius,center+radius],'bootstrap':'4000 resamples within format, fixed seed 20261211; input-conditional, not causal-family uncertainty'}
if __name__=='__main__':
 rows=json.loads((R/'benchmarks/revision/matched.json').read_text());out={}
 for a,b in [('hybrid','flat-key'),('hybrid','cst-provenance'),('tree-full','hdd-render-scalar')]:
  for met in ['bytes','calls','wall_seconds']:out[a+'/'+b+'/'+met]=paired(rows,a,b,met)
 (P/'paired.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

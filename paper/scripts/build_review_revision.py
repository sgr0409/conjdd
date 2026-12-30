"""Generate IEEE-only tables and one paired figure from recorded revision evidence."""
from pathlib import Path
import json,statistics,sys,os
D=Path(__file__).resolve().parents[1];A=D/'ieee-access';R=Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')));P=R/'benchmarks/revision'
(A/'figures').mkdir(parents=True,exist_ok=True)
s=json.loads((P/'summary.json').read_text());m=s['matched'];h=m['reducers']['hdd-render-scalar'];hy=m['reducers']['hybrid']
macros={'HDDMedianCalls':h['calls']['median'],'HDDProxy':h['cause_proxy_preserved'],'HDDCertified':h['certified'],'HDDSizeTies':m['paired']['tree-full/hdd-render-scalar/chars']['equal'],'HybridInvocations':hy['parser_invocations']['median']}
(A/'revision-macros.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+str(v).removesuffix('.0')+'}' for k,v in macros.items())+'\n')
labels={'full':'Full (window 4)','hdd-matched':'HDD-RS','no-hoist':'No hoisting','no-reflow':'No reflow','no-postpass':'No post-pass','no-scalars':'No scalar shrinking','one-at-a-time':'One at a time','probability':'Probability model','window-1':'Window 1','window-2':'Window 2','window-8':'Window 8','changed-profile':'Changed profile'}
lines=[r'\begin{table*}[t]\centering\small',r'\caption{Ablations on 24 OKF and 20 conformance cases. B/W means full produces a smaller/larger result than the variant. Certificates use the configuration-specific neighborhood; scalar-disabled certificates are weaker. Changed-profile rows have a different denominator.}',r'\label{tab:ablations}',r'\begin{tabular}{@{}lrrrrrr@{}}\toprule Configuration & $n$ & Median chars & Median calls & Full B/W & Certified & Capped\\\midrule']
for key,label in labels.items():
 v=s['ablation']['variants'][key];lines.append(f"{label} & {v['n']} & {v['chars']['median']:g} & {v['calls']['median']:g} & {v['full_smaller']}/{v['variant_smaller']} & {v['certified']} & {v['capped']}"+r'\\')
lines.extend([r'\bottomrule\end{tabular}\end{table*}']);(A/'revision-ablation-table.tex').write_text('\n'.join(lines)+'\n')
ps=json.loads((P/'picireny.json').read_text());ok=[r for r in ps if r['completed']];rows=json.loads((P/'matched.json').read_text());by={r['file']:r for r in rows};wins=ties=losses=0
for r in ok:
 a=by[r['file']]['reducers']['hybrid']['bytes'];b=r['bytes'];wins+=a<b;ties+=a==b;losses+=a>b
text=f'''We run the published Picireny 21.8 HDD* implementation~\\cite{{picirenytool}} on all 180 inputs, using a lossless Tree-sitter CST adapter instead of its ANTLR front end and the same key-vocabulary predicate. It completes on {len(ok)}/180 inputs, all with valid signatures and key vocabulary; the 500-level nested-array case reaches the 1,000-request budget. Conditional median size is {statistics.median(r['bytes'] for r in ok):g} bytes and median requests {statistics.median(r['calls'] for r in ok):g}. On those {len(ok)} cases Hybrid is smaller in {wins}, ties in {ties}, and is larger in {losses}. This comparison uses different search neighborhoods and a smaller tool budget than the main matched study, so it is supplementary evidence rather than an equal-budget speed ranking. It demonstrates an actual published-tool integration; it does not establish superiority over every Picireny configuration, Perses, or GTR.\n'''
(A/'revision-picireny-results.tex').write_text(text)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(5.8,3.5));counts={}
for r in rows:
 pair=(r['reducers']['flat-key']['bytes'],r['reducers']['hybrid']['bytes']);counts[pair]=counts.get(pair,0)+1
for (x,y),n in counts.items():ax.scatter(x,y,s=15+10*n,alpha=.55,color='#236795',edgecolors='white',linewidth=.3)
limit=max(max(pair) for pair in counts);ax.plot([1,limit],[1,limit],':',color='.45',linewidth=1);ax.set(xscale='log',yscale='log',xlabel='Flat-K result (bytes)',ylabel='Hybrid result (bytes)');ax.text(.04,.95,'30 smaller / 125 equal / 25 larger\n180 fixed disagreements',va='top',transform=ax.transAxes,fontsize=9);ax.grid(alpha=.15);fig.tight_layout();fig.savefig(A/'figures/revision-paired.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
print('Generated revision tables and figure')
report=json.loads((P/'report.json').read_text());f=report['performance']['flat-key'];h=report['performance']['hybrid']
def ms(row,field,p='median'):return row[field][p]*1000
def mb(row,p='median'):return row['sampled_peak_process_tree_rss_bytes'][p]/1e6
text=f'''A separate size-stratified 12-case cohort runs each of Flat-K and Hybrid three times with fresh required workers and the 1,000-request budget. Outer process-wall medians are {ms(f,'process_wall_seconds'):.1f} and {ms(h,'process_wall_seconds'):.1f} ms; 95th percentiles are {ms(f,'process_wall_seconds','p95'):.1f} and {ms(h,'process_wall_seconds','p95'):.1f} ms. These include Python startup/imports, parser-worker startup, discovery, search, shutdown and monitoring overhead. Median search times are {ms(f,'search_seconds'):.1f} and {ms(h,'search_seconds'):.1f} ms; measured setup phases are {ms(f,'setup_seconds'):.1f} and {ms(h,'setup_seconds'):.1f} ms and exclude interpreter/import startup. Parent-plus-descendant RSS sampled every 3 ms has median peaks of {mb(f):.1f} and {mb(h):.1f} MB (decimal), with 95th percentiles {mb(f,'p95'):.1f} and {mb(h,'p95'):.1f} MB. The hybrid creates additional detailed-outcome workers for reference selection, and this overhead is included; Flat-K starts only the workers it needs. Sampling may miss short-lived peaks, and summing RSS can count shared pages more than once. The modest search savings therefore do not establish a total-runtime or memory advantage. Raw repetitions, actual external search invocations, renderer time and size ratios accompany these measurements.\n'''
(A/'revision-performance-results.tex').write_text(text)

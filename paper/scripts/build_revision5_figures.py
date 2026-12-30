from pathlib import Path
import json,sys,os
D=Path(__file__).resolve().parents[1];A=D/'ieee-access/figures';A.mkdir(exist_ok=True)
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(11,4.7));ax.set(xlim=(0,11),ylim=(0,4.7));ax.axis('off')
boxes={
 'input':(.1,2.0,1.5,.8,'Original input\nbytes + context'),
 'tree':(2.0,3.15,2.1,.9,'Reference producer\nUIDs; bridge for\nsource-level guarantees'),
 'cst':(2.0,.9,2.1,.9,'Concrete producer\nCST + original offsets'),
 'ops':(4.55,2.0,1.4,.8,'Reduction\noperators'),
 'gate':(6.4,2.0,1.7,.8,'Fidelity constraint F\nCandidate bytes +\nprovenance trace'),
 'oracle':(6.4,3.45,1.7,.8,'Differential oracle\nbyte-only cache'),
 'accept':(8.6,2.0,1.6,.8,'Accept / reject\ncommitted state'),
 'verify':(8.6,.55,1.6,.8,'Local certificate\nverifier'),
 'out':(6.1,.25,1.95,.8,'Reduced output\nprovenance + scope\ncap / certificate status')}
for key,(x,y,w,h,text) in boxes.items():
 face='#e8f1f8' if key not in ('gate','verify','out') else '#f9efd7'
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.045',linewidth=1,edgecolor='#244c69',facecolor=face));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9)
def arrow(a,b,rad=0):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color='#244c69',connectionstyle=f'arc3,rad={rad}',linewidth=1.1))
for a,b in [((1.6,2.6),(2,3.5)),((1.6,2.2),(2,1.3)),((4.1,3.45),(4.7,2.8)),((4.1,1.35),(4.7,2.0)),((5.95,2.4),(6.4,2.4)),((7.25,2.8),(7.25,3.45)),((8.1,3.8),(9.35,2.8)),((8.1,2.4),(8.6,2.4)),((9.4,2.0),(9.4,1.35)),((8.6,.9),(8.05,.8))]:arrow(a,b)
arrow((8.8,2.8),(5.2,2.8),.38);ax.text(6.7,3.05,'next candidate / rejected candidate',ha='center',fontsize=8)
ax.text(3.05,.45,'Every producer states its fidelity scope;\nunsupported bridges abstain.',ha='center',fontsize=8,color='#444')
fig.tight_layout(pad=.2);fig.savefig(A/'architecture.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None});fig.savefig(A/'architecture.png',dpi=160,bbox_inches='tight');plt.close(fig)
s=json.loads((Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')))/'benchmarks/revision5/summary.json').read_text());fig,axes=plt.subplots(1,2,figsize=(10.5,3.2),sharey=True)
for ax,fmt in zip(axes,['json','yaml']):
 for method in ['Flat-K','CST-K','Strict-source','Tree','Hybrid','Picireny-source']:
  values=s['scalability']['size_series'][fmt+'/'+method];xs=[v['input_bytes']/1024 for v in values if v['median_seconds'] is not None];ys=[v['median_seconds'] for v in values if v['median_seconds'] is not None]
  ax.plot(xs,ys,marker='o',markersize=3,label=method,linewidth=1)
 ax.set_xscale('log');ax.set_yscale('log');ax.set_title(fmt.upper());ax.set_xlabel('Input size (KiB)');ax.grid(alpha=.2)
axes[0].set_ylabel('Median end-to-end seconds\n(completed runs only)');axes[1].legend(fontsize=7,bbox_to_anchor=(1.02,1),loc='upper left');fig.tight_layout();fig.savefig(A/'scalability.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None});fig.savefig(A/'scalability.png',dpi=160,bbox_inches='tight')
print('Wrote architecture and bounded scalability figures')

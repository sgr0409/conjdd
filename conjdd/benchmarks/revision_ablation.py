"""Component ablations on a deterministic stratified OKF cohort and all 20
render-stable conformance disagreements. Fresh search counters; shared oracle
cache between configurations to keep reruns tractable. Times of cached ablations
are not used for cold-run performance claims. Includes complete case snapshots.
"""
from pathlib import Path
import sys,json,hashlib,time,copy,base64,dataclasses
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'benchmarks'),str(REPO.parent/'okf-bench/src')]
from conjdd.reduction import Engine,Config
from conjdd.differential import _Worker,signature,to_bytes
from conjdd.oracles import PortedNodeConformanceOracle,RealRustToolkitOracle,RealPythonReferenceOracle
from conjdd.policies import DetailedWorker
from conjdd.render import render_frontmatter
import representational_ablation as ra
from revision_study import Meter,_python_tree,_render_fn
from conjdd.differential import Consumers
OUT=REPO/'benchmarks/revision';OUT.mkdir(exist_ok=True)
CONFIGS={
 'full':Config(), 'no-hoist':Config(hoist=False), 'no-reflow':Config(reflow=False),
 'no-postpass':Config(post_window=0), 'no-scalars':Config(scalars=False),
 'window-1':Config(post_window=1), 'window-2':Config(post_window=2),'window-8':Config(post_window=8),
 'probability':Config(strategy='probability'),'one-at-a-time':Config(strategy='naive'),
 'hdd-matched':Config(hoist=False,hierarchical=True),
}
class OKF:
 def __init__(self):
  self.target=PortedNodeConformanceOracle();self.rust=RealRustToolkitOracle(ra.RUST_BIN);self.py=RealPythonReferenceOracle(ra.SPEC_REPO)
  self.ruby=DetailedWorker(['ruby',str(REPO/'src/conjdd/diff_workers/okf.rb'),str(ra._gem_lib_dir())]);self.cache={};self.external_calls=0;self.sample={}
 def __call__(self,text,tree=None):
  if text in self.cache:return self.cache[text]
  trigger=self.target.triggers(text)
  self.sample[hashlib.sha256(to_bytes(text)).hexdigest()]={'text':text,'ported':trigger}
  ok=False
  if trigger:
   self.external_calls+=1
   if self.rust.accepts(text):
    self.external_calls+=1
    # Raw worker protocol for OKF returns ok, not a canonical detailed outcome.
    import base64
    self.ruby.proc.stdin.write((json.dumps({'b64':base64.b64encode(to_bytes(text)).decode()})+'\n').encode())
    row=json.loads(self.ruby._readline(10))
    ok=row['ok'] and self.py.accepts(text)
  self.cache[text]=ok;return ok
 def close(self):self.ruby.proc.kill();self.ruby.proc.wait()

def study():
 import datetime
 from okf_bench.kev_portability import Snapshot,frontmatter
 data=json.loads(ra.KEV_CATALOG.read_text());records=data['vulnerabilities']
 # Immutable copy is included with this revision, rather than a live feed reference.
 snapshot=OUT/'kev-snapshot.json';snapshot.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True))
 snap=Snapshot(commit='revision-snapshot',blob='revision-snapshot',source_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),catalog_version=data.get('catalogVersion','1.0'),released='2026-09-29',records=tuple(records))
 old=json.loads((REPO/'benchmarks/corpus_baselines.json').read_text())['rows'];by={r['cveID']:r for r in records}
 jobs=[]
 for style in ['single_quoted','double_quoted']:
  available=sorted([r for r in old if r['style']==style],key=lambda r:r['start_chars'])
  chosen=[available[round(i*(len(available)-1)/11)] for i in range(12)]
  jobs.extend((r['cve'],style,frontmatter(by[r['cve']],snap)) for r in chosen)
 results=[];all_candidates={}
 for index,(cve,style,tree) in enumerate(jobs):
  checkpoint=OUT/('ablation-'+cve+'-'+style+'.json')
  if checkpoint.exists():results.append(json.loads(checkpoint.read_text()));continue
  oracle=OKF();case={'case':cve,'style':style,'original':tree,'initial_text':render_frontmatter(tree,style,80),'results':{}}
  for name,cfg in CONFIGS.items():
   actual=dataclasses.replace(cfg,reflow=cfg.reflow and style!='double_quoted',max_calls=10000)
   before=oracle.external_calls
   r=Engine(tree,lambda t:render_frontmatter(t,style,80),oracle,actual).run()
   r.pop('tree',None);r['additional_external_invocations']=oracle.external_calls-before
   case['results'][name]=r
  # Same content search under a different requested profile is a sensitivity,
  # not a fair fixed-profile competitor; retain as an explicitly labelled ablation.
  alternative='plain' if style=='double_quoted' else 'double_quoted'
  candidate=render_frontmatter(tree,alternative,80)
  if oracle(candidate):
   r=Engine(tree,lambda t:render_frontmatter(t,alternative,80),oracle,dataclasses.replace(Config(),reflow=alternative=='plain',max_calls=10000)).run();r.pop('tree',None);case['results']['changed-profile']=r
  else:case['results']['changed-profile']={'applicable':False}
  # Deterministic hash sample across every accepted and rejected candidate.
  samples=sorted(oracle.sample.items())[:80]
  case['intermediate_sample']=[r for _,r in samples]
  all_candidates.update(dict(samples));oracle.close()
  checkpoint.write_text(json.dumps(case,indent=2,default=str));results.append(case)
  (OUT/'ablation.json').write_text(json.dumps(results,indent=2,default=str));print(index+1,len(jobs),cve,style,flush=True)
 # All render-stable conformance cases use the identical pipeline ablations.
 old=json.loads((REPO/'benchmarks/differential_study.json').read_text())['cases']
 for row in old:
  if not row['tree'].get('applicable'):continue
  file=row['file'];p=OUT/('suite-ablation-'+hashlib.sha256(file.encode()).hexdigest()[:16]+'.json')
  if p.exists():continue
  fmt=row['fmt'];data=(REPO/'data/upstream'/file).read_bytes();c=Consumers(fmt);target=signature(c.outcomes(data));meter=Meter(c,target)
  tree,shape=_python_tree(fmt,data);render,style=_render_fn(fmt,shape)
  case={'case':file,'style':style,'results':{}}
  for name,cfg in CONFIGS.items():
   r=Engine(tree,lambda t:render(t,style,80),meter,dataclasses.replace(cfg,reflow=cfg.reflow and fmt=='yaml',max_calls=10000)).run();r.pop('tree',None);case['results'][name]=r
  c.close();p.write_text(json.dumps(case,indent=2,default=str));print('suite',file,flush=True)
 return results
if __name__=='__main__':study()

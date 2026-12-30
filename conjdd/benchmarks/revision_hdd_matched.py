"""HDD level-wise ddmin plus identical scalar engine, renderer and predicate."""
import sys,json,time,tracemalloc,resource,dataclasses
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import *
from revision_study import _python_tree,_render_fn
from revision_ablation import OKF
from conjdd.render import render_frontmatter
rows=json.loads((OUT/'matched.json').read_text())
for row in rows:
 if not row['single_reference_stable']:continue
 c=Consumers(row['fmt']);d=DetailedConsumers(row['fmt']);data=__import__('base64').b64decode(row['original_b64']);target=signature(c.outcomes(data));tree,shape=_python_tree(row['fmt'],data);r,style=_render_fn(row['fmt'],shape);meter=Meter(c,target)
 start=time.perf_counter();tracemalloc.start();out=Engine(tree,lambda t:r(t,style,80),meter,Config(hoist=False,hierarchical=True,reflow=row['fmt']=='yaml',max_calls=6000)).run();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
 final=to_bytes(out['text']);out.update(applicable=True,valid=signature(c.outcomes(final))==target,key_vocabulary=keys_of(c.outcomes(final))<=keys_of(c.outcomes(data)),cause_proxy_preserved=d.signature(final,'semantic',True,32)==d.signature(data,'semantic',True,32),result_b64=base64.b64encode(final).decode(),wall_seconds=time.perf_counter()-start,peak_python_bytes=peak,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,predicate_requests=meter.calls,parser_invocations=meter.invocations,unique_oracle_requests=len(meter.cache),oracle_seconds=meter.seconds,reduction_ratio_chars=len(out['text'])/row['input_chars'],reduction_ratio_bytes=len(final)/row['input_bytes'])
 out.pop('tree',None);row['reducers']['hdd-render-scalar']=out;c.close();d.close()
 cp=OUT/('case-v3-'+hashlib.sha256(row['file'].encode()).hexdigest()[:16]+'.json');cp.write_text(json.dumps(row,indent=2))
(OUT/'matched.json').write_text(json.dumps(rows,indent=2))
for p in sorted(OUT.glob('ablation-CVE-*.json'))+sorted(OUT.glob('suite-ablation-*.json')):
 case=json.loads(p.read_text());style=case['style']
 if case['case'].startswith('CVE'):
  tree=case['original'];oracle=OKF();renderer=lambda t:render_frontmatter(t,style,80);reflow=style!='double_quoted'
 else:
  file=case['case'];match=next(x for x in rows if x['file']==file);fmt=match['fmt'];data=base64.b64decode(match['original_b64']);c=Consumers(fmt);oracle=Meter(c,signature(c.outcomes(data)));tree,shape=_python_tree(fmt,data);r,style=_render_fn(fmt,shape);renderer=lambda t:r(t,style,80);reflow=fmt=='yaml'
 out=Engine(tree,renderer,oracle,Config(hoist=False,hierarchical=True,reflow=reflow,max_calls=10000)).run();out.pop('tree',None);case['results']['hdd-matched']=out;p.write_text(json.dumps(case,indent=2,default=str))
 if hasattr(oracle,'close'):oracle.close()
 else:c.close()
 print(p.name,flush=True)

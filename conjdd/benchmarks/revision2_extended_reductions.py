"""Validate new reason-preserving profiles through actual tree reductions."""
import sys,json,base64
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import references,Consumers,DetailedConsumers,signature,convert_value,_python_tree,to_bytes
from conjdd.profiles import expanded_profiles
from conjdd.reduction import Engine,Config
P=R/'benchmarks/revision2';rows=json.loads((P/'applicability-guarded.json').read_text());src={r['file']:r for r in json.loads((R/'benchmarks/revision/matched.json').read_text())};results=[]
for row in rows:
 fmt=row['fmt'];data=base64.b64decode(src[row['file']]['original_b64']);c=Consumers(fmt);d=DetailedConsumers(fmt);target=signature(c.outcomes(data));diagnostic=d.signature(data,'semantic',True,None,True)
 opts,_=references(fmt,data,c,d,target) if row['old_grid_stable'] else ([],[])
 row['old_reason_stable']=any(d.signature(to_bytes(render(tree)),'semantic',True,None,True)==diagnostic for tree,render,*_ in opts)
 if row['expanded_reason_stable']:
  profile=next(p for p in row['stable_profiles'] if p['strict_reference_tree_retained'] and p['reason_guard_retained']);j=profile['reference'];tree,shape=_python_tree(fmt,data) if j==0 else convert_value(fmt,d.tree(data,j));renderer=dict(expanded_profiles(fmt,shape))[profile['profile']]
  assert to_bytes(renderer(tree))==base64.b64decode(profile['text_b64'])
  def pred(text,unused=None):return signature(c.outcomes(to_bytes(text)))==target and d.signature(to_bytes(text),'semantic',True,None,True)==diagnostic
  out=Engine(tree,renderer,pred,Config(reflow=fmt=='yaml',max_calls=2000)).run();out.pop('tree',None);out.update(file=row['file'],fmt=fmt,profile=profile['profile'],valid=pred(out['text']),new_to_old_grid=not row['old_grid_stable']);results.append(out)
 c.close();d.close()
(P/'applicability-guarded.json').write_text(json.dumps(rows,indent=2));(P/'expanded-reductions.json').write_text(json.dumps(results,indent=2));print('old reason-stable',sum(x['old_reason_stable'] for x in rows),'new',len(results),'new valid',sum(x['valid'] for x in results))

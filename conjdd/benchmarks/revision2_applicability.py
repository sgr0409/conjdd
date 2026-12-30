"""Intervention-based attribution of render instability and an expanded profile grid."""
import sys,json,base64,hashlib,collections,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import references,Consumers,DetailedConsumers,signature,convert_value,_python_tree,_render_fn,to_bytes
from conjdd.policies import wire,canonical
import yaml
P=R/'benchmarks/revision2';rows=json.loads((R/'benchmarks/revision/matched.json').read_text());out=[]
for row in rows:
 cp=P/('applicability-'+row['input_sha256'][:16]+'.json')
 if cp.exists():out.append(json.loads(cp.read_text()));continue
 fmt=row['fmt'];data=base64.b64decode(row['original_b64']);c=Consumers(fmt);d=DetailedConsumers(fmt);orig=c.outcomes(data);target=signature(orig);attempts=[];trees=[]
 for j in range(3):
  if d.details(data)[j]['status']!='accept':continue
  try:tree,shape=_python_tree(fmt,data) if j==0 else convert_value(fmt,d.tree(data,j))
  except Exception as e:attempts.append({'reference':j,'stage':'decode','error':type(e).__name__});continue
  trees.append((j,tree,shape));render,style=_render_fn(fmt,shape)
  for name,rendered in [(style,render(tree,style,80))]:
   final=to_bytes(rendered);outcomes=c.outcomes(final);sig=signature(outcomes);status_changed=target[1]!=sig[1];partition_changed=target[0]!=sig[0]
   try:after,ashape=_python_tree(fmt,final) if j==0 else convert_value(fmt,d.tree(final,j));same_tree=canonical(wire(tree),'semantic')==canonical(wire(after),'semantic')
   except Exception:same_tree=False
   attempts.append({'reference':j,'stage':'canonical','profile':name,'stable':sig==target,'status_changed':status_changed,'partition_changed':partition_changed,'same_reference_tree':same_tree,'result_b64':base64.b64encode(final).decode(),'render_signature':sig})
 stable=[]
 for j,tree,shape in trees:
  value=tree[0] if shape=='wrapped' else tree
  candidates=[]
  if fmt=='json':
   for ascii_ in [True,False]:
    for pretty in [False,True]:
     try:t=json.dumps(value,ensure_ascii=ascii_,indent=2 if pretty else None,separators=None if pretty else (',',':'));t.encode('utf8')
     except Exception:continue
     for bom in [False,True]:candidates.append((f'json-ascii{ascii_}-pretty{pretty}-bom{bom}',('\ufeff' if bom else '')+t))
  elif fmt=='yaml':
   for flow in [True,False]:
    for version in [None,(1,1),(1,2)]:
     for style in [None,"'",'"','|','>']:
      for width in [40,80,120,1000000]:
       try:t=yaml.safe_dump_all(tree if shape=='stream' else [value],sort_keys=False,allow_unicode=True,default_flow_style=flow,default_style=style,width=width,version=version)
       except Exception:continue
       candidates.append((f'yaml-flow{flow}-version{version}-style{style}-width{width}',t))
  elif fmt=='toml':
   render,style=_render_fn(fmt,shape);t=render(tree,style,80);candidates=[('toml-canonical',t),('toml-crlf',t.replace('\n','\r\n'))]
  seen=set()
  for name,t in candidates:
   try:raw=to_bytes(t)
   except Exception:continue
   if raw in seen:continue
   seen.add(raw)
   if signature(c.outcomes(raw))==target:stable.append({'reference':j,'profile':name,'text_b64':base64.b64encode(raw).decode()})
 canonical_attempts=[x for x in attempts if x['stage']=='canonical'];best=min(canonical_attempts,key=lambda x:(x['status_changed']+x['partition_changed'],x['reference'])) if canonical_attempts else None
 result={'file':row['file'],'fmt':fmt,'original_sha256':row['input_sha256'],'reference_accept':[x['status']=='accept' for x in d.details(data)],'original_signature':target,'attempts':attempts,'old_grid_stable':row['multi_reference_stable'],'expanded_grid_stable':bool(stable),'stable_profiles':stable,'canonical_loss_same_tree_witness':any(x['same_reference_tree'] and not x['stable'] for x in canonical_attempts),'best_canonical_change':('stable' if best['stable'] else 'both' if best['status_changed'] and best['partition_changed'] else 'status-only' if best['status_changed'] else 'partition-only') if best else 'unavailable-reference-tree'}
 cp.write_text(json.dumps(result,indent=2));out.append(result);c.close();d.close();print(len(out),flush=True)
(P/'applicability.json').write_text(json.dumps(out,indent=2))
print(collections.Counter(x['best_canonical_change'] for x in out),sum(x['expanded_grid_stable'] for x in out),flush=True)

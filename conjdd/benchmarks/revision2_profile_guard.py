"""Independent diagnostic and same-reference-tree checks for expanded profiles."""
import sys,json,base64
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import convert_value,_python_tree
from conjdd.policies import DetailedConsumers,canonical,wire
from conjdd.profiles import exact_reference
P=R/'benchmarks/revision2';rows=json.loads((P/'applicability.json').read_text());source={r['file']:r for r in json.loads((R/'benchmarks/revision/matched.json').read_text())}
for fmt in ['yaml','toml','json']:
 c=DetailedConsumers(fmt)
 for row in rows:
  if row['fmt']!=fmt:continue
  data=base64.b64decode(source[row['file']]['original_b64']);original=c.signature(data,'semantic',True,None)
  for profile in row['stable_profiles']:
   final=base64.b64decode(profile['text_b64']);j=profile['reference']
   profile['reason_guard_retained']=c.signature(final,'semantic',True,None,True)==c.signature(data,'semantic',True,None,True)
   profile['original_error_reasons']=[__import__('conjdd.policies',fromlist=['diagnostic_reason']).diagnostic_reason(x) for x in c.details(data)]
   profile['rendered_error_reasons']=[__import__('conjdd.policies',fromlist=['diagnostic_reason']).diagnostic_reason(x) for x in c.details(final)]
   profile['full_diagnostic_proxy_retained']=c.signature(final,'semantic',True,None)==original
   try:
    before,shape=_python_tree(fmt,data) if j==0 else convert_value(fmt,c.tree(data,j));after,shape2=_python_tree(fmt,final) if j==0 else convert_value(fmt,c.tree(final,j))
    profile['strict_reference_tree_retained']=exact_reference(before)==exact_reference(after)
   except Exception:profile['strict_reference_tree_retained']=False
  row['expanded_reason_stable']=any(p['strict_reference_tree_retained'] and p['reason_guard_retained'] for p in row['stable_profiles']) if all('strict_reference_tree_retained' in p for p in row['stable_profiles']) else False
  row['expanded_strict_tree_stable']=any(p['strict_reference_tree_retained'] for p in row['stable_profiles'])
  row['expanded_full_proxy_stable']=any(p['strict_reference_tree_retained'] and p['full_diagnostic_proxy_retained'] for p in row['stable_profiles'])
 c.close()
(P/'applicability-guarded.json').write_text(json.dumps(rows,indent=2))
print('expanded strict reference trees',sum(r['expanded_strict_tree_stable'] for r in rows),'and diagnostic proxy',sum(r['expanded_full_proxy_stable'] for r in rows))

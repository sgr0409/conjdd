"""Separate native typed-tree loss witnesses from semantic-normalized witnesses."""
import sys,json,base64,struct,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import DetailedConsumers,convert_value,_python_tree
from conjdd.policies import wire,canonical
from conjdd.profiles import exact_reference as exact
P=R/'benchmarks/revision2';rows=json.loads((P/'applicability-guarded.json').read_text());src={r['file']:r for r in json.loads((R/'benchmarks/revision/matched.json').read_text())}
for fmt in ['yaml','toml','json']:
 d=DetailedConsumers(fmt)
 for row in rows:
  if row['fmt']!=fmt:continue
  original=base64.b64decode(src[row['file']]['original_b64'])
  for attempt in row['attempts']:
   if attempt['stage']!='canonical':continue
   j=attempt['reference'];rendered=base64.b64decode(attempt['result_b64'])
   try:
    before,_=_python_tree(fmt,original) if j==0 else convert_value(fmt,d.tree(original,j));after,_=_python_tree(fmt,rendered) if j==0 else convert_value(fmt,d.tree(rendered,j));equal=exact(before)==exact(after)
   except Exception:equal=False
   attempt['strict_reference_tree_equal']=equal
  row['canonical_loss_strict_tree_witness']=any(x.get('strict_reference_tree_equal') and not x['stable'] for x in row['attempts'] if x['stage']=='canonical')
 d.close()
(P/'applicability-guarded.json').write_text(json.dumps(rows,indent=2));print(sum(x['canonical_loss_strict_tree_witness'] for x in rows),'strict typed-tree witnesses')

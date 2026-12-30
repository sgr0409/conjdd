"""Observed applicability and source features; co-occurrence is not causation."""
import sys,json,base64,re,collections,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.concrete import CST
import yaml,tomllib
P=R/'benchmarks/revision6';a=json.loads((R/'benchmarks/revision5/anchored-primary.json').read_text());b=json.loads((R/'benchmarks/revision2/applicability-guarded.json').read_text());discovery=json.loads((R/'benchmarks/revision4/discovery-cost.json').read_text());by={r['file']:r for r in b};grids={r['file']:r for r in discovery};rows=[]
for r in a:
 raw=base64.b64decode(r['original_b64']);fmt=r['fmt'];features={'cst_error':bool(CST(fmt).parse(raw).has_error),'duplicate_keys':False,'alias_references':False,'numeric_native_values':False,'native_decode_error':False,'native_scalar_root':False}
 try:
  if fmt=='json':
   def pairs(items):
    keys=[k for k,v in items];features['duplicate_keys']|=len(keys)!=len(set(keys));return dict(items)
   value=json.loads(raw,object_pairs_hook=pairs)
  elif fmt=='toml':value=tomllib.loads(raw.decode())
  else:
   events=list(yaml.parse(raw));features['alias_references']=any(isinstance(x,yaml.events.AliasEvent) for x in events)
   def walk(node,seen):
    if node is None or id(node) in seen:return
    seen.add(id(node))
    if isinstance(node,yaml.nodes.MappingNode):
     keys=[(k.tag,k.value) for k,v in node.value if isinstance(k,yaml.nodes.ScalarNode)];features['duplicate_keys']|=len(keys)!=len(set(keys))
     for k,v in node.value:walk(k,seen);walk(v,seen)
    elif isinstance(node,yaml.nodes.SequenceNode):
     for x in node.value:walk(x,seen)
   for node in yaml.compose_all(raw):walk(node,set())
   values=list(yaml.safe_load_all(raw));value=values[0] if len(values)==1 else values
  def numeric(x,seen):
   if id(x) in seen:return False
   seen.add(id(x))
   if type(x) in (int,float):return True
   if isinstance(x,dict):return any(numeric(v,seen) for v in x.values())
   if isinstance(x,list):return any(numeric(v,seen) for v in x)
   return False
  features['numeric_native_values']=numeric(value,set());features['native_scalar_root']=not isinstance(value,(dict,list))
 except Exception:features['native_decode_error']=True
 old=by[r['file']];g=grids[r['file']]['grids'];attempts=old['attempts']
 rows.append({'file':r['file'],'fmt':fmt,'features':features,'canonical_attempt_stages':dict(collections.Counter(x.get('stage','unknown') for x in attempts)),'status_changed_in_any_attempt':any(x.get('status_changed') for x in attempts),'partition_changed_in_any_attempt':any(x.get('partition_changed') for x in attempts),'reason_guard_original':g['original']['applicable'],'reason_guard_expanded':g['expanded']['applicable'],'anchored_initial':r['applicable'],'anchored_smaller':bool(r['applicable'] and r['result']['bytes']<len(raw)),'anchored_abstention':r.get('abstention')})
(P/'applicability-features.json').write_text(json.dumps({'rows':rows,'scope':'Independent native-parser/CST features and previously measured discovery outcomes. Feature counts overlap and do not attribute disagreement causally; numeric presence is not proof of numeric-normalization failure. Original and expanded refer to the same unlimited reason/reference guard.'},indent=2)+'\n');print('analyzed',len(rows),'inputs')

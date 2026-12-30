"""A compiled-schema cache must respect declared diagnostic observations."""
import importlib.util,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('ordered_schema',R/'.tools/revision2-py/fixed/fastjsonschema/__init__.py',submodule_search_locations=[str(R/'.tools/revision2-py/fixed/fastjsonschema')]);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
a={'properties':{'a':{'const':False},'b':{'const':False}}};b={'properties':{'b':{'const':False},'a':{'const':False}}};instance={'a':0,'b':0};out=[]
for schema in [a,b]:
 try:m.compile(schema)(instance);out.append({'accept':True})
 except m.JsonSchemaValueException as e:out.append({'accept':False,'message':str(e)})
assert json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
assert out[0]['message']!=out[1]['message']
(R/'benchmarks/revision5/compiled-cache-counterexample.json').write_text(json.dumps({'schemas':[a,b],'instance':instance,'outcomes':out,'same_sorted_schema_key':True,'different_diagnostic':True,'scope':'validity-only schema equivalence is insufficient when first-error diagnostics are observable; census compilation keys now retain order'},indent=2)+'\n')
print('Verified ordered-schema diagnostic cache counterexample')

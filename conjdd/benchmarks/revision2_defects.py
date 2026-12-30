"""Pinned before/after defects, mechanism witnesses independent of the path proxy."""
import sys,json,base64,subprocess,os,collections,re,hashlib,importlib.util,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from conjdd.differential import _Worker,to_bytes
from conjdd.policies import canonical,wire,divergent_paths,diagnostic_reason
from conjdd.concrete import reduce_concrete
P=R/'benchmarks/revision2'
def import_version(name,folder):
 spec=importlib.util.spec_from_file_location(name,R/f'.tools/revision2-py/{folder}/fastjsonschema/__init__.py',submodule_search_locations=[str(R/f'.tools/revision2-py/{folder}/fastjsonschema')]);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
oldfast=import_version('fastold','old');newfast=import_version('fastfixed','fixed')
worker=_Worker([str(R/'.tools/node/bin/node'),str(R/'src/conjdd/diff_workers/documented.js')],env=dict(os.environ,REVISION2_NODE=str(R/'.tools/revision2-node/node_modules')))
cache={};compiled={}
def details(data,domain):
 key=(data,domain)
 if key in cache:return cache[key]
 if domain=='jsonschema':
  try:doc=json.loads(data);schema=doc['schema'];instance=doc['instance']
  except Exception:return None
  out=[]
  for mod in [oldfast,newfast]:
   try:
    key=(mod.__name__,json.dumps(schema,sort_keys=True))
    if key not in compiled:compiled[key]=mod.compile(schema)
    compiled[key](instance);out.append({'status':'accept','value':json.dumps(instance),'type':type(instance).__name__})
   except mod.JsonSchemaValueException as e:out.append({'status':'reject','error_class':'ValidationError','message':str(e)})
   except Exception:return None
 else:
  worker.proc.stdin.write((json.dumps({'b64':base64.b64encode(data).decode(),'nullPair':domain=='null-byte','underscore':domain=='underscore'})+'\n').encode());out=json.loads(worker._readline(5))
 cache[key]=out;return out

def sig(out,limit=None,guard=False):
 if out is None:return None
 values=[canonical(wire(json.loads(x['value'])),'semantic') if x['status']=='accept' and x.get('value') is not None else ('status',x['status']) for x in out]
 labels=[];seen=[]
 for v in values:
  if v not in seen:seen.append(v)
  labels.append(seen.index(v))
 result=(tuple(labels),tuple(x['status'] for x in out))
 if guard:result+=(tuple(x.get('error_class') if x['status']!='accept' else None for x in out),divergent_paths(values,limit))
 return result

def mechanism(data,domain,out):
 if out is None:return None
 if domain=='jsonschema':
  try:
   doc=json.loads(data);s=doc['schema'];v=doc['instance']
   # Independent JSON Schema semantics: bool and number are distinct, including nested values.
   if 'const'in s and type(s['const']) is bool and type(v) in (int,float) and out[0]['status']=='accept' and out[1]['status']=='reject':return 'boolean-number-equality'
   if 'enum'in s and any(type(x) is bool for x in s['enum']) and type(v) in (int,float) and out[0]['status']=='accept' and out[1]['status']=='reject':return 'boolean-number-equality'
  except Exception:pass
  return 'other'
 if domain=='underscore' and out[0]['status']=='accept' and out[1]['status']=='accept':
  try:
   a=json.loads(out[0]['value']);b=json.loads(out[1]['value'])
   if a!=b and re.search(rb'[0-9]_\s*(?:$|\n)',data):return 'trailing-numeric-underscore'
  except Exception:pass
 fixed=out[1];message=fixed.get('message','')
 if out[0]['status']=='accept' and fixed['status']=='reject':
  if 'readBlockSequence' in fixed.get('site','') and ':983:' in fixed['site']:return 'tab-indentation'
  if 'readFlowCollection' in fixed.get('site','') and ':761:' in fixed['site']:return 'extra-flow-comma'
  if 'null byte'in message:return 'embedded-null'
 if out[0]['status']=='accept' and fixed['status']=='accept':
  if not out[0].get('ownProto') and fixed.get('ownProto'):return 'prototype-key-setter'
  try:
   a=json.loads(out[0]['value']);b=json.loads(fixed['value'])
   if re.search(rb'&[A-Za-z0-9_]+[ \t]*\r?\n',data) and a!=b:return 'empty-anchor-binding'
  except Exception:pass
 return 'other'

fixtures=[]
base=[('extra-flow-comma','yaml','items: [foo, bar,, baz]\n'),('tab-indentation','yaml','- foo\n\t- bar\n'),('prototype-key-setter','yaml','{ __proto__: {foo: bar} }\n'),('empty-anchor-binding','yaml','foo: &a\nbar: *a\n'),('embedded-null','null-byte','a: 1 #\x00\n'),('trailing-numeric-underscore','underscore','value: 123_\n'),('boolean-number-equality','jsonschema',None)]
sources={'trailing-numeric-underscore':'https://github.com/nodeca/js-yaml/issues/335','extra-flow-comma':'https://github.com/nodeca/js-yaml/issues/321','tab-indentation':'https://github.com/nodeca/js-yaml/issues/80','prototype-key-setter':'https://github.com/nodeca/js-yaml/issues/164','empty-anchor-binding':'https://github.com/nodeca/js-yaml/issues/301','embedded-null':'https://github.com/nodeca/js-yaml/blob/3.14.0/CHANGELOG.md','boolean-number-equality':'https://github.com/horejsek/python-fastjsonschema/blob/master/CHANGELOG.txt'}
for name,domain,text in base:
 for i in range(4):
  if domain=='jsonschema':text=json.dumps({'schema':{'const':False if i%2==0 else True,'description':'irrelevant '+str(i)*30},'instance':0 if i%2==0 else 1,'padding':str(i)*100})
  else:text0=text;text=text0 if i==0 else '# context '+str(i)*30+'\n'+text0+'\n# end '+str(i)*20
  data=text.encode();out=details(data,domain);actual=mechanism(data,domain,out)
  fixtures.append({'name':name+'-'+str(i),'mechanism':name,'domain':domain,'source':sources[name],'original_b64':base64.b64encode(data).decode(),'initial_verified':actual==name,'initial_outcomes':out})
# Mixed known triggers provide an opportunity for mechanism drift.
for i in range(4):
 text='- foo\n\t- bar\n- [baz,,qux]\n'+'# noise '+str(i)*50+'\n';data=text.encode();out=details(data,'yaml');name=mechanism(data,'yaml',out)
 fixtures.append({'name':'compound-'+str(i),'mechanism':name,'domain':'yaml','source':[sources['extra-flow-comma'],sources['tab-indentation']],'original_b64':base64.b64encode(data).decode(),'initial_verified':name in ('tab-indentation','extra-flow-comma'),'initial_outcomes':out})
results=[]
for case in fixtures:
 if not case['initial_verified']:
  results.append(case);print('NOT VERIFIED',case['name'],case['initial_outcomes'],flush=True);continue
 data=base64.b64decode(case['original_b64']);domain=case['domain'];base_sig=sig(case['initial_outcomes']);case['reducers']={}
 for guard in [None,0,1,8,32,128,'all','reason','mechanism']:
  limit=None if guard in ('all','reason') else guard;target_proxy=sig(case['initial_outcomes'],limit,True) if guard not in (None,'mechanism') else None
  def pred(candidate):
   candidate=to_bytes(candidate) if isinstance(candidate,str) else candidate;out=details(candidate,domain)
   if sig(out)!=base_sig:return False
   if guard=='mechanism':return mechanism(candidate,domain,out)==case['mechanism']
   return guard is None or (sig(out,limit,True)==target_proxy and (guard!='reason' or tuple(diagnostic_reason(x) for x in out)==tuple(diagnostic_reason(x) for x in case['initial_outcomes'])))
  r=reduce_concrete(data,'json' if domain=='jsonschema' else 'yaml',pred,max_calls=2000,guarded=True)
  final=r['data'];out=details(final,domain);r.pop('data',None);r.pop('byte_origins',None)
  r.update(mechanism=mechanism(final,domain,out),mechanism_preserved=mechanism(final,domain,out)==case['mechanism'],result_b64=base64.b64encode(final).decode(),final_outcomes=out)
  case['reducers']['partition' if guard is None else str(guard)]=r
 results.append(case);(P/'documented-defects.json').write_text(json.dumps(results,indent=2));print(case['name'],flush=True)
# A falsifying example remains indistinguishable even with an unlimited path list.
a=b'[,,]';b=b'-\n\t-\n';da=details(a,'yaml');db=details(b,'yaml')
proxy_collision={'left_b64':base64.b64encode(a).decode(),'right_b64':base64.b64encode(b).decode(),'left_mechanism':mechanism(a,'yaml',da),'right_mechanism':mechanism(b,'yaml',db),'left_outcomes':da,'right_outcomes':db,'same_proxy':{str(k):sig(da,k,True)==sig(db,k,True) for k in [0,1,8,32,128,None]}}
(P/'proxy-collision.json').write_text(json.dumps(proxy_collision,indent=2))
stress=[]
for n in [16,32,64,128]:
 schema={'properties':{f'k{i:03}':{'const':False} for i in range(n)}};instance={f'k{i:03}':0 for i in range(n)};doc={'schema':schema,'instance':instance};original=details(json.dumps(doc).encode(),'jsonschema');record={'fields':n,'original_path_count':len(sig(original,None,True)[-1]),'tolerated_single_field_deletions':{str(k):0 for k in [0,1,8,32,128,None]}}
 for i in range(n):
  changed={'schema':schema,'instance':{k:v for k,v in instance.items() if k!=f'k{i:03}'}};outcome=details(json.dumps(changed).encode(),'jsonschema')
  for k in [0,1,8,32,128,None]:record['tolerated_single_field_deletions'][str(k)]+=sig(original,k,True)==sig(outcome,k,True)
 stress.append(record)
(P/'path-limit-stress.json').write_text(json.dumps(stress,indent=2))
# Classify a deduplicated, method-selected panel; this is not a held-out corpus.
classification=[]
for case in results:
 if not case['initial_verified']:continue
 seen=set()
 for result in case['reducers'].values():
  if result['result_b64'] in seen:continue
  seen.add(result['result_b64']);before=case['initial_outcomes'];after=result['final_outcomes'];gold=result['mechanism_preserved'] if result['mechanism']!='other' else None
  classification.append({'case':case['name'],'original_mechanism':case['mechanism'],'result_mechanism':result['mechanism'],'gold_preserved':gold,'proxy_retained':{'32':sig(before,32,True)==sig(after,32,True),'all':sig(before,None,True)==sig(after,None,True),'reason':sig(before,None,True)==sig(after,None,True) and tuple(diagnostic_reason(x) for x in before)==tuple(diagnostic_reason(x) for x in after)}})
(P/'proxy-classification.json').write_text(json.dumps(classification,indent=2))
worker.close()

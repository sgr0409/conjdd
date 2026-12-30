"""Five documented regressions in three additional projects, fixed before search.
Each upstream base example plus two harmless context variants. No independent
bug count is assigned to variants. No message is used as a gold mechanism label.
"""
import sys,json,base64,re
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.differential import _Worker
from conjdd.policies import canonical,wire,divergent_paths,diagnostic_reason
from conjdd.concrete import reduce_concrete
P=R/'benchmarks/revision4';P.mkdir(exist_ok=True)
workers={}
for folder,domain in [('ms211','markup'),('ms214','markup'),('ms215','markup'),('tk116','toml'),('tk118','toml')]:workers[folder]=_Worker([sys.executable,str(R/'src/conjdd/diff_workers/revision4_python.py'),str(R/'.tools/revision4-py'/folder),domain])
node=_Worker([str(R/'.tools/node/bin/node'),str(R/'src/conjdd/diff_workers/revision4_json5.js'),str(R/'.tools/revision4-node/node_modules')]);cache={}
seeds=[
 ('json5','prototype-key','json5','https://github.com/json5/json5/security/advisories/GHSA-9c47-m6qq-7p4h',b'{"foo":"bar","__proto__":{"isAdmin":true}}'),
 ('tomlkit','opening-crlf','tk116:tk118','https://github.com/python-poetry/tomlkit/issues/262',b'v = """\r\n foo"""\n'),
 ('tomlkit','empty-table-name','tk116:tk118','https://github.com/python-poetry/tomlkit/issues/258',b'[""]\nx=1\n'),
 ('markupsafe','multiline-markup','ms211:ms215','https://github.com/pallets/markupsafe/issues/310','<!--\n<br\n>\n-->'),
 ('markupsafe','post-strip-whitespace','ms214:ms215','https://github.com/pallets/markupsafe/issues/417','x <!-- comment -->')]

def details(raw,project,pair):
 key=(raw,project,pair)
 if key in cache:return cache[key]
 if project=='markupsafe':
  try:d=json.loads(raw);text=d['html'];assert isinstance(text,str)
  except Exception:return None
  data=text.encode()
 else:data=raw
 request=(json.dumps({'b64':base64.b64encode(data).decode()})+'\n').encode()
 if project=='json5':node.proc.stdin.write(request);out=json.loads(node._readline(5))
 else:
  out=[]
  for folder in pair.split(':'):
   w=workers[folder];w.proc.stdin.write(request);out.append(json.loads(w._readline(5)))
 cache[key]=out;return out

def signature(out,guard):
 if not isinstance(out,list) or len(out)!=2:return None
 values=[canonical(wire(x['value']),'semantic') if x['status']=='accept' else ('status',x['status']) for x in out]
 seen=[];labels=[]
 for v in values:
  if v not in seen:seen.append(v)
  labels.append(seen.index(v))
 result=(tuple(labels),tuple(x['status'] for x in out))
 if guard!='partition':result+=(tuple(x.get('error_class') if x['status']!='accept' else None for x in out),divergent_paths(values,None))
 if guard=='reason':result+=(tuple(diagnostic_reason(x) if x['status']!='accept' else None for x in out),)
 return result

def witness(raw,project,name,out):
 if not isinstance(out,list) or signature(out,'partition')[0]!=(0,1):return None
 try:
  if name=='prototype-key':
   # Native own-property/prototype observations, independent of diagnostics.
   if out[0]['status']==out[1]['status']=='accept' and out[0]['value']['customPrototype'] and not out[1]['value']['customPrototype'] and not out[0]['value']['ownProto'] and out[1]['value']['ownProto']:return name
  elif name=='opening-crlf':
   if re.search(rb'"""\r\n',raw) and all(x['status']=='accept' for x in out):return name
  elif name=='empty-table-name':
   if re.search(rb'\[\s*(["\'])\1\s*\]',raw) and out[0]['error_class']=='EmptyTableNameError' and out[1]['status']=='accept':return name
  else:
   html=json.loads(raw)['html'];a,b=[x['value'] for x in out]
   if name=='multiline-markup' and re.search(r'<[^>]*\n',html) and '<' in a and '<' not in b:return name
   if name=='post-strip-whitespace' and re.search(r'<[^>]*>',html) and a.strip()==b.strip() and a!=b:return name
 except Exception:pass
 return None
rows=[]
for project,name,pair,url,seed in seeds:
 for context in range(3):
  if project=='markupsafe':raw=json.dumps({'html':seed,'padding':'noise'*context}).encode()
  elif project=='tomlkit':raw=(b'' if not context else b'# unrelated context\n'*context)+seed
  else:
   doc=json.loads(seed);doc['padding']='noise'*context;raw=json.dumps(doc,separators=(',',':')).encode() if context else seed
  before=details(raw,project,pair);row={'project':project,'mechanism':name,'pair':pair,'source':url,'context':context,'original_b64':base64.b64encode(raw).decode(),'initial_outcomes':before,'initial_verified':witness(raw,project,name,before)==name,'methods':{}}
  if row['initial_verified']:
   for guard in ['partition','paths','reason']:
    target=signature(before,guard)
    out=reduce_concrete(raw,'toml' if project=='tomlkit' else 'json',lambda candidate:signature(details(candidate,project,pair),guard)==target,max_calls=3000)
    final=out.pop('data');after=details(final,project,pair)
    out.update(result_b64=base64.b64encode(final).decode(),final_outcomes=after,mechanism_witness=witness(final,project,name,after),proxy_preserved=signature(after,guard)==target)
    row['methods'][guard]=out
  rows.append(row)
# Same fixed pair contains two independently documented defects on opposite
# sides. A third, fixed release supplies an independent semantic witness.
contrasts=[]
def contrast_mechanism(raw,out):
 try:
  reference=details(raw,'markupsafe','ms215:ms215')[0]['value']
  a,b=[x['value'] for x in out];html=json.loads(raw)['html']
  if a!=reference and b==reference and re.search(r'<[^>]*\n',html):return 'multiline-markup'
  if a==reference and b!=reference and re.search(r'<[^>]*>',html) and b.strip()==reference.strip():return 'post-strip-whitespace'
 except Exception:pass
 return None
for context in range(3):
 raw=json.dumps({'html':'x<!--\n<br\n>\n-->','padding':'noise'*context}).encode()
 before=details(raw,'markupsafe','ms211:ms214');gold=contrast_mechanism(raw,before)
 assert gold=='multiline-markup'
 row={'context':context,'original_b64':base64.b64encode(raw).decode(),'consumer_pair':'ms211:ms214','gold_reference':'ms215','original_mechanism':gold,'initial_outcomes':before,'methods':{}}
 for guard in ['partition','paths','reason','mechanism']:
  target=signature(before,'partition' if guard=='mechanism' else guard)
  def predicate(candidate):
   outcomes=details(candidate,'markupsafe','ms211:ms214')
   return signature(outcomes,'partition' if guard=='mechanism' else guard)==target and (guard!='mechanism' or contrast_mechanism(candidate,outcomes)==gold)
  out=reduce_concrete(raw,'json',predicate,max_calls=3000)
  final=out.pop('data');after=details(final,'markupsafe','ms211:ms214')
  out.update(result_b64=base64.b64encode(final).decode(),final_outcomes=after,final_mechanism=contrast_mechanism(final,after),mechanism_preserved=contrast_mechanism(final,after)==gold)
  row['methods'][guard]=out
 contrasts.append(row)
# Explicit admissible contraction: no claim that the default search selected it.
original_html='x<!--\n<br\n>\n-->';candidate_html='x\n<>'
a=json.dumps({'html':original_html,'padding':''}).encode();b=json.dumps({'html':candidate_html,'padding':''}).encode()
# The JSON escape representation is also a pure original-byte deletion.
ids=[];cursor=0
for byte in b:
 cursor=a.index(bytes([byte]),cursor);ids.append(cursor);cursor+=1
da=details(a,'markupsafe','ms211:ms214');db=details(b,'markupsafe','ms211:ms214')
assert contrast_mechanism(a,da)=='multiline-markup' and contrast_mechanism(b,db)=='post-strip-whitespace'
assert signature(da,'reason')==signature(db,'reason')
(P/'reason-counterexample.json').write_text(json.dumps({'original_b64':base64.b64encode(a).decode(),'candidate_b64':base64.b64encode(b).decode(),'candidate_origins':ids,'consumer_pair':['MarkupSafe 2.1.1','MarkupSafe 2.1.4'],'gold_reference':'MarkupSafe 2.1.5','original_outcomes':da,'candidate_outcomes':db,'original_mechanism':'multiline-markup','candidate_mechanism':'post-strip-whitespace','same_unlimited_reason_proxy':True,'default_search_selected_candidate':False,'scope':'constructed deletion witness from documented triggers; fixed consumers, independently checked third-release mechanism witness'},indent=2)+'\n')
(P/'fixed-pair-mechanism-drift.json').write_text(json.dumps(contrasts,indent=2)+'\n')
# Apply the outcome-linked pair selector to an independently authored JSON5
# advisory example; record the documented inherited-privilege observation.
from conjdd.concrete import CST
original=seeds[0][4];before=details(original,'json5','json5');parsed=[o['value']['parsed'] for o in before]
selected=None
for key,value,parent in CST('json').pairs(CST('json').parse(original)):
 try:k=json.loads(original[key[0]:key[1]])
 except Exception:continue
 if isinstance(k,str) and parsed[0].get(k)!=parsed[1].get(k):selected=(key[0],value[1]);break
assert selected is not None
a,b=selected;native={'source':seeds[0][3],'original_b64':base64.b64encode(original).decode(),'selected_span':selected,'selection_rule':'first recognized source pair whose key value differs in old/fixed parsed results','initial_outcomes':before,'methods':{}}
def interval(raw,ids):
 positions=[j for j,i in enumerate(ids) if a<=i<b]
 return bool(positions) and positions==list(range(positions[0],positions[0]+b-a)) and [ids[j] for j in positions]==list(range(a,b))
for mode in ['CST-K','Pair-K','Pair-source']:
 target=signature(before,'partition')
 out=reduce_concrete(original,'json',lambda raw:signature(details(raw,'json5','json5'),'partition')==target,max_calls=3000,origin_constraint=interval if mode=='Pair-source' else None,recursive_pairs=mode!='CST-K')
 final=out.pop('data');after=details(final,'json5','json5')
 out.update(result_b64=base64.b64encode(final).decode(),final_outcomes=after,source_witness_retained=interval(final,out['byte_origins']),inherited_admin_witness=bool(after[0].get('inheritedAdmin')) and not after[1].get('inheritedAdmin'))
 native['methods'][mode]=out
(P/'project-source-witness.json').write_text(json.dumps(native,indent=2)+'\n')
(P/'additional-projects.json').write_text(json.dumps(rows,indent=2)+'\n')
# A cross-regression proxy collision, not a claimed within-fixed-pair drift.
accepted=[r for r in rows if r['context']==0 and all(x['status']=='accept' for x in r['initial_outcomes'])]
collisions=[]
for i,a in enumerate(accepted):
 for b in accepted[i+1:]:
  if a['mechanism']!=b['mechanism'] and signature(a['initial_outcomes'],'reason')==signature(b['initial_outcomes'],'reason'):
   collisions.append({'left':a['mechanism'],'right':b['mechanism'],'left_pair':a['pair'],'right_pair':b['pair'],'same_full_reason_proxy':True,'scope':'different regression pairs; not an observed drift with fixed consumers'})
(P/'cross-project-proxy-collisions.json').write_text(json.dumps(collisions,indent=2)+'\n')
print('verified',sum(r['initial_verified'] for r in rows),'of',len(rows),'collisions',len(collisions))
for w in [*workers.values(),node]:w.close()

"""Method-independent mutation holdout for documented trigger witnesses.
No new independent defect or human-debugging claim. Unknown labels stay unknown.
Coverage is Python line coverage of pinned package files, excluding C code.
"""
import sys,json,base64,random,re,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.differential import _Worker
from conjdd.policies import canonical,wire,divergent_paths,diagnostic_reason
P=R/'benchmarks/revision6';rng=random.Random(20261221)
bases=[('opening-crlf','toml','tk116:tk118',b'v = """\r\n foo"""\n'),('empty-table','toml','tk116:tk118',b'[""]\nx=1\n'),('multiline-markup','markup','ms211:ms214',b'x<!--\n<br\n>\n-->'),('post-whitespace','markup','ms214:ms215',b'x <!-- comment -->')]
protocol=[]
for name,kind,pair,raw in bases:
 values={raw,b''}
 values.update(raw[:i]+raw[i+1:] for i in range(len(raw)))
 values.update(raw[:i]+raw[i+2:] for i in range(len(raw)-1))
 for _ in range(96):values.add(bytes(c for c in raw if rng.random()<.65))
 protocol.append({'mechanism':name,'kind':kind,'pair':pair,'original_b64':base64.b64encode(raw).decode(),'candidates_b64':[base64.b64encode(x).decode() for x in sorted(values)]})
(P/'mechanism-protocol.json').write_text(json.dumps({'seed':20261221,'selection':'all single/adjacent-two byte deletions plus 96 independent random masks per original, deduplicated before any reducer/consumer evaluation','scope':'mutation holdout over four already documented mechanisms in two projects; not held-out defects or a population sample','bases':protocol},indent=2)+'\n')
workers={}
def outcome(data,folder,kind):
 key=(folder,kind)
 if key not in workers:workers[key]=_Worker([sys.executable,str(R/'src/conjdd/diff_workers/revision6_python.py'),str(R/'.tools/revision4-py'/folder),kind])
 w=workers[key];w.proc.stdin.write((json.dumps({'b64':base64.b64encode(data).decode()})+'\n').encode());return json.loads(w._readline(5))
def signal(out,mode):
 vals=[canonical(wire(x['value']),'semantic') if x['status']=='accept' else ('status',x['status']) for x in out]
 labels=tuple(0 if v==vals[0] else 1 for v in vals);s=(labels,tuple(x['status'] for x in out))
 if mode!='partition':s+=(tuple(x.get('error_class') for x in out),divergent_paths(vals,None))
 if mode in ('reason','combined'):s+=(tuple(diagnostic_reason(x) for x in out),)
 if mode in ('site','combined'):s+=(tuple(str(x.get('failure_site')) for x in out),)
 if mode in ('coverage','combined'):s+=(tuple(str(x.get('coverage')) for x in out),)
 return s
rows=[]
for base in protocol:
 name=base['mechanism'];kind=base['kind'];pair=base['pair'].split(':');original=base64.b64decode(base['original_b64']);initial=[outcome(original,f,kind) for f in pair]
 for encoded in base['candidates_b64']:
  data=base64.b64decode(encoded);begin=time.perf_counter();out=[outcome(data,f,kind) for f in pair];reference=outcome(data,'ms215',kind) if kind=='markup' else None
  disagreement=signal(out,'partition')[0]==(0,1);label=None;classification='unclassified'
  if not disagreement:label=False;classification='original discrepancy absent'
  elif name=='opening-crlf' and re.search(rb'"""\r\n',data) and all(x['status']=='accept' for x in out):label=True;classification='documented opening-CRLF witness'
  elif name=='empty-table' and re.search(rb'\[\s*(["\'])\1\s*\]',data) and out[0].get('error_class')=='EmptyTableNameError' and out[1]['status']=='accept':label=True;classification='documented empty-table witness'
  elif kind=='markup' and all(x['status']=='accept' for x in out) and reference['status']=='accept':
   a,b=[x['value'] for x in out];gold=reference['value'];text=data.decode('utf8')
   mechanism='multiline-markup' if a!=gold and b==gold and re.search(r'<[^>]*\n',text) else 'post-whitespace' if a==gold and b!=gold and a.strip()==b.strip() and re.search(r'<[^>]*>',text) else 'post-whitespace' if pair==['ms214','ms215'] and a.strip()==b.strip() and re.search(r'<[^>]*>',text) else None
   if mechanism is not None:label=mechanism==name;classification=mechanism
  rows.append({'mechanism':name,'project':'tomlkit' if kind=='toml' else 'markupsafe','candidate_b64':encoded,'outcomes':out,'reference':reference,'witness_label':label,'classification':classification,'initial_statuses':[x['status'] for x in initial],'guards':{m:signal(out,m)==signal(initial,m) for m in ['partition','paths','reason','site','coverage','combined']},'evaluation_seconds':time.perf_counter()-begin})
(P/'mechanism-holdout.json').write_text(json.dumps({'rows':rows,'scope':'Witness preservation under documented criteria, not causal equivalence. Acceptance-based and rejection-based originals separated. Python line coverage omits native extensions.'},indent=2)+'\n');print('method-independent candidates',len(rows),flush=True)
for w in workers.values():w.proc.terminate();w.proc.wait()

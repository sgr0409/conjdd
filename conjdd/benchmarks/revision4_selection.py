"""Census of frozen upstream literal inputs, no author-picked regression subset.
Eligibility and source-witness rule are applied to every pre-existing input.
The witness is the first source pair whose key has a differing consumer value.
All candidates and exclusions remain in the output; no human-benefit claim.
"""
import sys,json,base64,os,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
import yaml
from conjdd.differential import _Worker
from conjdd.concrete import CST,reduce_concrete
P=R/'benchmarks/revision4';P.mkdir(exist_ok=True)
source=R/'benchmarks/revision/historical-extraction.json';corpus=json.loads(source.read_text());manifest=[]
for entry in corpus:
 for index,text in enumerate(entry['inputs']):manifest.append({'issue':entry['issue'],'input_index':index,'text':text,'titles':entry['titles'],'source_file':entry['file']})
(P/'selection-protocol.json').write_text(json.dumps({'frozen_corpus_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'candidates':len(manifest),'rule':'All literal inputs from frozen historical extraction; retain old/fixed disagreements with a recognized pair key whose value differs; choose first such pair in source order; if exactly one version rejects, choose its marked original nonempty source line (backtrack blank lines); preserve that complete source interval; include all exclusions. No noise/context variants.','candidate_sha256':[hashlib.sha256(x['text'].encode()).hexdigest() for x in manifest]},indent=2)+'\n')
worker=_Worker([str(R/'.tools/node/bin/node'),str(R/'src/conjdd/diff_workers/revision4_documented.js')],env=dict(os.environ,REVISION2_NODE=str(R/'.tools/revision2-node/node_modules')));cache={}
def details(raw):
 if raw not in cache:
  worker.proc.stdin.write((json.dumps({'b64':base64.b64encode(raw).decode()})+'\n').encode());cache[raw]=json.loads(worker._readline(5))
 return cache[raw]
def observe(out):
 if not isinstance(out,list):return None
 return tuple((x['status'],x.get('value')) for x in out)
def partition(out):
 obs=observe(out)
 if obs is None:return None
 return (obs[0]==obs[1],tuple(x['status'] for x in out))
def keyvalues(v,key):
 result=[]
 if isinstance(v,dict):
  if key in v:result.append(v[key])
  for child in v.values():result.extend(keyvalues(child,key))
 elif isinstance(v,list):
  for child in v:result.extend(keyvalues(child,key))
 return result
rows=[]
for item in manifest:
 raw=item.pop('text').encode();before=details(raw);row=dict(item,original_b64=base64.b64encode(raw).decode(),initial_outcomes=before,eligible=False)
 target=partition(before)
 if target is None or target[0]:row['exclusion']='no measured old/fixed disagreement'
 else:
  selected=None
  if any(x['status']!='accept' for x in before):
   reject=next((x for x in before if x['status']=='reject' and type(x.get('line')) is int),None)
   if reject is not None:
    lines=raw.splitlines(keepends=True);index=min(reject['line'],len(lines)-1)
    while index>=0 and not lines[index].strip():index-=1
    if index>=0:
     start=sum(len(x) for x in lines[:index]);selected=(start,start+len(lines[index].rstrip(b'\r\n')));row['selection_kind']='reported-error-line'
  values=[json.loads(x['value']) if x.get('value') is not None else None for x in before];pairs=CST('yaml').pairs(CST('yaml').parse(raw))
  for key,value,parent in pairs:
   if selected is not None:break
   try:k=yaml.safe_load(raw[key[0]:key[1]])
   except Exception:continue
   if isinstance(k,str) and keyvalues(values[0],k)!=keyvalues(values[1],k):selected=(key[0],value[1]);row['selection_kind']='differing-value-source-pair';break
  if selected is None:row['exclusion']='no recognized pair links to a differing observed value'
  else:
   a,b=selected;row.update(eligible=True,selected_span=selected,witness_b64=base64.b64encode(raw[a:b]).decode(),reducers={})
   def fidelity(candidate,ids):
    positions=[j for j,i in enumerate(ids) if a<=i<b]
    return bool(positions) and positions==list(range(positions[0],positions[0]+b-a)) and [ids[j] for j in positions]==list(range(a,b))
   for mode in ['partition','source-witness']:
    out=reduce_concrete(raw,'yaml',lambda candidate:partition(details(candidate))==target,max_calls=3000,origin_constraint=fidelity if mode=='source-witness' else None)
    final=out.pop('data');out.update(result_b64=base64.b64encode(final).decode(),source_witness_preserved=fidelity(final,out['byte_origins']),final_outcomes=details(final));row['reducers'][mode]=out
 rows.append(row)
(P/'selected-upstream.json').write_text(json.dumps(rows,indent=2)+'\n');worker.close()
print('candidates',len(rows),'eligible',sum(x['eligible'] for x in rows))
print('issues',sorted({r['issue'] for r in rows if r['eligible']}))

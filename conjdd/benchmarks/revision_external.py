"""Pin production configs; replay independently sourced historical regression inputs
and deterministic grammar mutations. No claim that every disagreement is a bug.
"""
from pathlib import Path
import json,sys,hashlib,urllib.request,random
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'benchmarks')]
from conjdd.differential import Consumers,signature,to_bytes
from conjdd.policies import DetailedConsumers
from revision_study import references,run
OUT=REPO/'benchmarks/revision';UP=REPO/'data/upstream';EVIDENCE=OUT/'external-inputs';EVIDENCE.mkdir(exist_ok=True)

def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'conjdd-research-replication'})
 return urllib.request.urlopen(req,timeout=30).read()

def production():
 manifest=OUT/'production-manifest.json'
 if manifest.exists():return json.loads(manifest.read_text())
 rows=[]
 for repo,branch in [('pypa/pip','main'),('pallets/flask','main'),('microsoft/vscode','main'),('astral-sh/ruff','main')]:
  try:
   commit=json.loads(fetch('https://api.github.com/repos/'+repo+'/commits/'+branch))['sha']
   tree=json.loads(fetch('https://api.github.com/repos/'+repo+'/git/trees/'+commit+'?recursive=1'))['tree']
   for fmt,suffix in [('yaml',('.yaml','.yml')),('toml',('.toml',)),('json',('.json',))]:
    files=[x['path'] for x in tree if x['type']=='blob' and x['path'].endswith(suffix) and ('.github/workflows/' in x['path'] or '/' not in x['path'])][:3]
    for file in files:
     data=fetch('https://raw.githubusercontent.com/'+repo+'/'+commit+'/'+file)
     name=repo.replace('/','-')+'-'+file.replace('/','__')
     p=EVIDENCE/name;p.write_bytes(data)
     rows.append({'fmt':fmt,'repository':repo,'commit':commit,'path':file,'local':str(p.relative_to(REPO)),'sha256':hashlib.sha256(data).hexdigest()})
  except Exception as e:rows.append({'repository':repo,'fetch_error':str(e)})
 manifest.write_text(json.dumps(rows,indent=2));return rows

def study():
 datasets={'production':production(),'historical':[],'generated':[]}
 historical=json.loads((OUT/'historical-extraction.json').read_text())
 for row in historical[:30]:
  data=row['inputs'][0].encode();name='js-yaml-issue-'+str(row['issue'])+'.yaml';p=EVIDENCE/name;p.write_bytes(data)
  datasets['historical'].append({'fmt':'yaml','local':str(p.relative_to(REPO)),
    'source':'https://github.com/nodeca/js-yaml/blob/4.1.0/test/issues/'+row['file'],'issue':'https://github.com/nodeca/js-yaml/issues/'+str(row['issue']),
    'upstream_titles':row['titles'],'sha256':hashlib.sha256(data).hexdigest()})
 rng=random.Random(20261211)
 # Independent generator has no dependency on suite inputs. These are seeded
 # grammar mutations, not independently discovered root causes.
 atoms=['yes','no','2,','0o12','1_000','2001-12-15','null','~','1e999','9223372036854775807','"\\uD800"','true','false','1.0']
 for i in range(120):
  fmt=['yaml','toml','json'][i%3];a=rng.choice(atoms);key='field'+str(i)
  text=f'{key}: {a}\n' if fmt=='yaml' else f'{key} = {a}\n' if fmt=='toml' else '{"'+key+'":'+a+'}'
  if i%7==0:text=text.replace(key,'duplicate')+ ('duplicate: 2\n' if fmt=='yaml' else 'duplicate=2\n' if fmt=='toml' else '')
  p=EVIDENCE/f'generated-{i:03d}.{fmt}';p.write_text(text)
  datasets['generated'].append({'fmt':fmt,'seed':20261211,'local':str(p.relative_to(REPO)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 report={}
 previous=json.loads((OUT/'external-study.json').read_text()) if (OUT/'external-study.json').exists() else {}
 cs={fmt:Consumers(fmt) for fmt in ['yaml','toml','json']};ds={fmt:DetailedConsumers(fmt) for fmt in cs}
 for name,rows in datasets.items():
  output=[]
  for row in rows:
   if 'local' not in row:output.append(row);continue
   cached=next((x for x in previous.get(name,[]) if x.get('local')==row['local'] and x.get('sha256')==row['sha256']),None)
   if cached is not None:output.append(cached);continue
   fmt=row['fmt'];data=(REPO/row['local']).read_bytes();target=signature(cs[fmt].outcomes(data))
   r=dict(row,signature=target,disagreement=len(set(target[0]))>1)
   if r['disagreement']:
    options,status=references(fmt,data,cs[fmt],ds[fmt],target);r['reference_stable']=any(x[2]==0 and x[3] in ['plain','canonical'] and x[4]==80 for x in options);r['any_stable']=bool(options)
    # Run the complete matched comparison for every independent disagreement.
    copy=UP/'revision-external'/Path(row['local']).name;copy.parent.mkdir(exist_ok=True);copy.write_bytes(data)
    r['reduction']=run(fmt,{'file':str(copy.relative_to(UP))})
   output.append(r)
   (OUT/'external-study.json').write_text(json.dumps(report|{name:output},indent=2,default=str))
  report[name]=output;print(name,len(output),'disagreements',sum(r.get('disagreement',False) for r in output),flush=True)
 for c in cs.values():c.close()
 for c in ds.values():c.close()
 (OUT/'external-study.json').write_text(json.dumps(report,indent=2,default=str))
if __name__=='__main__':study()

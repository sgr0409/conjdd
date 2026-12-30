"""Resolve pinned PyPI distribution checksums without selecting newer versions."""
from pathlib import Path
import json,urllib.request,concurrent.futures
R=Path(__file__).resolve().parents[1]
pins=[line.strip() for line in (R/'requirements-revision.lock').read_text().splitlines() if '==' in line and not line.startswith('#')]
def fetch(pin):
 name,version=pin.split('==')
 try:
  data=json.load(urllib.request.urlopen('https://pypi.org/pypi/'+name+'/'+version+'/json',timeout=20))
  return {'pin':pin,'files':[{'filename':x['filename'],'url':x['url'],'sha256':x['digests']['sha256']} for x in data['urls']]}
 except Exception as error:return {'pin':pin,'error':str(error),'files':[]}
targets=['fastjsonschema==2.21.2','fastjsonschema==2.22.0','MarkupSafe==2.1.1','MarkupSafe==2.1.4','MarkupSafe==2.1.5','tomlkit==0.11.6','tomlkit==0.11.8']
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,list(dict.fromkeys(pins+targets))))
p=R/'benchmarks/revision6/dependency-checksums.json';p.write_text(json.dumps({'source':'https://pypi.org/pypi/{name}/{version}/json','records':rows},indent=2)+'\n')
if all(x['files'] for x in rows):
 (R/'requirements-revision6-hashed.lock').write_text('\n'.join(x['pin']+' '+' '.join('--hash=sha256:'+f['sha256'] for f in x['files']) for x in rows if x['pin'] in pins)+'\n')
print('resolved',sum(bool(x['files']) for x in rows),'/',len(rows));print('unresolved',[x['pin'] for x in rows if not x['files']])

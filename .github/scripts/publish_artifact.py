"""Publish the explicitly named research snapshot after checking all file hashes."""
from pathlib import Path
import os, json, hashlib, urllib.request, urllib.error, urllib.parse, zipfile
repo=os.environ['GITHUB_REPOSITORY'];tag=os.environ['GITHUB_REF_NAME'];commit=os.environ['GITHUB_SHA']
assert repo=='sgr0409/conjdd' and tag=='ieee-access-artifact-v1'
asset=Path('release/conjdd-ieee-access-artifact-v1.zip');expected=Path('release/SHA256SUMS.txt').read_text().split()[0]
assert hashlib.sha256(asset.read_bytes()).hexdigest()==expected
with zipfile.ZipFile(asset) as z:
 assert z.testzip() is None
 manifest=json.loads(z.read('SHA256-inputs.json'))
 assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in manifest.items())
headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
def request(url,method='GET',data=None,ctype='application/json'):
 body=json.dumps(data).encode() if isinstance(data,dict) else data
 req=urllib.request.Request(url,data=body,method=method,headers=dict(headers,**{'Content-Type':ctype}))
 with urllib.request.urlopen(req,timeout=120) as response:return json.load(response)
base='https://api.github.com/repos/'+repo
try:
 release=request(base+'/releases/tags/'+tag)
 assert release['draft'], 'A published release already exists; refuse to replace it.'
except urllib.error.HTTPError as error:
 if error.code!=404:raise
 notes=Path('release/NOTES.md').read_text()+'\nExact source commit: `'+commit+'`\n'
 release=request(base+'/releases','POST',{'tag_name':tag,'target_commitish':commit,'name':'conjdd: IEEE Access reproduction artifact v1','body':notes,'draft':True,'prerelease':False})
existing={a['name'] for a in release['assets']}
for path in [asset,Path('release/SHA256SUMS.txt')]:
 if path.name in existing:raise RuntimeError('Release asset already exists; refuse to replace it: '+path.name)
 upload=release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name)
 result=request(upload,'POST',path.read_bytes(),'application/zip' if path.suffix=='.zip' else 'text/plain')
 assert result['size']==path.stat().st_size
release=request(base+'/releases/'+str(release['id']),'PATCH',{'draft':False,'make_latest':'true'})
print('Published '+release['html_url'])

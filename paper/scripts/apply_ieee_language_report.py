"""Selective response to IEEE language feedback; preserves code, math and evidence."""
from pathlib import Path
import json,re
D=Path(__file__).resolve().parents[1];A=D/'ieee-access'
files=['abstract.tex','review-revision.tex','contract-core.tex','provenance-proofs.tex','results-core.tex','principal-findings.tex','supporting-methods.tex','acknowledgment.tex','declarations.tex','secondary-methods.tex']
plan=json.loads((A/'language-report-corrections.json').read_text())
changes=[]
for name in files:
 p=A/name;t=p.read_text()
 for item in plan:
  count=t.count(item['old'])
  if count:
   t=t.replace(item['old'],item['new'])
   changes.append({'file':name,'occurrences':count,**item})
 p.write_text(t)
print('Applied selective IEEE language corrections:',sum(x['occurrences'] for x in changes),'edits in',len({x['file'] for x in changes}),'files.')

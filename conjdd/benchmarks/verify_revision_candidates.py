"""Validate deterministic intermediate-candidate samples against real Node CLI."""
from pathlib import Path
import sys,json,hashlib
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'benchmarks')]
from conjdd.node_verification import real_node_trigger_files
OUT=REPO/'benchmarks/revision'
rows=[]
for p in OUT.glob('ablation-CVE-*.json'):
 c=json.loads(p.read_text())
 for r in c['intermediate_sample']:rows.append(r)
unique={hashlib.sha256(r['text'].encode()).hexdigest():r for r in rows}
selected=[unique[k] for k in sorted(unique)[:1000]]
documents={f'candidate-{i:05}.md':r['text'] for i,r in enumerate(selected)}
node=REPO/'.tools/node/bin/node';validator=REPO.parent/'okf-bench/data/upstream/okf-conformance'
actual=real_node_trigger_files(documents,validator,str(node))
comparisons=[{'file':name,'sha256':hashlib.sha256(text.encode()).hexdigest(),'ported':r['ported'],'real':name in actual} for (name,text),r in zip(documents.items(),selected)]
result={'selection':'SHA256-order sample, at most 80 per ablation input then at most 1000 unique candidates; accepts and rejects included','sample_size':len(comparisons),
 'real_triggered':len(actual),'ported_triggered':sum(r['ported'] for r in comparisons),'mismatches':[r for r in comparisons if r['ported']!=r['real']],'comparisons':comparisons,
 'candidate_inputs':documents}
(OUT/'intermediate-node-validation.json').write_text(json.dumps(result,indent=2));print(result['sample_size'],'candidates',len(result['mismatches']),'mismatches')

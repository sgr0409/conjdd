"""Standard-library reanalysis of the additional provenance studies."""
import json,statistics,collections,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent/'revision3'
load=lambda n:json.loads((P/n).read_text())
occ=load('occurrences.json');source=load('source-defects.json');guard=load('additional-mechanisms.json')
summary={'units':'48 designed occurrence tasks; 12 source-location tasks from four regressions; 20 additional mechanism inputs from two mechanisms, not 20 bugs','occurrence':{},'source':{},'guard':{},'input_hashes':{n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['occurrences.json','source-defects.json','additional-mechanisms.json']}}
for fmt in ['json','yaml']:
 rows=[r for r in occ if r['format']==fmt];summary['occurrence'][fmt]={'n':len(rows),'methods':{}}
 for mode in rows[0]['reducers']:
  vals=[r['reducers'][mode] for r in rows]
  summary['occurrence'][fmt]['methods'][mode]={'retained':sum(v['selection_preserved'] for v in vals),'median_bytes':statistics.median(v['bytes'] for v in vals),'median_calls':statistics.median(v['calls'] for v in vals),'capped':sum(v['capped'] for v in vals),'certified':sum(v['certified'] for v in vals)}
for name in sorted({r['name'] for r in source}):
 rows=[r for r in source if r['name']==name];summary['source'][name]={'n':len(rows),'original_cst_error':sum(r['original_cst_error'] for r in rows),'methods':{}}
 for mode in rows[0]['reducers']:
  vals=[r['reducers'][mode] for r in rows]
  summary['source'][name]['methods'][mode]={'retained':sum(v['source_witness_preserved'] for v in vals),'median_bytes':statistics.median(v['bytes'] for v in vals),'median_calls':statistics.median(v['calls'] for v in vals),'capped':sum(v['capped'] for v in vals)}
for name in sorted({r['mechanism'] for r in guard}):
 rows=[r for r in guard if r['mechanism']==name];summary['guard'][name]={'n':len(rows),'verified':sum(r['verified'] for r in rows),'methods':{}}
 for mode in ['partition','paths','reason']:
  vals=[r['reducers'][mode] for r in rows if r['verified']]
  summary['guard'][name]['methods'][mode]={'known_preserved':sum(v['mechanism_preserved'] for v in vals),'unclassified':sum(v['verified_mechanism'] is None for v in vals),'median_bytes':statistics.median(v['bytes'] for v in vals),'capped':sum(v['capped'] for v in vals)}
(P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))

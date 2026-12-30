"""Executable policy counterexamples, not additional discovered defects."""
import sys,json,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from conjdd.policies import canonical,wire
from conjdd.profiles import exact_reference
cases=[('native integer/float',1,1.0,'strict distinction can be irrelevant to a value-only task; meaningful to typed edits'),('typed mapping key',{1:'v'},{'1':'v'},'relaxed stringification erases native key-type evidence'),('tuple/list',[1,2],(1,2),'worker wire model has already erased this native distinction'),('negative zero',-0.0,0.0,'numeric normalization may erase a sign-sensitive observation')]
rows=[]
for name,a,b,reason in cases:
 row={'name':name,'left_native':repr(a),'right_native':repr(b),'task_dependence':reason,'equal':{}}
 for policy in ['wire-strict','semantic','relaxed']:
  try:row['equal'][policy]=canonical(wire(a),'strict' if policy=='wire-strict' else policy)==canonical(wire(b),'strict' if policy=='wire-strict' else policy)
  except Exception as error:row['equal'][policy]={'unverified':type(error).__name__}
 row['exact_reference_equal']=exact_reference(a)==exact_reference(b);rows.append(row)
(R/'benchmarks/revision6/normalization-examples.json').write_text(json.dumps(rows,indent=2)+'\n');print('policy examples',len(rows))

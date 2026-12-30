"""Paired eager/streamed construction; deterministic alternating order.
Identical predicates, budgets and repeat counts; compare per-input medians.
"""
import sys,json,time,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision5';cases=json.loads((P/'scalability-inputs.json').read_text());out=[]
MODE=sys.argv[1] if len(sys.argv)>1 else 'streaming'
for i,row in enumerate(cases):
 for repeat in range(3):
  for stream in ([False,True] if (i+repeat)%2==0 else [True,False]):
   start=time.perf_counter()
   try:
    proc=subprocess.run([sys.executable,str(R/'benchmarks/revision5_scalability.py'),'child',str(i),'Tree' if MODE=='streaming' else 'Strict-source','64','0',str(int(stream)) if MODE=='streaming' else '0',str(int(stream)) if MODE!='streaming' else '0'],capture_output=True,text=True,timeout=5)
    if proc.returncode==0:r=json.loads(proc.stdout.splitlines()[-1]);r['status']='completed'
    else:r={'case':row['id'],'status':'error','error':proc.stderr[-1000:]}
   except subprocess.TimeoutExpired:r={'case':row['id'],'status':'timeout','wall_limit_seconds':5}
   r.update(optimization_enabled=stream,stream_structural=stream if MODE=='streaming' else False,repeat=repeat,total_process_seconds=time.perf_counter()-start);out.append(r)
(P/('streaming-optimization.json' if MODE=='streaming' else 'type-cache-optimization.json')).write_text(json.dumps(out,indent=2)+'\n');print('completed',len(out),'paired streaming/eager runs')

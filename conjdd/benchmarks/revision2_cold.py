"""216 outer-process cold runs with sampled descendant RSS, 36 cases x 3 x 2."""
import sys,json,hashlib,time,subprocess,statistics
from pathlib import Path
import psutil
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision2';allrows=json.loads((R/'benchmarks/revision/matched.json').read_text());chosen=[]
for fmt in ['yaml','toml','json']:
 rows=sorted([r for r in allrows if r['fmt']==fmt],key=lambda r:(r['input_bytes'],r['file']));chosen += [rows[round(i*(len(rows)-1)/11)] for i in range(12)]
result=[]
for repeat in range(2):
 for i,row in enumerate(chosen):
  methods=['flat-key','cst-provenance','hybrid'];methods=methods[(i+repeat)%3:]+methods[:(i+repeat)%3]
  for method in methods:
   start=time.perf_counter();proc=subprocess.Popen([sys.executable,str(R/'benchmarks/revision_performance.py'),'--worker',row['file'],row['fmt'],method],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=R);peak=0;samples=0
   while proc.poll() is None:
    try:
     parent=psutil.Process(proc.pid);rss=0
     for process in [parent]+parent.children(recursive=True):
      try:rss+=process.memory_info().rss
      except (psutil.NoSuchProcess,psutil.AccessDenied):pass
     peak=max(peak,rss);samples+=1
    except psutil.NoSuchProcess:pass
    time.sleep(.003)
   stdout,stderr=proc.communicate();elapsed=time.perf_counter()-start
   rowout=json.loads(stdout) if not proc.returncode else {'file':row['file'],'method':method,'error':stderr[-1000:]}
   rowout.update(repeat=repeat,process_wall_seconds=elapsed,sampled_peak_process_tree_rss_bytes=peak,rss_samples=samples,budget=1000,input_bytes=row['input_bytes']);result.append(rowout);print(len(result),flush=True)
(P/'cold-processes.json').write_text(json.dumps(result,indent=2))

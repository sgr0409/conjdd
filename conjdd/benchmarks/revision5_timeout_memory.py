"""Diagnostic RSS samples on unique timed-out scalability configurations.
Five-second limits remain; sampled maxima are lower bounds, not full-run peaks.
"""
import sys,json,time,subprocess
from pathlib import Path
import psutil
R=Path(__file__).resolve().parents[1];P=R/'benchmarks/revision5';source=json.loads((P/'scalability.json').read_text());cases=json.loads((P/'scalability-inputs.json').read_text());index={r['id']:i for i,r in enumerate(cases)};jobs={}
for r in source:
 if r['status']=='timeout':jobs[(r['case'],r['method'],r['budget'],r['compact_trace'])]=r
out=[]
for (case,method,budget,compact),r in jobs.items():
 command=[sys.executable,str(R/'benchmarks/revision5_scalability.py'),'child',str(index[case]),method,str(budget),str(int(compact))]
 p=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);process=psutil.Process(p.pid);start=time.perf_counter();peak=0;samples=0
 while p.poll() is None and time.perf_counter()-start<5:
  try:peak=max(peak,process.memory_info().rss);samples+=1
  except psutil.Error:break
  time.sleep(.01)
 limited=p.poll() is None
 if limited:p.kill()
 p.wait()
 out.append({'case':case,'method':method,'budget':budget,'compact_trace':compact,'sampled_peak_rss_lower_bound':peak,'samples':samples,'limited':limited,'seconds':time.perf_counter()-start})
(P/'timeout-memory.json').write_text(json.dumps(out,indent=2)+'\n');print('profiled',len(out),'unique timeout configurations')

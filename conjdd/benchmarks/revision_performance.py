"""Three cold runs on a fixed size-stratified 12-case cohort; sampled process-tree RSS."""
import sys,json,time,subprocess,os,statistics,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')];P=R/'benchmarks/revision'
if '--worker' in sys.argv:
 from revision_study import Consumers,DetailedConsumers,signature,keys_of,references,Meter,to_bytes,Config,Engine,reduce_concrete
 start=time.perf_counter();file,fmt,method=sys.argv[-3:];data=(R/'data/upstream'/file).read_bytes();c=Consumers(fmt);d=DetailedConsumers(fmt) if method=='hybrid' else None
 target=signature(c.outcomes(data));keys=keys_of(c.outcomes(data));meter=Meter(c,target,keys);setup_end=None
 if method=='hybrid':options,_=references(fmt,data,c,d,target)
 else:options=[]
 setup_end=time.perf_counter();search_start=setup_end
 if options:
  tree,render,*_=options[0];out=Engine(tree,render,meter,Config(reflow=fmt=='yaml',max_calls=1000)).run()
 else:out=reduce_concrete(data,fmt,meter,max_calls=1000,guarded=method in ('hybrid','cst-provenance'),token_first=method!='flat-key')
 valid=signature(c.outcomes(to_bytes(out['text'])))==target
 search_end=time.perf_counter();c.close()
 if d is not None:d.close()
 print(json.dumps({'file':file,'fmt':fmt,'method':method,'valid':valid,'setup_seconds':setup_end-start,'search_seconds':search_end-search_start,'end_to_end_seconds':time.perf_counter()-start,'calls':meter.calls,'parser_invocations':meter.invocations,'renderer_seconds':out.get('renderer_seconds',0),'certified':out['certified'],'capped':out['capped']}));sys.exit()
import psutil
rows=json.loads((P/'matched.json').read_text());rows.sort(key=lambda r:(r['input_bytes'],r['file']));chosen=[rows[round(i*(len(rows)-1)/11)] for i in range(12)];results=[]
for row in chosen:
 for method in ['flat-key','hybrid']:
  for repeat in range(3):
   cp=P/('performance-'+hashlib.sha256((row['file']+method+str(repeat)).encode()).hexdigest()[:16]+'.json')
   if cp.exists():results.append(json.loads(cp.read_text()));continue
   process_start=time.perf_counter()
   proc=subprocess.Popen([sys.executable,__file__,'--worker',row['file'],row['fmt'],method],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);peak=0;samples=0
   while proc.poll() is None:
    try:
     parent=psutil.Process(proc.pid);rss=0
     for process in [parent]+parent.children(recursive=True):
      try:rss+=process.memory_info().rss
      except (psutil.NoSuchProcess,psutil.AccessDenied):pass
     peak=max(peak,rss);samples+=1
    except psutil.NoSuchProcess:pass
    time.sleep(.003)
   stdout,stderr=proc.communicate();process_seconds=time.perf_counter()-process_start
   out=json.loads(stdout) if proc.returncode==0 else {'file':row['file'],'method':method,'error':stderr[-500:]}
   out.update(process_wall_seconds=process_seconds,repeat=repeat,sampled_peak_process_tree_rss_bytes=peak,rss_samples=samples,rss_interval_seconds=.003)
   cp.write_text(json.dumps(out,indent=2));results.append(out);print(len(results),flush=True)
(P/'performance.json').write_text(json.dumps(results,indent=2))

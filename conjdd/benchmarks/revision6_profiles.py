"""Instrumentation and trace-representation costs; not uninstrumented latency.
Fresh child processes isolate process high-water memory. Cooperative deadlines
are checked at oracle boundaries and are not equivalent to a hard process kill.
"""
import sys,json,time,subprocess,base64,resource,tracemalloc,cProfile,pstats,io
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'));P=R/'benchmarks/revision6'
def child(fmt,size,representation,strict):
 from conjdd.concrete import reduce_concrete
 from conjdd.source_audit import SourceAudit
 raw=(b'{"target":"BUG","noise":"'+b'x'*size+b'"}') if fmt=='json' else b'target: BUG\nnoise: '+b'x'*size+b'\n'
 tracemalloc.start();start=time.perf_counter();audit=SourceAudit(fmt,raw);setup=time.perf_counter()-start
 options={'compact_trace':representation=='packed','interval_trace':representation=='interval','profile_costs':True,'best_on_budget':True,'max_seconds':.1}
 profiler=cProfile.Profile();profiler.enable()
 out=reduce_concrete(raw,fmt,lambda x:b'BUG' in x,max_calls=32,origin_constraint=audit.strict if strict else None,**options)
 profiler.disable();current,peak=tracemalloc.get_traced_memory();tracemalloc.stop();buf=io.StringIO();pstats.Stats(profiler,stream=buf).sort_stats('cumulative').print_stats(12)
 print(json.dumps({'fmt':fmt,'input_bytes':len(raw),'representation':representation,'strict':strict,'setup_seconds':setup,'wall_seconds':time.perf_counter()-start,'python_allocations_peak_bytes':peak,'peak_process_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),'profile':out['profile_costs'],'calls':out['calls'],'attempts':out['constraint_attempts'],'output_bytes':out['bytes'],'result_b64':base64.b64encode(out['data']).decode(),'valid':b'BUG' in out['data'],'fidelity_verified':audit.strict(out['data'],out['byte_origins']) if strict else out['cst']['recognized_key_provenance'],'capped':out['capped'],'certified':out['certified'],'cprofile':buf.getvalue(),'timing_scope':'includes tracemalloc and cProfile; 0.1s cooperative deadline after setup, 32 requests, not uninstrumented benchmark or hard timeout'}))
if len(sys.argv)>1 and sys.argv[1]=='--child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4],sys.argv[5]=='1');raise SystemExit
rows=[]
for fmt in ['json','yaml']:
 for size in [128,1024,16384]:
  for strict in [False,True]:
   for representation in ['list','packed','interval']:
    for repeat in range(2):
     proc=subprocess.run([sys.executable,__file__,'--child',fmt,str(size),representation,str(int(strict))],capture_output=True,text=True,timeout=20)
     if proc.returncode:raise RuntimeError(proc.stderr)
     row=json.loads(proc.stdout);row['repeat']=repeat;rows.append(row)
(P/'profiles.json').write_text(json.dumps({'runs':rows,'scope':'Fresh Python-process RSS and traced allocations; interpreter/import/CST/cache costs included. Mac RSS is bytes; Linux ru_maxrss is converted on replay.'},indent=2)+'\n')
# Trace-only allocation isolates trace payload without claiming whole-process savings.
trace=[]
for n in [1024,16384,1048576]:
 for representation in ['list','packed','interval']:
  from array import array
  from conjdd.interval_trace import IntervalTrace
  tracemalloc.start();t=time.perf_counter();obj=list(range(n)) if representation=='list' else array('I',range(n)) if representation=='packed' else IntervalTrace(range(n));elapsed=time.perf_counter()-t;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
  trace.append({'input_bytes':n,'representation':representation,'allocation_peak_bytes':peak,'construction_seconds':elapsed,'offsets':len(obj),'scope':'initial trace allocation only, not whole reducer process RSS'})
(P/'trace-allocation.json').write_text(json.dumps(trace,indent=2)+'\n');print('profiled',len(rows),'fresh runs and',len(trace),'trace allocations')

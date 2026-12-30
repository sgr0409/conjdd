"""792 measured library runs: size-stratified cases, latency and worker reuse.
Cold means fresh parser workers, not a new Python interpreter. Earlier outer
process measurements remain a separate experiment. Injected latency is measured,
not inferred from request counts; it applies to base consumer triples in setup
and search, while diagnostic decoder work remains separately timed overhead.
"""
import sys,json,time,base64,statistics,hashlib,random
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
from revision_study import Consumers,DetailedConsumers,Meter,signature,keys_of,references,Engine,Config,to_bytes,reduce_concrete
P=R/'benchmarks/revision2';allrows=json.loads((R/'benchmarks/revision/matched.json').read_text());chosen=[]
for fmt in ['yaml','toml','json']:
 rows=sorted([r for r in allrows if r['fmt']==fmt],key=lambda r:(r['input_bytes'],r['file']));chosen += [rows[round(i*(len(rows)-1)/11)] for i in range(12)]
results=[];budget=600
for fmt in ['yaml','toml','json']:
 for delay in [0.,.0002,.002]:
  subset=[r for r in chosen if r['fmt']==fmt];subset=subset if not delay else [subset[i] for i in [0,4,7,11]]
  repeats=3 if not delay else 1
  for reuse in ['cold','reuse']:
   for method in ['Flat-K','CST-K','Hybrid']:
    shared_c=shared_d=None
    for repeat in range(repeats):
     # Deterministic rotation counters order effects without favorable sorting.
     rows=subset[repeat:]+subset[:repeat]
     for row in rows:
      key=hashlib.sha256((row['file']+method+reuse+str(delay)+str(repeat)).encode()).hexdigest()[:20];cp=P/('perf-'+key+'.json')
      # Whole blocks are rerun; a reused worker must actually process earlier cases.
      start=time.perf_counter();c=shared_c if shared_c is not None else Consumers(fmt);d=(shared_d if shared_d is not None else DetailedConsumers(fmt)) if method=='Hybrid' else None
      native=c.outcomes;counts={'triples':0,'sleep_seconds':0.}
      def latency(data):
       counts['triples']+=1
       if delay:
        s=time.perf_counter();time.sleep(delay);counts['sleep_seconds']+=time.perf_counter()-s
       return native(data)
      c.outcomes=latency
      if d is not None:d.cache.clear()
      data=base64.b64decode(row['original_b64']);target=signature(c.outcomes(data));keys=keys_of(c.outcomes(data));opts,_=references(fmt,data,c,d,target) if method=='Hybrid' else ([],[]);setup_end=time.perf_counter();meter=Meter(c,target,keys)
      try:
       if opts:
        tree,renderer,*_=opts[0];out=Engine(tree,renderer,meter,Config(reflow=fmt=='yaml',max_calls=budget)).run()
       else:out=reduce_concrete(data,fmt,meter,max_calls=budget,guarded=method!='Flat-K',token_first=method!='Flat-K')
       record={'valid':signature(native(to_bytes(out['text'])))==target,'bytes':out['bytes'],'capped':out['capped'],'certified':out['certified'],'calls':meter.calls,'search_parser_invocations':meter.invocations,'renderer_seconds':out.get('renderer_seconds',0)}
      except Exception as e:record={'error':type(e).__name__+': '+str(e)}
      search_end=time.perf_counter();c.outcomes=native
      if reuse=='cold':c.close();d.close() if d is not None else None
      else:shared_c=c;shared_d=d
      record.update(file=row['file'],fmt=fmt,method=method,reuse=reuse,delay_seconds=delay,repeat=repeat,input_bytes=len(data),setup_seconds=setup_end-start,search_seconds=search_end-setup_end,total_seconds=time.perf_counter()-start,base_consumer_triples=counts['triples'],injected_sleep_seconds=counts['sleep_seconds'],budget=budget)
      cp.write_text(json.dumps(record,indent=2));results.append(record);print(len(results),flush=True)
    if shared_c is not None:shared_c.close()
    if shared_d is not None:shared_d.close()
(P/'performance-grid.json').write_text(json.dumps(results,indent=2))

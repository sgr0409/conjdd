"""Source-anchored identity rendering, not an enlarged serialization grid."""
import sys,json,base64,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from conjdd.anchored_json import AnchoredJSON,AnchoredEngine
from conjdd.policies import DetailedConsumers
from conjdd.reduction import Config
P=R/'benchmarks/revision5';rows=json.loads((R/'benchmarks/revision/matched.json').read_text());out=[]
for row in rows:
 data=base64.b64decode(row['original_b64']);record={'file':row['file'],'fmt':row['fmt'],'original_b64':row['original_b64'],'applicable':False}
 if row['fmt']!='json':record['abstention']='source-anchored bridge implemented only for JSON'
 else:
  start=time.perf_counter();c=DetailedConsumers('json')
  try:
   anchor=AnchoredJSON(data);target=c.signature(data,'semantic',True,None,True)
   if target is None:raise ValueError('unmeasurable original')
   initial=anchor.render(anchor.origins.root).encode();assert initial==data
   e=AnchoredEngine(data,lambda text,tree:c.signature(text.encode(),'semantic',True,None,True)==target,Config(reflow=False,hoist=False,max_calls=2000))
   record['discovery_seconds']=time.perf_counter()-start;result=e.run();record.update(applicable=True,result=result,total_seconds=time.perf_counter()-start,actual_consumer_invocations=c.invocations,valid=c.signature(result['text'].encode(),'semantic',True,None,True)==target)
  except Exception as error:record['abstention']=type(error).__name__+': '+str(error)
  finally:c.close()
 out.append(record)
(P/'anchored-primary.json').write_text(json.dumps(out,indent=2,default=str)+'\n');print('applicable',sum(x['applicable'] for x in out),'smaller',sum(x['applicable'] and x['result']['bytes']<len(base64.b64decode(x['original_b64'])) for x in out))

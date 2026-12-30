"""Constraint-matched revision experiments. Writes new evidence; never overwrites legacy results.

Run with .tools/revision-venv/bin/python benchmarks/revision_study.py.
All 180 legacy disagreements are retained, including every inapplicable,
capped and failed run. Cold consumer caches are used for each reducer.
"""
from __future__ import annotations
import base64,copy,hashlib,json,os,resource,sys,time,tracemalloc
from pathlib import Path
from collections import Counter
from dataclasses import replace
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'benchmarks')]
from conjdd.differential import Consumers,signature,to_text,to_bytes,map_keys
from conjdd.policies import DetailedConsumers
from conjdd.reduction import Engine,Config
from conjdd.concrete import reduce_concrete
from differential_study import corpus,_python_tree,_render_fn
OUT=REPO/'benchmarks/revision';OUT.mkdir(exist_ok=True)
CALL_BUDGET=int(os.environ.get('CONJDD_REVISION_CALLS','6000'))

class Meter:
    def __init__(self,consumers,target,keys=None,cause=None):
        self.c=consumers;self.target=target;self.keys=keys;self.calls=0;self.invocations=0;self.cache={};self.seconds=0.;self.cause=cause
    def __call__(self,data,tree=None):
        if isinstance(data,str):data=to_bytes(data)
        self.calls+=1
        if data in self.cache:return self.cache[data]
        start=time.perf_counter();self.invocations+=3
        outcomes=self.c.outcomes(data)
        result=signature(outcomes)==self.target
        if result and self.keys is not None:
            found=set()
            for o in outcomes:
                if o is not None:map_keys(o,found)
            result=found<=self.keys
        if result and self.cause is not None:
            c,target=self.cause;result=c.signature(data,'semantic',True,32)==target
        self.seconds+=time.perf_counter()-start;self.cache[data]=result
        return result

def keys_of(outcomes):
    keys=set()
    for o in outcomes:
        if o is not None:map_keys(o,keys)
    return keys

def convert_value(fmt,value):
    if fmt=='yaml':
        docs=value
        if len(docs)!=1:return docs,'stream'
        value=docs[0]
    if isinstance(value,(dict,list)) and value:return value,'single'
    return [value],'wrapped'

def references(fmt,data,c,d,target):
    options=[];status=[]
    for index in range(3):
        try:
            if index==0:tree,shape=_python_tree(fmt,data)
            else:
                if d.details(data)[index]['status']!='accept':
                    status.append({'reference':index,'status':'reject-or-failure'});continue
                tree,shape=convert_value(fmt,d.tree(data,index))
        except Exception as e:status.append({'reference':index,'status':'unavailable','error':type(e).__name__});continue
        profiles=['plain','single_quoted','double_quoted','literal','folded'] if fmt=='yaml' and shape!='stream' else ['canonical']
        for style in profiles:
            for width in ([40,80,120] if fmt=='yaml' else [80]):
                render,default=_render_fn(fmt,shape)
                if fmt=='json':
                    # Both ASCII escape and UTF-8 renderings are tried explicitly.
                    pass
                actual=style if style in ['plain','single_quoted','double_quoted','literal','folded'] else default
                try:
                    text=render(tree,actual,width)
                    stable=signature(c.outcomes(to_bytes(text)))==target
                except Exception:stable=False
                status.append({'reference':index,'profile':actual,'width':width,'stable':stable})
                if stable:options.append((tree,lambda t,r=render,s=actual,w=width:r(t,s,w),index,actual,width))
    return options,status

def category(fmt,file,data):
    s=(file+' '+data[:3000].decode('utf-8','replace')).lower()
    for key,terms in [
      ('duplicate-keys',['duplicate','same-key','duplicate_key']),('numeric-range-precision',['number','integer','float','numeric','nan','infinity']),
      ('unicode-encoding',['unicode','utf','surrogate','bom']),('escaping',['escape','backslash']),
      ('nesting-resources',['nested','nesting','100000']),('scalar-resolution',['tag','boolean','scalar','omap']),
      ('directives-anchors',['directive','%yaml','anchor','alias']),('whitespace-comments',['comment','whitespace','tab','crlf','newline']),
      ('collection-syntax',['array','object','sequence','mapping','table'])]:
        if any(t in s for t in terms):return key
    return 'other-syntax'

def run(fmt,row):
    path=REPO/'data/upstream'/row['file'];data=path.read_bytes();c=Consumers(fmt);d=DetailedConsumers(fmt)
    target=signature(c.outcomes(data));original_keys=keys_of(c.outcomes(data));cause=d.signature(data,'semantic',True,32)
    result={'fmt':fmt,'file':row['file'],'category':category(fmt,row['file'],data),'original_b64':base64.b64encode(data).decode(),
            'input_sha256':hashlib.sha256(data).hexdigest(),'input_chars':len(to_text(data)),'input_bytes':len(data),'reducers':{}}
    options,profile_status=references(fmt,data,c,d,target);result['profile_attempts']=profile_status
    basic=[o for o in options if o[2]==0 and o[3] in ('plain','canonical') and o[4]==80]
    result['single_reference_stable']=bool(basic);result['multi_reference_stable']=bool(options)
    for reducer in ['flat-key','flat-key-profile','token','cst-provenance','tree-full','hdd-render-scalar','hybrid','cause-hybrid']:
        c.cache={} if hasattr(c,'cache') else None
        meter=Meter(c,target,original_keys if reducer in ('flat-key','flat-key-profile','cst-provenance','hybrid','cause-hybrid') else None,(d,cause) if reducer=='cause-hybrid' and cause is not None else None)
        start=time.perf_counter();tracemalloc.start();mem_before=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        try:
            opt=basic[0] if basic else None
            if reducer=='flat-key-profile':
                if opt is None:out={'applicable':False,'reason':'not render-stable under reference profile'}
                else:
                    tree,render,*_=opt
                    initial=to_bytes(render(tree))
                    def fixed(candidate):
                        try:
                            t,shape=_python_tree(fmt,candidate)
                            return to_bytes(render(t))==candidate
                        except Exception:return False
                    out=reduce_concrete(initial,fmt,meter,max_calls=CALL_BUDGET,guarded=False,token_first=False,profile=fixed)
                    out['applicable']=True;out['starting_render_sha256']=hashlib.sha256(initial).hexdigest()
            elif reducer in ['tree-full','hdd-render-scalar']:
                if opt is None:out={'applicable':False,'reason':'not render-stable under reference profile'}
                else:
                    tree,render,*_=opt
                    cfg=Config(reflow=fmt=='yaml',hoist=reducer=='tree-full',hierarchical=reducer=='hdd-render-scalar',max_calls=CALL_BUDGET)
                    out=Engine(tree,render,meter,cfg).run();out['applicable']=True
            elif reducer in ('hybrid','cause-hybrid') and options:
                tree,render,*_=options[0]
                if reducer=='cause-hybrid' and not meter(render(tree)):out={'applicable':False,'reason':'no cause-stable rendering'}
                else:
                    out=Engine(tree,render,meter,Config(reflow=fmt=='yaml',max_calls=CALL_BUDGET)).run();out['applicable']=True
            else:
                out=reduce_concrete(data,fmt,meter,max_calls=CALL_BUDGET,
                    guarded=reducer in ('cst-provenance','hybrid','cause-hybrid'),token_first=reducer!='flat-key')
                out['applicable']=True
            if out.get('applicable'):
                text=out['text'];final=to_bytes(text)
                out['valid']=signature(c.outcomes(final))==target
                out['key_vocabulary']=keys_of(c.outcomes(final))<=original_keys
                out['cause_proxy_preserved']=(d.signature(final,'semantic',True,32)==cause) if cause is not None else None
                out['reduction_ratio_chars']=len(text)/len(to_text(data)) if data else 1.
                out['reduction_ratio_bytes']=len(final)/len(data) if data else 1.
                out['result_b64']=base64.b64encode(final).decode()
                out.pop('data',None);out.pop('tree',None)
                out.pop('byte_origins',None)
            result['reducers'][reducer]=out
        except Exception as e:result['reducers'][reducer]={'applicable':False,'error':type(e).__name__,'reason':str(e)[:300]}
        finally:
            current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            result['reducers'][reducer].update({'wall_seconds':time.perf_counter()-start,'peak_python_bytes':peak,
                  'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'predicate_requests':meter.calls,
                  'unique_oracle_requests':len(meter.cache),'parser_invocations':meter.invocations,'oracle_seconds':meter.seconds,
                  'rss_scope':'process high-water mark; Python allocation peak is per run; external parser memory excluded'})
    c.close();d.close()
    return result

def sensitivity():
    result={}
    for fmt in ['yaml','toml','json']:
        c=DetailedConsumers(fmt);rows=[]
        for path in corpus(fmt):
            data=path.read_bytes();details=c.details(data);sigs={p:c.signature(data,p) for p in ['strict','semantic','relaxed']}
            row={'file':str(path.relative_to(REPO/'data/upstream')),'statuses':[r['status'] for r in details],
                 'error_classes':[r.get('error_class') for r in details],
                 'signatures':sigs,'disagreement':{p:sig is not None and len(set(sig[0]))>1 for p,sig in sigs.items()},
                 'render_stable':{}}
            for policy,sig in sigs.items():
                if sig is None or len(set(sig[0]))<=1:continue
                try:
                    tree,shape=_python_tree(fmt,data);render,style=_render_fn(fmt,shape)
                    row['render_stable'][policy]=c.signature(to_bytes(render(tree,style,80)),policy)==sig
                except Exception:row['render_stable'][policy]=False
            rows.append(row)
        result[fmt]=rows;c.close()
    return result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--sensitivity',action='store_true');parser.add_argument('--limit',type=int);args=parser.parse_args()
    if args.sensitivity:
        data=sensitivity();(OUT/'canonicalization.json').write_text(json.dumps(data,indent=2));print('sensitivity complete',flush=True)
    else:
        old=json.loads((REPO/'benchmarks/differential_study.json').read_text());rows=old['cases'][:args.limit] if args.limit else old['cases']
        results=[]
        checkpoint=OUT/'matched.json'
        for i,row in enumerate(rows):
            path=OUT/('case-v3-'+hashlib.sha256(row['file'].encode()).hexdigest()[:16]+'.json')
            if path.exists():r=json.loads(path.read_text())
            else:
                r=run(row['fmt'],row);path.write_text(json.dumps(r,indent=2,ensure_ascii=True,default=str))
            results.append(r);checkpoint.write_text(json.dumps(results,indent=2,ensure_ascii=True,default=str));print(i+1,len(rows),row['file'],flush=True)

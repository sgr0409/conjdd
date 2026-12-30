"""Detailed parser outcomes; explicit strict/semantic/legacy-relaxed policies.

Canonicalization failures are neither acceptance nor parser rejection. They are
reported separately and excluded from value-disagreement comparisons.
"""
from __future__ import annotations
import base64,datetime,json,math,os,struct,subprocess,time,re
from pathlib import Path
from .differential import _Worker, WORKERS,NODE_BIN,NODE_MODULES_DIR,to_bytes

def wire(v,depth=0):
    if depth>512:raise RecursionError('canonical depth budget')
    if v is None:return ['null']
    if type(v) is bool:return ['bool',v]
    if type(v) is int:return ['integer',str(v)]
    if type(v) is float:return ['float','nan' if math.isnan(v) else ('inf' if v>0 else '-inf') if math.isinf(v) else struct.pack('>d',v).hex()]
    if isinstance(v,str):return ['str',v]
    if isinstance(v,(bytes,bytearray)):return ['bytes',bytes(v).hex()]
    if isinstance(v,(datetime.datetime,datetime.date,datetime.time)):return [type(v).__name__,v.isoformat()]
    if isinstance(v,dict):return ['map',[[wire(k,depth+1),wire(x,depth+1)] for k,x in v.items()]]
    if isinstance(v,(list,tuple)):return ['list',[wire(x,depth+1) for x in v]]
    if isinstance(v,set):return ['map',[[wire(k,depth+1),['null']] for k in v]]
    return ['other',type(v).__name__]

def canonical(v,policy):
    tag=v[0]
    if tag=='map':
        pairs=[(canonical(k,policy),canonical(x,policy)) for k,x in v[1]]
        if policy=='relaxed':pairs=[(str(k[-1]) if len(k)>1 else k[0],x) for k,x in pairs]
        return ('map',tuple(sorted(pairs,key=repr)))
    if tag=='list':return ('list',tuple(canonical(x,policy) for x in v[1]))
    if policy=='strict':return tuple(v)
    if tag in ('integer','float','number'):
        n=int(v[1]) if tag=='integer' else v[1] if v[1] in ('nan','inf','-inf') else struct.unpack('>d',bytes.fromhex(v[1]))[0]
        if isinstance(n,str):return ('numeric',n)
        if isinstance(n,int) or n.is_integer():return ('numeric',str(int(n)))
        return ('numeric',struct.pack('>d',n).hex())
    if tag in ('date','time','datetime','temporal-local'):
        if policy=='relaxed':return ('temporal',)
        s=v[1]
        if tag=='time':
            try:return ('time',datetime.time.fromisoformat(s).isoformat())
            except ValueError:pass
        if tag=='datetime':
            try:
                dt=datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
                if dt.tzinfo is not None:dt=dt.astimezone(datetime.timezone.utc)
                return ('temporal',dt.isoformat())
            except ValueError:pass
        return (tag,s)
    return tuple(v)

class DetailedWorker(_Worker):
    def request(self,fmt,data,timeout=5.):
        start=time.monotonic()
        req=json.dumps({'fmt':fmt,'b64':base64.b64encode(data).decode()})+'\n'
        try:
            self.proc.stdin.write(req.encode());line=self._readline(timeout)
        except (BrokenPipeError,OSError):line=None
        if line is None:
            status='timeout' if self.proc.poll() is None else 'crash'
            self.close();self._start()
            return {'status':status,'error_class':status}
        try:return json.loads(line)
        except (ValueError,RecursionError):return {'status':'protocol-error'}

class DetailedConsumers:
    def __init__(self,fmt):
        self.fmt=fmt;self.invocations=0
        self.ruby=DetailedWorker(['ruby',str(WORKERS/'detailed.rb')])
        self.node=DetailedWorker([str(NODE_BIN),str(WORKERS/'detailed.js')],env=dict(os.environ,NODE_MODULES_DIR=str(NODE_MODULES_DIR)))
        self.cache={}
    def details(self,data):
        if data in self.cache:return self.cache[data]
        import yaml,tomllib
        self.invocations+=3
        try:
            value=list(yaml.safe_load_all(data)) if self.fmt=='yaml' else tomllib.loads(data.decode()) if self.fmt=='toml' else json.loads(data)
            try:py={'status':'accept','value':wire(value)}
            except (RecursionError,MemoryError) as e:py={'status':'canonicalization-limit','error_class':type(e).__name__}
        except Exception as e:
            known=isinstance(e,(yaml.YAMLError,tomllib.TOMLDecodeError,json.JSONDecodeError,UnicodeError,ValueError))
            py={'status':'resource-exhaustion' if isinstance(e,(RecursionError,MemoryError)) else 'reject' if known else 'crash','error_class':type(e).__name__,'error_message':str(e)[:400]}
        results=(py,self.ruby.request(self.fmt,data),self.node.request(self.fmt,data))
        self.cache[data]=results
        return results
    def signature(self,data,policy='semantic',cause=False,path_limit=None,reason_guard=False):
        details=self.details(data)
        if any(x['status'] in ('canonicalization-limit','protocol-error') for x in details):return None
        outcomes=[canonical(x['value'],policy) if x['status']=='accept' else ('status',x['status']) for x in details]
        seen=[];labels=[]
        for o in outcomes:
            if o not in seen:seen.append(o)
            labels.append(seen.index(o))
        sig=(tuple(labels),tuple(x['status'] for x in details))
        if cause:
            errors=tuple(x.get('error_class') if x['status']!='accept' else None for x in details)
            paths=divergent_paths(outcomes,path_limit)
            sig+=(errors,paths)
            if reason_guard:sig+=(tuple(diagnostic_reason(x) if x['status']!='accept' else None for x in details),)
        return sig
    def tree(self,data,index):
        row=self.details(data)[index]
        return decode(row['value']) if row['status']=='accept' else None
    def close(self):
        for w in (self.ruby,self.node):w.close()

def diagnostic_reason(outcome):
    """Stable declared reason with source positions removed, not a failure-site proof."""
    message=str(outcome.get('error_reason') or outcome.get('error_message') or outcome.get('message') or '')
    message=message.split('\n')[0]
    message=re.sub(r'^\(<unknown>\):\s*','',message)
    message=re.sub(r'\s+at line \d+ column \d+.*$','',message)
    message=re.sub(r'\s+\(\d+:\d+\).*$','',message)
    return message.strip()

def divergent_paths(values,limit=None):
    """Types and first differing leaf paths, not an assertion of common cause."""
    def leaves(v,path=()):
        if isinstance(v,tuple) and v:
            if v[0]=='map':
                for key,x in v[1]:yield from leaves(x,path+(repr(key),))
                return
            if v[0]=='list':
                for i,x in enumerate(v[1]):yield from leaves(x,path+(i,))
                return
        yield path, v[0] if isinstance(v,tuple) and v else type(v).__name__,v
    maps=[dict((p,(t,v)) for p,t,v in leaves(x)) for x in values]
    result=[]
    for p in sorted(set().union(*(set(m) for m in maps)),key=repr):
        vs=[m.get(p) for m in maps]
        if any(v!=vs[0] for v in vs[1:]):result.append((p,tuple(v[0] if v else None for v in vs)))
    if limit is not None and limit < 0:raise ValueError('path limit must be nonnegative or None')
    return tuple(result if limit is None else result[:limit])

def decode(v):
    tag=v[0]
    if tag=='map':return {decode(k):decode(x) for k,x in v[1]}
    if tag=='list':return [decode(x) for x in v[1]]
    if tag=='null':return None
    if tag in ('str','bool'):return v[1]
    if tag=='bytes':return bytes.fromhex(v[1])
    if tag=='integer':return int(v[1])
    if tag in ('float','number'):
        if v[1] in ('nan','inf','-inf'):return float(v[1])
        return struct.unpack('>d',bytes.fromhex(v[1]))[0]
    if tag in ('date','datetime','time'):
        return getattr(datetime,tag).fromisoformat(v[1].replace('Z','+00:00'))
    raise ValueError('unsupported accepted value type: '+tag)

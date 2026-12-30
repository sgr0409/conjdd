"""Optional bounded profile grid; stable signatures do not imply equal causes."""
import json,struct,datetime

def expanded_profiles(fmt,shape):
    """Yield (name, renderer) over the same reference representation.

    BOM and YAML-version profiles are explicit observable controls; callers
    should independently check reference-tree equality and their diagnostics.
    """
    def value(tree):
        if shape=='wrapped':
            if not tree:raise ValueError('empty scalar wrapper')
            return tree[0]
        return tree
    if fmt=='json':
        for ascii_ in [True,False]:
            for pretty in [False,True]:
                for bom in [False,True]:
                    def render(tree,a=ascii_,p=pretty,b=bom):
                        text=json.dumps(value(tree),ensure_ascii=a,indent=2 if p else None,separators=None if p else (',',':'))
                        text.encode('utf8')
                        return ('\ufeff' if b else '')+text
                    yield f'json-ascii{ascii_}-pretty{pretty}-bom{bom}',render
    elif fmt=='yaml':
        import yaml
        for flow in [True,False]:
            for version in [None,(1,1),(1,2)]:
                for style in [None,"'",'"','|','>']:
                    for width in [40,80,120,1000000]:
                        def render(tree,f=flow,v=version,s=style,w=width):
                            return yaml.safe_dump_all(tree if shape=='stream' else [value(tree)],sort_keys=False,allow_unicode=True,default_flow_style=f,default_style=s,width=w,version=v)
                        yield f'yaml-flow{flow}-version{version}-style{style}-width{width}',render
    else:
        from .toml_render import render_toml
        yield 'toml-canonical',lambda tree:render_toml(value(tree),'canonical',80)
        yield 'toml-crlf',lambda tree:render_toml(value(tree),'canonical',80).replace('\n','\r\n')

def exact_reference(value,seen=None,depth=0):
 if depth>512:raise ValueError('depth limit')
 if seen is None:seen=set()
 if isinstance(value,(dict,list,tuple,set,frozenset)):
  if id(value) in seen:raise ValueError('shared/cyclic representation has no certified tree bridge')
  seen.add(id(value))
  if isinstance(value,dict):return ('dict',tuple((exact_reference(k,seen,depth+1),exact_reference(v,seen,depth+1)) for k,v in value.items()))
  rows=tuple(exact_reference(x,seen,depth+1) for x in value)
  return (type(value).__name__,tuple(sorted(rows,key=repr)) if isinstance(value,(set,frozenset)) else rows)
 if type(value) is float:return ('float-bits',struct.pack('>d',value).hex())
 if value is None or type(value) in (bool,int,str,bytes):return (type(value).__name__,value)
 if type(value) in (datetime.datetime,datetime.date,datetime.time):return (type(value).__name__,value.isoformat())
 raise ValueError('unsupported reference type')

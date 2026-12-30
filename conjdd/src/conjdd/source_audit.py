"""Source-span audits for deletion traces; independent of key vocabulary.

Only recognized pairs on error-free JSON/YAML CSTs have verified association,
parent and scalar-type measures. No hidden semantic source-identity guarantee
is inferred from a serialized candidate alone.
"""
import json
from .concrete import SpanGuard

def value_type(fmt,data):
    try:
        if fmt=='json':value=json.loads(data)
        elif fmt=='yaml':
            import yaml
            value=yaml.safe_load(data)
        else:return None
        return type(value).__name__
    except Exception:return None

def value_type_at(fmt,data,a,b):
    fragment=data[a:b]
    if fmt=='yaml':
        # A block mapping CST span starts at its first key, after indentation.
        # Restore that column for subsequent lines before standalone decoding.
        column=a-(data.rfind(b'\n',0,a)+1)
        lines=fragment.splitlines(keepends=True)
        if lines and column:
            margin=b' '*column
            fragment=lines[0]+b''.join(line[column:] if line.startswith(margin) else line for line in lines[1:])
    return value_type(fmt,fragment)

def kind(t):return 'map' if t=='dict' else 'list' if t=='list' else 'scalar' if t is not None else None

def valid_deletion_trace(original,data,ids):
    return (len(ids)==len(data) and all(type(i) is int and 0<=i<len(original) for i in ids)
            and all(a<b for a,b in zip(ids,ids[1:]))
            and bytes(original[i] for i in ids)==data)

class SourceAudit(SpanGuard):
    def __init__(self,fmt,data,associations=False,cache_original_types=False):
        super().__init__(fmt,data,associations)
        self.cache_original_types=cache_original_types
        self._original_types={}

    def original_type(self,a,b):
        if not self.cache_original_types:return value_type_at(self.cst.fmt,self.original,a,b)
        if (a,b) not in self._original_types:self._original_types[a,b]=value_type_at(self.cst.fmt,self.original,a,b)
        return self._original_types[a,b]

    def report(self,data,ids):
        if not valid_deletion_trace(self.original,data,ids):
            return {'trace_valid':False,'rows':[],'recognized_pairs':0,
                    'original_cst_error':self.root.has_error,'result_cst_error':None,
                    **{m:{'verified':0,'violations':0,'unknown':1} for m in
                       ['source_occurrence','key_value_association','original_parent','scalar_type']}}

        root=self.cst.parse(data);rows=[]
        def span(a,b):
            source=ids[a:b]
            return (source[0],source[-1]+1) if source and list(source)==list(range(source[0],source[-1]+1)) else None
        for key,value,parent in self.cst.pairs(root):
            origin=span(*key);known=origin in self.key_origins;verified=not self.root.has_error and not root.has_error
            association=hierarchy=type_same=None;oldtype=newtype=None
            if known and verified:
                oldvalue,oldparent=self.key_origins[origin];a,b=oldvalue
                oldtype=self.original_type(a,b);newtype=value_type_at(self.cst.fmt,data,*value)
                association=(all(a<=i<b for i in ids[value[0]:value[1]]) and kind(oldtype)==kind(newtype)) if oldtype is not None and newtype is not None else None
                # Explicit collection delimiters identify their original root,
                # rather than merely some same-kind descendant in its region.
                if association is not None and kind(oldtype) in ('map','list') and self.original[a:a+1] in (b'{',b'['):
                    retained=ids[value[0]:value[1]]
                    association &= bool(retained) and retained[0]==a and retained[-1]==b-1
                hierarchy=oldparent==(span(*parent) if parent else None)
                if oldtype is not None and kind(oldtype)=='scalar':type_same=oldtype==newtype
            rows.append({'original_key_span':origin,'source_occurrence':known,'key_value_association':association,'original_parent':hierarchy,'scalar_type':type_same,'old_type':oldtype,'new_type':newtype})
        result={'trace_valid':True,'rows':rows,'recognized_pairs':len(rows),'original_cst_error':self.root.has_error,'result_cst_error':root.has_error}
        for metric in ['source_occurrence','key_value_association','original_parent','scalar_type']:
            known=[r[metric] for r in rows if r[metric] is not None]
            result[metric]={'verified':len(known),'violations':sum(x is False for x in known),'unknown':sum(r[metric] is None for r in rows)}
        return result

    def strict(self,data,ids):
        report=self.report(data,ids)
        return (report['trace_valid'] and not report['result_cst_error'] and all(not report[m]['violations'] and not report[m]['unknown'] for m in ['source_occurrence','key_value_association','original_parent']) and not report['scalar_type']['violations'])

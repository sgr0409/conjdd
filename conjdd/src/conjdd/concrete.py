"""Concrete-syntax reduction with source-span key provenance.

Tree-sitter is optional. Guarantees concern keys recognized by the selected
CST grammar. Error nodes make semantic association/hierarchy unverified.
"""
from __future__ import annotations
from dataclasses import dataclass
import re,time
from .ddmin import ddmin
from .reduction import Budget

class CST:
    def __init__(self,fmt):
        import tree_sitter
        module=__import__('tree_sitter_'+fmt)
        self.parser=tree_sitter.Parser(tree_sitter.Language(module.language()))
        self.fmt=fmt
    def parse(self,data):return self.parser.parse(data).root_node
    def pairs(self,node):
        out=[]
        def visit(n,parent_key=None):
            pair=n.type in ('pair','block_mapping_pair','flow_pair')
            if pair:
                k=n.child_by_field_name('key');v=n.child_by_field_name('value')
                if k is None and n.named_children:k=n.named_children[0]
                if v is None and len(n.named_children)>1:v=n.named_children[-1]
                if k is not None:
                    key=(k.start_byte,k.end_byte)
                    out.append((key,(v.start_byte,v.end_byte) if v else (k.end_byte,k.end_byte),parent_key))
                    for child in n.named_children:
                        if child.id!=k.id:visit(child,key)
                    return
            for child in n.named_children:visit(child,parent_key)
        visit(node)
        return out

class SpanGuard:
    def __init__(self,fmt,data,associations=False):
        self.cst=CST(fmt);self.original=data;self.root=self.cst.parse(data)
        self.original_pairs=self.cst.pairs(self.root);self.associations=associations
        self.key_origins={(a,b):(v,parent) for (a,b),v,parent in self.original_pairs}
    def audit(self,data,ids):
        root=self.cst.parse(data);pairs=self.cst.pairs(root)
        provenance=True;bindings=True;hierarchy=True
        def original_span(span):
            a,b=span;source=ids[a:b]
            if not source:return (0,0) if span==(0,0) else None
            return (source[0],source[-1]+1) if list(source)==list(range(source[0],source[-1]+1)) else None
        for key,value,parent in pairs:
            original=original_span(key)
            if original not in self.key_origins:provenance=False;bindings=False;hierarchy=False;continue
            (va,vb),old_parent=self.key_origins[original]
            bindings &= all(va<=i<vb for i in ids[value[0]:value[1]])
            hierarchy &= old_parent==(original_span(parent) if parent else None)
        return {'recognized_key_provenance':bool(provenance),'association':bool(bindings) if not self.root.has_error and not root.has_error else None,
                'hierarchy':bool(hierarchy) if not self.root.has_error and not root.has_error else None,
                'original_cst_error':self.root.has_error,'result_cst_error':root.has_error,
                'recognized_keys':len(pairs),'original_keys':len(self.original_pairs)}
    def permits(self,data,ids):
        a=self.audit(data,ids)
        return a['recognized_key_provenance'] and (not self.associations or a['association'] is True)

def chunks(data,fmt):
    """Grammar leaf spans plus gaps preserve comments/quotes/whitespace bytes."""
    root=CST(fmt).parse(data);spans=[]
    def visit(n):
        if not n.children:
            if n.end_byte>n.start_byte:spans.append((n.start_byte,n.end_byte))
        else:
            for child in n.children:visit(child)
    visit(root);out=[];cursor=0
    for a,b in sorted(set(spans)):
        if a<cursor:continue
        if a>cursor:out.append((cursor,a))
        out.append((a,b));cursor=b
    if cursor<len(data):out.append((cursor,len(data)))
    return out

def reduce_concrete(data,fmt,predicate,max_calls=5000,guarded=True,token_first=True,profile=None,origin_constraint=None,pair_first=False,recursive_pairs=False,compact_trace=False,interval_trace=False,max_seconds=None,best_on_budget=False,profile_costs=False):
    from array import array
    sequence=(lambda values:array('I',values)) if compact_trace else list
    if compact_trace and len(data)>=2**32:raise ValueError('compact trace requires fewer than 2**32 input bytes')
    if interval_trace:
        if compact_trace:raise ValueError('choose one trace representation')
        from .interval_trace import IntervalTrace
        sequence=IntervalTrace
    if max_seconds is not None and max_seconds<=0:raise ValueError('max_seconds must be positive')
    original=data;ids=sequence(range(len(data)));guard=SpanGuard(fmt,data)
    calls=0;attempts=0;rejected_fidelity=0;history=[];start=time.perf_counter();capped=False
    best_ids=ids;initialized=False;final_start=None
    costs={'candidate_seconds':0.,'fidelity_seconds':0.,'predicate_seconds':0.,'final_pass_seconds':0.}
    def test(candidate_ids):
        nonlocal calls,rejected_fidelity,attempts,best_ids
        attempts+=1
        if initialized and max_seconds is not None and time.perf_counter()-start>=max_seconds:raise Budget('cooperative wall limit')
        if calls>=max_calls or attempts>max_calls*4:raise Budget('concrete predicate/constraint budget')
        clock=time.perf_counter() if profile_costs else 0.
        candidate=bytes(original[i] for i in candidate_ids)
        if profile_costs:costs['candidate_seconds']+=time.perf_counter()-clock
        clock=time.perf_counter() if profile_costs else 0.
        if guarded and not guard.permits(candidate,candidate_ids):
            rejected_fidelity+=1
            if profile_costs:costs['fidelity_seconds']+=time.perf_counter()-clock
            return False
        if origin_constraint is not None and not origin_constraint(candidate,candidate_ids):
            rejected_fidelity+=1
            if profile_costs:costs['fidelity_seconds']+=time.perf_counter()-clock
            return False
        if profile is not None and not profile(candidate):return False
        if profile_costs:costs['fidelity_seconds']+=time.perf_counter()-clock
        calls+=1;clock=time.perf_counter() if profile_costs else 0.
        yes=bool(predicate(candidate))
        if profile_costs:costs['predicate_seconds']+=time.perf_counter()-clock
        if best_on_budget and yes and len(candidate_ids)<len(best_ids):best_ids=sequence(candidate_ids)
        return yes
    if not test(ids):raise ValueError('starting input not interesting under constraint')
    initialized=True
    try:
        if pair_first and fmt=='json':
            root=guard.root
            obj=root.named_children[0] if root.type=='document' and root.named_children else root
            pairs=[n for n in obj.named_children if n.type=='pair'] if obj.type=='object' else []
            def pair_ids(kept):
                candidate=list(range(obj.start_byte+1));previous=None
                for index in kept:
                    node=pairs[index]
                    if previous is not None:
                        comma=original.find(b',',previous.end_byte,node.start_byte)
                        if comma<0:raise ValueError('missing original pair separator')
                        candidate.append(comma)
                    candidate.extend(range(node.start_byte,node.end_byte));previous=node
                candidate.extend(range(obj.end_byte-1,len(original)))
                return candidate
            if pairs and test(pair_ids(list(range(len(pairs))))):
                kept=ddmin(list(range(len(pairs))),lambda ks:test(pair_ids(ks)))
                ids=sequence(pair_ids(kept))
        if recursive_pairs:
            # Optional producer prepass. Trace checks and the same oracle gate
            # every edit; the final certificate remains single-byte deletion.
            changed=True
            while changed:
                changed=False
                current=bytes(original[i] for i in ids)
                root=guard.cst.parse(current)
                pairs=[]
                def collect(node):
                    if node.type in ('pair','block_mapping_pair','flow_pair'):pairs.append(node)
                    for child in node.named_children:collect(child)
                collect(root)
                for node in pairs:
                    a,b=node.start_byte,node.end_byte
                    alternatives=[]
                    if node.type=='block_mapping_pair':
                        line=current.rfind(b'\n',0,a)+1
                        end=current.find(b'\n',b)
                        if not current[line:a].strip():alternatives.append((line,len(current) if end<0 else end+1))
                    else:
                        siblings=node.parent.children
                        index=next(i for i,n in enumerate(siblings) if n.id==node.id)
                        if index+1<len(siblings) and siblings[index+1].type==',':alternatives.append((a,siblings[index+1].end_byte))
                        if index and siblings[index-1].type==',':alternatives.append((siblings[index-1].start_byte,b))
                        alternatives.append((a,b))
                    for a,b in alternatives:
                        candidate=ids[:a]+ids[b:]
                        if test(candidate):ids=candidate;changed=True;break
                    if changed:break
        if token_first:
            current=bytes(original[i] for i in ids)
            units=[ids[a:b] for a,b in chunks(current,fmt)]
            if len(units)>1:
                kept=ddmin(units,lambda us:test([i for u in us for i in u]))
                ids=sequence(i for u in kept for i in u)
        ids=sequence(ddmin(ids,test))
        # Explicit all-single-byte certificate, including deletion of the last byte.
        final_start=time.perf_counter() if profile_costs else None
        changed=True
        while changed:
            changed=False
            for i in range(len(ids)):
                candidate=ids[:i]+ids[i+1:]
                if test(candidate):ids=candidate;changed=True;break
        certificate=True
    except Budget:
        capped=True;certificate=False
        if best_on_budget:ids=best_ids
    if final_start is not None:costs['final_pass_seconds']=time.perf_counter()-final_start
    result=bytes(original[i] for i in ids)
    return {'data':result,'text':result.decode('utf-8','surrogateescape'),'calls':calls,'seconds':time.perf_counter()-start,
            'capped':capped,'certified':certificate,'chars':len(result.decode('utf-8','surrogateescape')),'bytes':len(result),
            'cooperative_wall_limit_seconds':max_seconds,'profile_costs':costs if profile_costs else None,
            'constraint_attempts':attempts,'fidelity_rejections':rejected_fidelity,'cst':guard.audit(result,ids),'byte_origins':ids}

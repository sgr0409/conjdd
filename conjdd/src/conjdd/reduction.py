"""Auditable reduction with node provenance and an explicit local neighborhood.

The legacy minimizer remains available for reproducing the original experiments.
This module never claims semantic or root-cause preservation from node provenance.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import copy
import math
import time
from typing import Any, Callable
from .ddmin import ddmin, naive_1_minimize, exhaustive_1_minimize
from .minimize import _seed_reflow
from .profiles import exact_reference

@dataclass(frozen=True)
class Edge:
    uid: int
    key: Any
    child: 'Node'

@dataclass(frozen=True)
class Node:
    uid: int
    kind: str
    value: Any = None
    edges: tuple[Edge, ...] = ()
    items: tuple['Node', ...] = ()

class Origins:
    def __init__(self, tree):
        self.nodes, self.edges, self.parents, self.paths = {}, {}, {}, {}
        self._next = 0
        self.root = self._build(tree, None, ())

    def _id(self):
        value = self._next; self._next += 1; return value

    def _build(self, value, parent, path):
        uid = self._id(); self.parents[uid] = parent; self.paths[uid] = path
        if isinstance(value, dict):
            edges=[]
            for key, child in value.items():
                eid=self._id(); child=self._build(child,uid,path+(key,))
                edge=Edge(eid,key,child);self.edges[eid]=(copy.deepcopy(key),child.uid,uid);edges.append(edge)
            node=Node(uid,'map',edges=tuple(edges))
        elif isinstance(value,list):
            node=Node(uid,'list',items=tuple(self._build(c,uid,path+(i,)) for i,c in enumerate(value)))
        else:node=Node(uid,'scalar',copy.deepcopy(value))
        self.nodes[uid]=node
        return node

    def audit(self, root):
        nodes_seen=set();edges_seen=set();relations=True;types=True;bindings=True
        for node,parent,path in walk(root):
            if node.uid in nodes_seen or node.uid not in self.nodes: return {'node_provenance':False}
            nodes_seen.add(node.uid)
            original=self.nodes[node.uid]
            types &= node.kind==original.kind and (node.kind!='scalar' or type(node.value) is type(original.value))
            relations &= self.parents[node.uid]==parent
            for edge in node.edges:
                if edge.uid in edges_seen or edge.uid not in self.edges:return {'node_provenance':False}
                edges_seen.add(edge.uid)
                key,child,_=self.edges[edge.uid]
                try:same_key=type(key) is type(edge.key) and exact_reference(key)==exact_reference(edge.key)
                except ValueError:same_key=False
                bindings &= same_key and child==edge.child.uid
        return {'node_provenance':True,'key_value_binding':bindings,'scalar_type':types,
                'original_parent':relations,'retained_nodes':len(nodes_seen),'retained_edges':len(edges_seen),
                'source_paths':{str(uid):list(self.paths[uid]) for uid in sorted(nodes_seen)}}

def unwrap(node):
    if node.kind=='map':return {e.key:unwrap(e.child) for e in node.edges}
    if node.kind=='list':return [unwrap(c) for c in node.items]
    return node.value

def walk(node,parent=None,path=()):
    yield node,parent,path
    for e in node.edges:yield from walk(e.child,node.uid,path+(e.key,))
    for i,c in enumerate(node.items):yield from walk(c,node.uid,path+(i,))

def update(root, uid, replacement):
    if root.uid==uid:return replacement
    if root.kind=='map':return replace(root,edges=tuple(replace(e,child=update(e.child,uid,replacement)) for e in root.edges))
    if root.kind=='list':return replace(root,items=tuple(update(c,uid,replacement) for c in root.items))
    return root

def measures(node):
    rows=list(walk(node))
    return (len(rows)+sum(len(n.edges) for n,_,_ in rows),
            sum(len(repr(n.value)) for n,_,_ in rows if n.kind=='scalar'),
            sum(len(path) for _,_,path in rows))

@dataclass(frozen=True)
class Config:
    hoist: bool = True
    reflow: bool = True
    post_window: int = 4
    scalars: bool = True
    numbers: bool = True
    strategy: str = 'ddmin'
    hierarchical: bool = False
    max_calls: int = 20000
    stream_structural: bool = False

    def __post_init__(self):
        if self.max_calls < 1 or self.post_window < 0:
            raise ValueError('positive call budget and nonnegative window required')
        if self.strategy not in ('ddmin','naive','probability'):
            raise ValueError('unknown shrinking strategy')

class Budget(RuntimeError):pass

class Engine:
    """Counts actual predicate requests and rendering overhead without caching.

    Pass a deterministic predicate. Budget exhaustion produces a valid best
    result with certified=False; it is never silently called a local minimum.
    """
    def __init__(self, tree, render, predicate, config=Config()):
        self.origins=Origins(tree);self.root=self.origins.root
        self.render_fn=render;self.predicate=predicate;self.config=config
        self.calls=0;self.renderer_seconds=0.;self.render_calls=0
        self.events=[];self.component_calls={};self.phase='initial';self.seeded=set()
        self.initial_text=self.render(self.root)
        if not self.test(self.root):raise ValueError('starting rendering is not interesting')

    def render(self,node):
        start=time.perf_counter()
        try:return self.render_fn(unwrap(node))
        finally:self.renderer_seconds+=time.perf_counter()-start;self.render_calls+=1

    def test(self,node):
        if self.calls>=self.config.max_calls:raise Budget('predicate budget')
        self.calls+=1;self.component_calls[self.phase]=self.component_calls.get(self.phase,0)+1
        try:text=self.render(node)
        except (ValueError,TypeError,OverflowError):return False
        return bool(self.predicate(text,unwrap(node)))

    def accept(self,node,operation,uid):
        if node==self.root:return False
        self.events.append({'operation':operation,'uid':uid,'source_path':self.origins.paths.get(uid),
                            'before':measures(self.root),'after':measures(node)})
        self.root=node;return True

    def structural(self):
        for n,_,_ in walk(self.root):
            if n.kind=='map':
                for e in n.edges:
                    yield 'drop',n.uid,update(self.root,n.uid,replace(n,edges=tuple(x for x in n.edges if x.uid!=e.uid)))
                if self.config.hoist:
                    for e in n.edges:
                        if e.child.kind!='map':continue
                        others={x.key for x in n.edges if x.uid!=e.uid}
                        if others & {x.key for x in e.child.edges}:continue
                        merged=tuple(x for x in n.edges if x.uid!=e.uid)+e.child.edges
                        yield 'hoist',e.child.uid,update(self.root,n.uid,replace(n,edges=merged))
            if n.kind=='list':
                for i in range(len(n.items)):
                    yield 'list-delete',n.uid,update(self.root,n.uid,replace(n,items=n.items[:i]+n.items[i+1:]))

    def neighbors(self):
        yield from self.structural()
        if not self.config.scalars:return
        for n,_,_ in walk(self.root):
            if n.kind!='scalar':continue
            if isinstance(n.value,str):
                for size in range(1,min(max(self.config.post_window,1),len(n.value))+1):
                    for start in range(len(n.value)-size+1):
                        value=n.value[:start]+n.value[start+size:]
                        yield 'string-window',n.uid,update(self.root,n.uid,replace(n,value=value))
                stripped=n.value.rstrip()
                if stripped!=n.value:yield 'strip',n.uid,update(self.root,n.uid,replace(n,value=stripped))
            elif self.config.numbers and type(n.value) in (int,float):
                text=repr(n.value)
                for size in range(1,min(max(self.config.post_window,1),len(text))+1):
                    for start in range(len(text)-size+1):
                        try:value=type(n.value)(text[:start]+text[start+size:])
                        except (ValueError,OverflowError):continue
                        if len(repr(value))>=len(text):continue
                        yield 'number-window',n.uid,update(self.root,n.uid,replace(n,value=value))

    def shrink_sequence(self,seq,test):
        if not seq:return seq
        if self.config.strategy=='naive':return naive_1_minimize(seq,test)
        if self.config.strategy=='probability':
            from .probabilistic import probability_shrink
            return probability_shrink(seq,test)
        return ddmin(seq,test)

    def hierarchical_pass(self):
        """HDD level-wise chunk deletion, using original edge/item identities."""
        levels={}
        for n,_,path in walk(self.root):
            units=[('edge',e.uid) for e in n.edges]+[('item',c.uid) for c in n.items]
            levels.setdefault(len(path),[]).extend(units)
        for depth,units in sorted(levels.items()):
            if not units:continue
            original=self.root;allowed=set(units)
            def candidate(kept):
                removed=allowed-set(kept)
                def prune(n):
                    return replace(n,edges=tuple(replace(e,child=prune(e.child)) for e in n.edges if ('edge',e.uid) not in removed),items=tuple(prune(c) for c in n.items if ('item',c.uid) not in removed))
                return prune(original)
            self.phase='hdd-level'
            kept=ddmin(units,lambda xs:self.test(candidate(xs)))
            if len(kept)<len(units):
                self.accept(candidate(kept),'hdd-level',self.root.uid)
                return True
        return False

    def _search(self):
        while True:
            improved=False
            if self.config.hierarchical and self.hierarchical_pass():continue
            self.phase='structural'
            # HDD-matched schedule differs only in ordering, with same renderer and edits.
            candidates=self.structural() if self.config.stream_structural else list(self.structural())
            if self.config.hierarchical:
                candidates=sorted(candidates,key=lambda row:len(self.origins.paths.get(row[1],())))
            for operation,uid,candidate in candidates:
                if self.test(candidate):self.accept(candidate,operation,uid);improved=True;break
            if improved:continue
            # Chunk deletion of arbitrary list subsets, keeping each item's identity.
            for n,_,_ in list(walk(self.root)):
                if n.kind!='list' or len(n.items)<2:continue
                self.phase='list-subset'
                kept=self.shrink_sequence(n.items,lambda xs:self.test(update(self.root,n.uid,replace(n,items=tuple(xs)))))
                if len(kept)<len(n.items):self.accept(update(self.root,n.uid,replace(n,items=tuple(kept))),'list-subset',n.uid);improved=True;break
            if improved:continue
            for n,_,_ in list(walk(self.root)):
                if n.kind!='scalar' or not self.config.scalars:continue
                value=n.value
                if isinstance(value,str):
                    self.phase='reflow'
                    if self.config.reflow and n.uid not in self.seeded:
                        self.seeded.add(n.uid) # finite resource, even when rejected
                        seeded=_seed_reflow(value,80) if '\n' not in value else value
                        if seeded!=value and self.test(update(self.root,n.uid,replace(n,value=seeded))):
                            self.accept(update(self.root,n.uid,replace(n,value=seeded)),'reflow',n.uid);improved=True;break
                    self.phase='scalar'
                    shrunk=self.shrink_sequence(value,lambda s:self.test(update(self.root,n.uid,replace(n,value=s))))
                    if len(shrunk)<len(value):self.accept(update(self.root,n.uid,replace(n,value=shrunk)),'scalar',n.uid);improved=True;break
                elif self.config.numbers and type(value) in (int,float):
                    self.phase='numeric';kind=type(value);original=repr(value)
                    def numeric(chars):
                        try:v=kind(''.join(chars))
                        except (ValueError,OverflowError):return False
                        if repr(v)==original:return True
                        return len(repr(v))<len(original) and self.test(update(self.root,n.uid,replace(n,value=v)))
                    chars=self.shrink_sequence(list(original),numeric)
                    try:shrunk=kind(''.join(chars))
                    except (ValueError,OverflowError):continue
                    if len(repr(shrunk))<len(original):self.accept(update(self.root,n.uid,replace(n,value=shrunk)),'numeric',n.uid);improved=True;break
            if improved:continue
            if self.config.post_window:
                self.phase='verify-neighborhood'
                for operation,uid,candidate in self.neighbors():
                    if self.test(candidate):self.accept(candidate,operation,uid);improved=True;break
            if not improved:return

    def run(self):
        start=time.perf_counter();certified=False;capped=False
        try:
            self._search()
            # Independent exhaustive pass over the declared final neighborhood.
            self.phase='certificate'
            if self.config.post_window:
                certified=all(not self.test(candidate) for _,_,candidate in self.neighbors())
        except Budget:capped=True
        text=self.render(self.root)
        audit=self.origins.audit(self.root)
        return {'text':text,'tree':unwrap(self.root),'calls':self.calls,'seconds':time.perf_counter()-start,
                'renderer_seconds':self.renderer_seconds,'render_calls':self.render_calls,
                'component_calls':self.component_calls,'events':self.events,'provenance':audit,
                'certified':certified,'capped':capped,'nodes':measures(self.root)[0],
                'chars':len(text),'bytes':len(text.encode('utf-8','surrogatepass')),
                'initial_chars':len(self.initial_text),'config':self.config.__dict__}

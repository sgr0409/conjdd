"""Immutable run-length encoding of monotonically increasing byte origins.
This optimizes sparse deletion traces, not CST/cache/consumer memory.
"""
from bisect import bisect_right
from collections.abc import Sequence

class IntervalTrace(Sequence):
    def __init__(self,values=()):
        if isinstance(values,IntervalTrace):self.runs=values.runs;self.ends=values.ends;return
        if isinstance(values,range) and values.step==1:
            self.runs=((values.start,values.stop),) if len(values) else ();self.ends=(len(values),) if len(values) else ();return
        runs=[]
        for i in values:
            if runs and runs[-1][1]==i:runs[-1]=(runs[-1][0],i+1)
            else:runs.append((i,i+1))
        self.runs=tuple(runs);n=0;ends=[]
        for a,b in runs:n+=b-a;ends.append(n)
        self.ends=tuple(ends)
    def __len__(self):return self.ends[-1] if self.ends else 0
    def __iter__(self):
        for a,b in self.runs:yield from range(a,b)
    def __getitem__(self,key):
        if isinstance(key,slice):
            start,stop,step=key.indices(len(self))
            if step!=1:return IntervalTrace(self[i] for i in range(start,stop,step))
            runs=[];cursor=0
            for a,b in self.runs:
                end=cursor+b-a;lo=max(start,cursor);hi=min(stop,end)
                if lo<hi:runs.append((a+lo-cursor,a+hi-cursor))
                cursor=end
                if cursor>=stop:break
            result=object.__new__(IntervalTrace);result.runs=tuple(runs);s=0;ends=[]
            for a,b in runs:s+=b-a;ends.append(s)
            result.ends=tuple(ends);return result
        if key<0:key+=len(self)
        if key<0 or key>=len(self):raise IndexError(key)
        j=bisect_right(self.ends,key);previous=self.ends[j-1] if j else 0
        return self.runs[j][0]+key-previous
    def __add__(self,other):
        from itertools import chain
        # Intervals share immutable integer endpoints; no original bytes copied.
        result=object.__new__(IntervalTrace);runs=[]
        for a,b in chain(self.runs,other.runs if isinstance(other,IntervalTrace) else IntervalTrace(other).runs):
            if runs and runs[-1][1]==a:runs[-1]=(runs[-1][0],b)
            else:runs.append((a,b))
        result.runs=tuple(runs);n=0;ends=[]
        for a,b in runs:n+=b-a;ends.append(n)
        result.ends=tuple(ends);return result

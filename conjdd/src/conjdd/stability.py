"""Opt-in repeated observation without a false deterministic certificate.

Finite repetitions cannot prove determinism. Detected changes, timeouts and
resource failures abort; undetected instability remains possible. The caller
must disable upstream caches and supply all relevant external context.
"""
class UnstableOracle(RuntimeError):
    pass

class RepeatedPredicate:
    def __init__(self,predicate,repeats=3,context=lambda:None):
        if repeats<2:raise ValueError('at least two observations are required')
        self.predicate=predicate;self.repeats=repeats;self.context=context
        self.original_context=context();self.observations={};self.invocations=0
    def __call__(self,data):
        values=[]
        for _ in range(self.repeats):
            if self.context()!=self.original_context:raise UnstableOracle('external context changed')
            try:
                self.invocations+=1;value=self.predicate(data)
            except (TimeoutError,MemoryError) as error:raise UnstableOracle('transient consumer failure') from error
            if type(value) is not bool:raise TypeError('predicate must return a Boolean observation')
            values.append(value)
        if len(set(values))!=1:raise UnstableOracle('observations differ within a repeated request')
        if data in self.observations and self.observations[data]!=values[0]:raise UnstableOracle('observation changed on revisit')
        self.observations[data]=values[0]
        return values[0]

def reduce_repeated(data,fmt,predicate,*,repeats=3,context=lambda:None,**options):
    from .concrete import reduce_concrete
    checked=RepeatedPredicate(predicate,repeats,context)
    result=reduce_concrete(data,fmt,checked,**options)
    result['sampled_neighborhood_complete']=result['certified']
    result['certified']=False
    result['certificate_scope']='no deterministic certificate; repeated observations only'
    result['consumer_invocations']=checked.invocations
    result['stability_repeats']=repeats
    return result

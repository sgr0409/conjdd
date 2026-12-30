"""Independent probability-guided shrinker using ProbDD's expected-gain model.

Wang et al., ESEC/FSE 2021, DOI 10.1145/3468264.3468625. This is a small
reimplementation of the mathematical model, not the authors' tool. A final
neighborhood verification in Engine supplies the claimed local certificate.
"""
from math import prod

def probability_shrink(sequence,test):
    result=list(sequence);probabilities=[0.1]*len(result)
    while result and any(p<1.-1e-9 for p in probabilities):
        order=sorted(range(len(result)),key=lambda i:(probabilities[i],i))
        choices=[];survival=1.
        for k,i in enumerate(order,1):
            survival*=1.-probabilities[i]
            choices.append(k*survival)
        k=max(range(len(choices)),key=lambda i:choices[i])+1
        if choices[k-1]<=0:break
        selected=set(order[:k]);candidate=[x for i,x in enumerate(result) if i not in selected]
        if test(candidate):
            result=candidate;probabilities=[p for i,p in enumerate(probabilities) if i not in selected]
        else:
            denominator=1.-prod(1.-probabilities[i] for i in selected)
            for i in selected:probabilities[i]=min(1.,probabilities[i]/max(denominator,1e-15))
    return ''.join(result) if isinstance(sequence,str) else tuple(result) if isinstance(sequence,tuple) else result

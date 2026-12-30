"""Small standard-library provenance-enabled complement ddmin control.
Only original-offset deletion and the supplied callback are supported.
No CST, reference identities or certified output claims are implemented here.
"""
from math import ceil

def reduce_minimal(original,predicate,fidelity,max_calls=1000):
    ids=list(range(len(original)));calls=0;attempts=0;best=ids[:];capped=False
    def test(candidate):
        nonlocal calls,attempts,best
        attempts+=1
        if calls>=max_calls or attempts>4*max_calls:raise RuntimeError('budget')
        raw=bytes(original[i] for i in candidate)
        if not fidelity(raw,candidate):return False
        calls+=1;yes=predicate(raw)
        if yes:best=candidate[:]
        return yes
    if not test(ids):raise ValueError('original not admissible')
    try:
        n=2
        while len(ids)>1:
            width=ceil(len(ids)/n);changed=False
            for a in range(0,len(ids),width):
                candidate=ids[:a]+ids[a+width:]
                if test(candidate):ids=candidate;n=max(2,n-1);changed=True;break
            if not changed:
                if n>=len(ids):break
                n=min(len(ids),2*n)
        changed=True
        while changed:
            changed=False
            for j in range(len(ids)):
                candidate=ids[:j]+ids[j+1:]
                if test(candidate):ids=candidate;changed=True;break
    except RuntimeError as error:
        if str(error)!='budget':raise
        capped=True
    return {'data':bytes(original[i] for i in ids),'byte_origins':ids,'calls':calls,'constraint_attempts':attempts,'capped':capped,'certified':False}

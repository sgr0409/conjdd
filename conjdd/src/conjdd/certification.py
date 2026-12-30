"""Independent byte-neighborhood replay; no search or CST traversal is reused.

Soundness is conditional on the supplied deterministic predicate/fidelity and
fixed context. This does not verify the consumer or a global optimum.
"""
from hashlib import sha256

def replay_byte_neighborhood(original, data, origins, predicate, fidelity=lambda data, ids: True, limit=None):
    ids=tuple(origins)
    valid=(len(ids)==len(data) and all(type(i) is int and 0<=i<len(original) for i in ids)
           and all(ids[i]<ids[i+1] for i in range(len(ids)-1)))
    valid=valid and bytes(original[i] for i in ids)==data
    report={'state_valid':bool(valid),'tested':0,'improving_neighbors':[], 'complete':False,'irreducible':False,
            'output_sha256':sha256(data).hexdigest(),'trace':list(ids),'neighborhood':'every single original-offset deletion'}
    if not valid:return report
    if not fidelity(data,ids) or not predicate(data):return report
    for j in range(len(ids)):
        if limit is not None and report['tested']>=limit:return report
        candidate_ids=ids[:j]+ids[j+1:]
        candidate=bytes(original[k] for k in candidate_ids)
        report['tested']+=1
        if fidelity(candidate,candidate_ids) and predicate(candidate):report['improving_neighbors'].append(j)
    report['complete']=True
    report['irreducible']=not report['improving_neighbors']
    return report

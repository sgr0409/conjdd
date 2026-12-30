"""Conservative requirement-driven preflight, not a learned optimizer.

Selection rejects unsupported requested contracts rather than weakening them.
A positive recommendation still needs candidate-level checks during reduction.
"""
from .source_audit import SourceAudit

def select_configuration(raw,fmt,requirement,*,witness=None,max_bytes=1048576):
    if requirement not in ('signature','source-interval','association','typed-reference'):
        raise ValueError('unknown fidelity requirement')
    decision={'requirement':requirement,'configuration':None,'abstention':None,'discovery_required':False}
    if len(raw)>max_bytes:decision['abstention']='preflight byte limit';return decision
    if fmt not in ('json','yaml','toml'):decision['abstention']='unsupported format';return decision
    if requirement=='signature':decision['configuration']='CST-K';return decision
    if requirement=='source-interval':
        if witness is None or not 0<=witness[0]<witness[1]<=len(raw):decision['abstention']='missing or invalid original witness'
        else:decision['configuration']='Source-interval'
        return decision
    if requirement=='association':
        if fmt not in ('json','yaml'):decision['abstention']='no supported source association audit';return decision
        audit=SourceAudit(fmt,raw)
        report=audit.report(raw,list(range(len(raw))))
        if not audit.original_pairs or not audit.strict(raw,list(range(len(raw)))):
            decision['abstention']='error, empty or unmeasurable source structure';return decision
        decision['configuration']='Strict-source';return decision
    if fmt!='json':decision['abstention']='anchored typed bridge supports JSON only';return decision
    from .anchored_json import AnchoredJSON
    try:AnchoredJSON(raw)
    except (ValueError,TypeError,UnicodeError) as error:decision['abstention']='unsupported typed bridge: '+str(error);return decision
    decision['configuration']='Anchored-tree';return decision

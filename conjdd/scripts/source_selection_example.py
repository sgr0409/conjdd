"""Runnable trace-aware source-selection API example from the manuscript."""
import json
from conjdd.concrete import reduce_concrete
from conjdd.source_audit import SourceAudit

original = b'{"k":"BUG","k":"BUG"}'
audit = SourceAudit('json', original)
wanted = audit.original_pairs[1][0]

def fidelity(raw, origins):
    rows = audit.report(raw, origins)['rows']
    return (audit.strict(raw, origins) and
            any(r['original_key_span'] == wanted for r in rows))

def interesting(raw):
    try:
        return json.loads(raw).get('k') == 'BUG'
    except (ValueError, AttributeError):
        return False

result = reduce_concrete(original, 'json', interesting,
                         origin_constraint=fidelity,
                         recursive_pairs=True)
assert result['data'] == b'{"k":"BUG"}'
assert fidelity(result['data'], result['byte_origins'])
assert result['certified']
if __name__ == '__main__':
    print(result['text'])

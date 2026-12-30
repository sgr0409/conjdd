"""Export complete, actually replayed starting/reduced headline scenarios."""
from pathlib import Path
import sys,json,datetime,copy
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'benchmarks'),str(REPO/'tests'),str(REPO.parent/'okf-bench/src')]
from conjdd.minimize import minimize
from conjdd.render import render_frontmatter
from conjdd.toml_render import render_toml
from conjdd.js_minimize import minimize_schema_instance
from efficiency_distribution import _load
from okf_bench.kev_portability import frontmatter
import representational_ablation as ra
import test_transport_mismatch as transport
import test_decision_mismatch as decision
import test_js_minimize as js1
import test_js_list_simplify as js2
import test_toml_minimize as toml
out=REPO/'benchmarks/revision/headline-inputs';out.mkdir(exist_ok=True)
records,snap=_load();by={r['cveID']:r for r in records};rows=[]
def emit(name,original,reduced,kind,calls,valid):
 assert valid,name
 (out/(name+'-original.txt')).write_text(original);(out/(name+'-reduced.txt')).write_text(reduced);(out/(name+'-classification.txt')).write_text(kind+'\n')
 rows.append({'name':name,'classification':kind,'oracle_verified':valid,'calls':calls,'original_chars':len(original),'reduced_chars':len(reduced)})
c=ra.okf_context();r=minimize(c['tree'],'single_quoted',80,c['oracle']);text=r.rendered('single_quoted',80)
emit('okf-rejection',c['text'],text,'Validator defect',r.oracle_calls,c['oracle'].triggers(text,tree=r.tree))
tree=frontmatter(by['CVE-2024-44309'],snap);tree['x_cisa_kev']['notes']='121752,';oracle=transport._build_transport_mismatch_oracle();r=minimize(tree,'plain',80,oracle);text=r.rendered('plain',80)
emit('okf-transport',render_frontmatter(tree,'plain',80),text,'Scalar-resolution interoperability discrepancy',r.oracle_calls,oracle.triggers(text,tree=r.tree))
tree=frontmatter(by['CVE-2024-44309'],snap);due=datetime.date.fromisoformat(tree['x_cisa_kev']['dueDate']);oracle=decision._build_decision_mismatch_oracle(due-datetime.timedelta(days=1),due);r=minimize(tree,'plain',80,oracle);text=r.rendered('plain',80)
emit('contextual-decision',render_frontmatter(tree,'plain',80),text,'Expected contextual decision instability; not a software defect',r.oracle_calls,oracle.triggers(text,tree=r.tree))
for name,module,kind in [('jsonschema-const',js1,'Confirmed const implementation bug in pinned release'),('jsonschema-draft',js2,'Draft selection/API error-handling scenario; not an unambiguous schema-specification violation')]:
 oracle=module._build_oracle();r=minimize_schema_instance(module._REALISTIC_SCHEMA,module._REALISTIC_INSTANCE,oracle)
 emit(name,json.dumps({'schema':module._REALISTIC_SCHEMA,'instance':module._REALISTIC_INSTANCE},indent=2),json.dumps({'schema':r.schema,'instance':r.instance},indent=2),kind,r.oracle_calls,oracle.triggers(r.schema,r.instance))
oracle=toml._build_oracle();r=minimize(toml._REALISTIC_TREE,'canonical',80,oracle,render_fn=render_toml);text=r.rendered('canonical',80)
emit('toml-range',render_toml(toml._REALISTIC_TREE,'canonical',80),text,'Documented integer-range implementation/configuration limitation',r.oracle_calls,oracle.triggers(text,tree=r.tree))
(out/'manifest.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))

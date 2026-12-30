"""Official Picireny 21.8 HDD* over a lossless Tree-sitter CST adapter.
This measures the published implementation, not its ANTLR front end.
"""
import sys,json,time,base64,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'benchmarks')]
import picire
from picireny.hdd import hddmin
from picireny.hdd_tree import HDDRule,HDDToken
from conjdd.concrete import CST
from revision_study import Consumers,signature,keys_of,Meter,to_bytes
P=R/'benchmarks/revision';rows=json.loads((P/'matched.json').read_text());result=[]
for row in rows:
 cp=P/('picireny-'+hashlib.sha256(row['file'].encode()).hexdigest()[:16]+'.json')
 if cp.exists():result.append(json.loads(cp.read_text()));continue
 data=base64.b64decode(row['original_b64']);c=Consumers(row['fmt']);meter=Meter(c,signature(c.outcomes(data)),keys_of(c.outcomes(data)));start=time.perf_counter()
 def adapt(node):
  if not node.children:return HDDToken(node.type,data[node.start_byte:node.end_byte].decode('latin1'),replace='')
  root=HDDRule(node.type,replace='');cursor=node.start_byte
  for child in node.children:
   if child.start_byte>cursor:root.add_child(HDDToken('gap',data[cursor:child.start_byte].decode('latin1'),replace=''))
   root.add_child(adapt(child));cursor=child.end_byte
  if cursor<node.end_byte:root.add_child(HDDToken('gap',data[cursor:node.end_byte].decode('latin1'),replace=''))
  return root
 class Tester:
  def __init__(self,test_builder):self.builder=test_builder
  def __call__(self,config,config_id):
   if meter.calls>=1000:raise RuntimeError('call budget')
   return picire.Outcome.FAIL if meter(self.builder(config).encode('latin1')) else picire.Outcome.PASS
 out={'file':row['file'],'fmt':row['fmt'],'version':'21.8','front_end':'Tree-sitter lossless CST','call_budget':1000}
 try:
  node=CST(row['fmt']).parse(data);tree=HDDRule('input',replace='')
  if node.start_byte:tree.add_child(HDDToken('prefix',data[:node.start_byte].decode('latin1'),replace=''))
  tree.add_child(adapt(node))
  if node.end_byte<len(data):tree.add_child(HDDToken('suffix',data[node.end_byte:].decode('latin1'),replace=''))
  assert tree.unparse(with_whitespace=False).encode('latin1')==data
  hddmin(tree,reduce_class=picire.DD,reduce_config={},tester_class=Tester,tester_config={},unparse_with_whitespace=False)
  final=tree.unparse(with_whitespace=False).encode('latin1');out.update(valid=meter(final),bytes=len(final),text=final.decode('utf-8','surrogateescape'),key_vocabulary=keys_of(c.outcomes(final))<=keys_of(c.outcomes(data)),completed=True)
 except Exception as e:out.update(error=type(e).__name__,message=str(e),completed=False)
 out.update(calls=meter.calls,parser_invocations=meter.invocations,wall_seconds=time.perf_counter()-start);c.close();cp.write_text(json.dumps(out,indent=2));result.append(out);print(len(result),flush=True)
(P/'picireny.json').write_text(json.dumps(result,indent=2))

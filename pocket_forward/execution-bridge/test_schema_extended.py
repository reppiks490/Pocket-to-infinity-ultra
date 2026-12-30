import unittest
from mcp_dispatch import validate_json,ApprovedMCPAdapter,Grant
from pocket_executor import Refused,Executor,digest
class ExtendedSchema(unittest.TestCase):
 def test_local_refs_union(self):
  schema={"type":"object","properties":{"value":{"$ref":"#/$defs/item"}},"required":["value"],"additionalProperties":False,"$defs":{"item":{"anyOf":[{"type":"integer","minimum":2},{"type":"string","minLength":2}]}}}
  for v in (2,"ok"):self.assertEqual(validate_json({"value":v},schema),{"value":v})
  for v in (1,True,"x",None):
   with self.assertRaises(Refused):validate_json({"value":v},schema)
 def test_one_of(self):
  s={"oneOf":[{"type":"number"},{"type":"integer"}]}
  self.assertEqual(validate_json(1.2,s),1.2)
  with self.assertRaises(Refused):validate_json(1,s)
 def test_nullable_type_array(self):
  s={"type":["string","null"],"minLength":2}
  self.assertIsNone(validate_json(None,s));self.assertEqual(validate_json("ab",s),"ab")
  with self.assertRaises(Refused):validate_json("a",s)
 def test_typed_additional(self):
  s={"type":"object","additionalProperties":{"type":"integer"},"maxProperties":2}
  self.assertEqual(validate_json({"a":1},s),{"a":1})
  for x in ({"a":"1"},{"a":1,"b":2,"c":3}):
   with self.assertRaises(Refused):validate_json(x,s)
 def test_exclusive_unique_tuple(self):
  s={"type":"array","prefixItems":[{"type":"number","exclusiveMinimum":0},{"type":"string"}],"items":False,"minItems":2,"uniqueItems":True}
  self.assertEqual(validate_json([1,"x"],s),[1,"x"])
  for x in ([0,"x"],[1,"x","y"],[1,1]):
   with self.assertRaises(Refused):validate_json(x,s)
 def test_all_of(self):
  s={"allOf":[{"type":"number","minimum":0},{"type":"number","maximum":2}]}
  self.assertEqual(validate_json(1,s),1)
  with self.assertRaises(Refused):validate_json(3,s)
 def test_never_ignore_unimplemented_branch(self):
  s={"anyOf":[{"type":"integer"},{"$ref":"https://untrusted/schema"}]}
  with self.assertRaises(Refused):validate_json(1,s)
 def test_recursive_ref_rejected(self):
  s={"$ref":"#/$defs/a","$defs":{"a":{"$ref":"#/$defs/a"}}}
  with self.assertRaises(Refused):validate_json(1,s)
 def test_real_binding_composed_schema(self):
  s={"type":"object","properties":{"value":{"type":["integer","null"]}},"required":["value"],"additionalProperties":False}
  live=[{"name":"get","inputSchema":s}];calls=[]
  a=ApprovedMCPAdapter("mock",lambda:live,lambda n,a:calls.append(a) or {"structuredContent":a})
  e=Executor(approved_bindings=a.bind([Grant("mock.get","mock","get",digest(s),True)]))
  self.assertEqual(e.run("mock.get",{"value":None},"execute")["status"],"EXECUTED")
  self.assertEqual(e.run("mock.get",{"value":"x"},"execute")["status"],"REFUSED");self.assertEqual(calls,[{"value":None}])
class RuntimePower(unittest.TestCase):
 def test_large_chain_128(self):
  from workflow import run_workflow
  steps=[{"id":"s"+str(i),"route":"math.sha256","arguments":{"text":{"$ref":"s"+str(i-1),"path":"/sha256"} if i else "start"}} for i in range(128)]
  result=run_workflow(Executor(),steps,"execute");self.assertEqual(result["status"],"WORKFLOW_EXECUTED");self.assertEqual(len(result["steps"]),128)
 def test_provider_partial_start(self):
  from runtime_config import Runtime
  from pocket_executor import ProviderError
  from mcp_http import MCPClient
  from pathlib import Path
  import sys
  class Broken:
   def post(self,*a):raise ProviderError("provider unavailable")
   def close(self):pass
  from mcp_stdio_client import StdioTransport
  root=str(Path(__file__).resolve().parent)
  schema={"type":"object","properties":{"value":{"$ref":"#/$defs/input"}},"required":["value"],"additionalProperties":False,"$defs":{"input":{"anyOf":[{"type":"integer","minimum":1},{"type":"string","minLength":1}]}}}
  providers=[{"id":"broken","transport":"stdio","argv":[sys.executable,"demo_provider_complex.py"],"cwd":root,"grants":[]},{"id":"healthy","transport":"stdio","argv":[sys.executable,"demo_provider_complex.py"],"cwd":root,"grants":[{"route":"healthy.inspect","tool_name":"inspect","schema_sha256":digest(schema),"free_read_only_verified":True}]}]
  def factory(p):return Broken() if p["id"]=="broken" else StdioTransport(p["argv"],p["cwd"])
  r=Runtime({"providers":providers,"allow_partial_providers":True},True,factory)
  try:
   self.assertEqual(r.provider_status["broken"],"UNAVAILABLE");self.assertEqual(r.provider_status["healthy"],"BOUND")
   self.assertEqual(r.executor.run("healthy.inspect",{"value":5},"execute")["result"]["structuredContent"],{"value":5,"kind":"integer"})
   self.assertEqual(r.executor.run("healthy.inspect",{"value":"x"},"execute")["result"]["structuredContent"],{"value":"x","kind":"string"})
   self.assertEqual(r.executor.run("healthy.inspect",{"value":False},"execute")["status"],"REFUSED")
  finally:r.close()
class ProviderDiscovery(unittest.TestCase):
 def test_exact_native_name_search_and_schema(self):
  s={"type":"object","properties":{"payload":{"type":["string","null"]}},"required":["payload"],"additionalProperties":False}
  a=ApprovedMCPAdapter("fixture",lambda:[{"name":"deep_document_lookup","inputSchema":s}],lambda *args:{"structuredContent":{} })
  ex=Executor(approved_bindings=a.bind([Grant("fixture.t_abc","fixture","deep_document_lookup",digest(s),True)]))
  p=ex.list_page("deep_document_lookup")
  self.assertEqual(p["total"],1);self.assertEqual(p["routes"][0]["provider_tool"],"deep_document_lookup")
  d=ex.describe("fixture.t_abc");self.assertEqual(d["input_schema"],s);self.assertEqual(d["schema_sha256"],digest(s))
  self.assertEqual(ex.describe("unapproved")["status"],"UNBOUND")

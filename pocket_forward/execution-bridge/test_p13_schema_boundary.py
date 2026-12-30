"""Inert local schema/adapter controls; no actual provider calls."""
import copy,json,unittest
from pocket_executor import Executor,Refused,digest
from mcp_dispatch import ApprovedMCPAdapter,Grant
from schema_extended import validate_json

def binding():
 schema={"type":"object","properties":{"value":{"type":"integer","minimum":10}},"required":["value"],"additionalProperties":False}
 live=[{"name":"inspect","inputSchema":schema}]
 calls=[]
 def listing():return copy.deepcopy(live)
 def handler(n,a):calls.append(copy.deepcopy(a));return {"structuredContent":a}
 ad=ApprovedMCPAdapter("fixture",listing,handler)
 e=Executor(approved_bindings=ad.bind([Grant("fixture.inspect","fixture","inspect",digest(schema),True)]))
 return e,live,calls

class TestSchemaBoundary(unittest.TestCase):
 def test_numeric_unique_semantics(self):
  schema={"type":"array","items":{"type":"number"},"uniqueItems":True}
  with self.assertRaises(Refused):validate_json([1,1.0],schema)
  self.assertEqual(validate_json([1,2.0],schema),[1,2.0])
 def test_nested_numeric_unique_semantics(self):
  schema={"type":"array","items":{"type":"object","properties":{"v":{"type":"number"}}},"uniqueItems":True}
  with self.assertRaises(Refused):validate_json([{"v":-0.0},{"v":0}],schema)
 def test_boolean_not_number_unique(self):
  schema={"type":"array","items":{"type":["number","boolean"]},"uniqueItems":True}
  self.assertEqual(validate_json([True,1],schema),[True,1])
 def test_description_is_not_mutable_authorization(self):
  e,live,calls=binding()
  desc=e.describe("fixture.inspect");pin=desc["schema_sha256"]
  desc["input_schema"]["properties"]["value"]["minimum"]=0
  self.assertEqual(e.describe("fixture.inspect")["schema_sha256"],pin)
  self.assertEqual(e.run("fixture.inspect",{"value":1},"execute")["status"],"REFUSED")
  self.assertFalse(calls)
  self.assertEqual(e.run("fixture.inspect",{"value":10},"execute")["status"],"EXECUTED")
 def test_caller_argument_mutation_during_refresh(self):
  schema={"type":"object","properties":{"value":{"type":"integer","minimum":10}},"required":["value"],"additionalProperties":False}
  arg={"value":10};calls=[];count=0
  def listing():
   nonlocal count
   count+=1
   if count>1:arg["value"]=0
   return [{"name":"inspect","inputSchema":copy.deepcopy(schema)}]
  ad=ApprovedMCPAdapter("fixture",listing,lambda n,a:calls.append(copy.deepcopy(a)) or {"structuredContent":a})
  e=Executor(approved_bindings=ad.bind([Grant("fixture.inspect","fixture","inspect",digest(schema),True)]))
  self.assertEqual(e.run("fixture.inspect",arg,"execute")["status"],"EXECUTED")
  self.assertEqual(calls,[{"value":10}])
 def test_snapshot_drift_still_refuses(self):
  e,live,calls=binding();live[0]["inputSchema"]["properties"]["value"]["minimum"]=1
  self.assertEqual(e.run("fixture.inspect",{"value":10},"execute")["status"],"REFUSED");self.assertFalse(calls)
 def test_strict_grant_boolean(self):
  schema={"type":"object","additionalProperties":False}
  ad=ApprovedMCPAdapter("fixture",lambda:[{"name":"inspect","inputSchema":schema}],lambda *a:None)
  with self.assertRaises(Refused):ad.bind([Grant("fixture.inspect","fixture","inspect",digest(schema),1)])
 def test_aggregate_reference_inspection_budget(self):
  # Repeated identical local definitions should be refused at a fixed operation budget.
  defs={"a":{"type":"integer"}}
  for i in range(5):defs[str(i)]={"anyOf":[{"$ref":"#/$defs/"+("a" if i==0 else str(i-1))}]*8}
  schema={"$ref":"#/$defs/4","$defs":defs}
  with self.assertRaisesRegex(Refused,"budget"):validate_json(1,schema)
 def test_validation_aggregate_work_budget(self):
  # Independent short branches, amplified across an otherwise bounded array.
  s={"type":"array","items":{"anyOf":[{"type":"integer","minimum":0}]*32},"maxItems":1000}
  self.assertEqual(validate_json([1,2],s),[1,2])
  with self.assertRaisesRegex(Refused,"budget"):validate_json([1]*1000,s)
 def test_no_budget_swallow_in_composition(self):
  arr={"type":"array","items":{"anyOf":[{"type":"integer"}]*32},"maxItems":1000}
  s={"anyOf":[arr,{"type":"array","items":{"type":"integer"}}]}
  self.assertEqual(validate_json([1,2],s),[1,2])
  with self.assertRaisesRegex(Refused,"budget"):validate_json([1]*1000,s)
if __name__=="__main__":unittest.main()

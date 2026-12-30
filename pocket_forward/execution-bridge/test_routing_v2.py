import unittest
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
class RoutingV2(unittest.TestCase):
 def setUp(self): self.e=Executor(lambda *args:self.fail("unexpected network"))
 def test_hints(self):
  r=recommendation(self.e,"math.summary",{"route_arguments":{"wrong":1}})
  h=r["candidates"][0]["argument_hints"]
  self.assertEqual(h["missing_required"],["values"])
  self.assertEqual(h["unexpected_fields"],["wrong"])
 def test_compose(self):
  r=recommendation(self.e,"Local sample analysis",{"workflow_intents":[
   {"id":"one","intent":"math.normalize","arguments":{"values":[10,20,30]}},
   {"id":"two","intent":"mean median","arguments":{"values":{"$ref":"one","path":"/values"}}}]})
  self.assertEqual(r["status"],"INTENT_WORKFLOW_PLANNED",r)
  self.assertFalse(r["attempted"])
  self.assertEqual(r["steps"][1]["route"],"math.summary")
  executed=run_workflow(self.e,r["steps"],"execute")
  self.assertEqual(executed["status"],"WORKFLOW_EXECUTED",executed)
  self.assertEqual(executed["steps"][1]["receipt"]["result"]["mean"],0.5)
if __name__=="__main__":unittest.main()

def item(i,intent,args): return {"id":i,"intent":intent,"arguments":args}
def opts(*steps,**kw): return {"workflow_intents":list(steps),**kw}
ref=lambda name,path="/values":{"$ref":name,"path":path}
MATRIX=[
("math.summary",{"route_arguments":{"wrong":1}},"NEEDS_INPUT"),
("math.summary",{"route_arguments":{"values":"bad"}},"NEEDS_INPUT"),
("math.summary",{"route_arguments":{"values":[1,2]}},"MATCH_READY"),
("graph.scc",{"route_arguments":{"nodes":"x","edges":[]}},"NEEDS_INPUT"),
("pypi.project",{"allow_public":True},"NEEDS_INPUT"),
("pypi.project",{"route_arguments":{"package":"numpy"},"allow_public":True},"MATCH_READY"),
("strongly connected components",{"route_arguments":{"nodes":2,"edges":[[0,1],[1,0]]}},"MATCH_READY"),
("minimum cost assignment",{"route_arguments":{"costs":[[1,2],[2,1]]}},"MATCH_READY"),
("mean median and shortest path",{"route_arguments":{"values":[1,2]}},"AMBIGUOUS"),
("Local sample analysis",opts(item("one","math.normalize",{"values":[10,20,30]}),item("two","mean median",{"values":ref("one")})),"INTENT_WORKFLOW_PLANNED"),
("Review package metadata",opts(item("first","pypi.project",{"package":"httpx"}),allow_public=True),"INTENT_WORKFLOW_PLANNED"),
("Review package metadata",opts(item("first","pypi.project",{"package":"httpx"})),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","mean median",{})),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","mean median and shortest path",{"values":[1,2]})),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","math.summary",{"values":ref("ghost")})),"INTENT_WORKFLOW_REFUSED"),
("Local sample analysis",opts(item("one","math.summary",{"values":ref("two")}),item("two","math.normalize",{"values":ref("one")})),"INTENT_WORKFLOW_REFUSED"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1]}),item("two","math.summary",{"values":{**ref("one"),"extra":True}})),"INTENT_WORKFLOW_REFUSED"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1]}),item("two","pypi.project",{"package":ref("one","/mean")}),allow_public=True),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1]}),item("two","math.quantile",{"values":ref("one")})),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1]}),item("two","math.quantile",{"values":ref("one"),"q":"bad"})),"INTENT_WORKFLOW_NEEDS_INPUT"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1]}),item("one","math.sha256",{"text":"x"})),"REFUSED"),
("Local sample analysis",opts(item("one","math.summary",{"values":[1],"api_key":"fixture"})),"REFUSED"),
("place a live order",opts(item("one","math.summary",{"values":[1]})),"OUT_OF_SCOPE"),
("do not use public data",opts(item("one","math.summary",{"values":[1]})),"AMBIGUOUS"),
("Local sample analysis",{"workflow_intents":[],"route_arguments":{}},"REFUSED"),
("Local sample analysis",opts(*(item("i"+str(i),"math.summary",{"values":[1]}) for i in range(13))),"REFUSED")
]
def signature(r):
 if "diagnostics" in r:return {k:r.get(k) for k in ("status","attempted","diagnostics","steps","plan")}
 return {"status":r["status"],"attempted":r["attempted"],"selected":r.get("selected"),
         "top":r["candidates"][0]["route"] if r.get("candidates") else None,
         "hints":r["candidates"][0]["argument_hints"] if r.get("candidates") else None}
class RoutingV2Matrix(unittest.TestCase):
 def test_matrix(self):
  e=Executor(lambda *args:self.fail("unexpected network"))
  for q,o,s in MATRIX:
   with self.subTest(q=q,o=o):
    r=recommendation(e,q,o);self.assertEqual(r["status"],s,r);self.assertFalse(r["attempted"])
 def test_reference_failure_is_deferred(self):
  e=Executor(lambda *args:self.fail("unexpected network"))
  r=recommendation(e,"Local sample analysis",opts(item("one","math.summary",{"values":[1,2]}),item("two","math.summary",{"values":ref("one","/missing")})))
  self.assertEqual(r["status"],"INTENT_WORKFLOW_PLANNED");self.assertEqual(r["diagnostics"][1]["arguments_state"],"DEFERRED_TO_EXECUTION")
  ex=run_workflow(e,r["steps"],"execute");self.assertEqual(ex["status"],"WORKFLOW_PARTIAL");self.assertEqual(ex["steps"][1]["receipt"]["status"],"REFERENCE_FAILED")

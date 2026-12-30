import json,sys,copy
from pathlib import Path
sys.path.insert(0,"execution-bridge")
from pocket_executor import Executor,ProviderError
from upstream_public import PINS,validate,execute
cases=json.load(open("p03d-cases.json"))
bad=[("pubmed.spell_check",{"query":"alice@example.com"}),("pubmed.spell_check",{"query":"x\n"}),("pubmed.mesh_lookup",{"query":"Photosynthesis","includeDetails":True}),("pubmed.mesh_lookup",{"query":"Photosynthesis","maxResults":50}),("pubmed.convert_ids",{"ids":["PMC3531190\n"],"idType":"pmcid"}),("pubmed.convert_ids",{"ids":["PMC3531190","PMC3531190"],"idType":"pmcid"}),("pubmed.convert_ids",{"ids":["https://doi.org/10.1/a"],"idType":"doi"})]
n=0
class Stub:
 def __init__(self,p,mode):self.p=p;self.mode=mode;self.calls=0
 def initialize(self):pass
 def list_tools(self):
  return [{"name":self.p["name"],"inputSchema":{} if self.mode=="input_drift" else self.p["schema"],"outputSchema":{} if self.mode=="output_drift" else self.p["outputSchema"],"annotations":{"readOnlyHint":self.mode!="write"}}]
 def call_tool(self,name,args):
  self.calls+=1;assert name==self.p["name"];d=json.load(open("p03d-evidence/"+name+"-probe.json"))
  if self.mode=="business_error":d["structuredContent"]={"error":{"code":1}}
  if self.mode=="mismatch":
   if name.endswith("spell_check"):d["structuredContent"]["original"]="wrong"
   elif name.endswith("lookup_mesh"):d["structuredContent"]["offset"]=99
   else:d["structuredContent"]["records"][0]["requestedId"]="wrong"
  if self.mode=="unresolved":
   d["structuredContent"]={"records":[{"requestedId":"PMC3531190","pmcid":"PMC3531190","errmsg":"not resolved"}],"totalConverted":0,"totalSubmitted":1}
  return d
for route,args in cases.items():
 assert Executor().run(route,args,"plan")["status"]=="READY_TO_TEST"
 for mode in ("ok","input_drift","output_drift","write","business_error","mismatch"):
  stub=Stub(PINS[route],mode)
  try:
   got=execute(route,validate(route,args),lambda _:stub);assert mode=="ok";result=json.loads(got["content"][0]["text"]);assert "error" not in result
  except ProviderError:assert mode!="ok",(route,mode)
  assert stub.calls==(1 if mode in ("ok","business_error","mismatch") else 0);n+=1
for route,args in bad:
 r=Executor().run(route,args,"plan");assert r["status"]=="REFUSED" and not r["attempted"],r;n+=1
route="pubmed.convert_ids";stub=Stub(PINS[route],"unresolved");r=execute(route,validate(route,cases[route]),lambda _:stub);assert json.loads(r["content"][0]["text"])["records"]==[{"requestedId":"PMC3531190","status":"unresolved"}];n+=1
print("Python exact observed-schema fixture controls",n)
if "--live" in sys.argv:
 rows=[]
 for route,args in cases.items():
  r=Executor().run(route,args,"execute");rows.append(r);Path("p03d-evidence/python-live.json").write_text(json.dumps(rows,indent=2))
  print("PY LIVE",route,r["status"],r.get("detail",""),flush=True)
  if r["status"]!="EXECUTED":raise SystemExit(1)

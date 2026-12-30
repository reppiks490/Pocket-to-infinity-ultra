import unittest,importlib.util,pathlib,json,hashlib,sys,os
from types import SimpleNamespace
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('verify',pathlib.Path(os.environ.get('POCKET_VERIFY_TEST_PATH',ROOT/'portable/Verify.py')))
V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V)
class DynamicSmoke(unittest.TestCase):
 def test_route_counts_and_boundaries(self):
  for n in (1,99,100,101,443,999,1000,1001,5000):
   offsets=V.smoke_offsets(n);self.assertEqual(offsets,list(range(0,n,100)))
   rows=[{'route':str(i)} for i in range(n-offsets[-1])];self.assertEqual(V.smoke_page({'total':n,'offset':offsets[-1],'routes':rows},n,offsets[-1]),rows)
  for n in (0,-1,5001,True,None,1.5):
   with self.subTest(n=n),self.assertRaises(V.Refused):V.smoke_offsets(n)
 def test_invalid_page_shape(self):
  for page in ({'total':100,'offset':1,'routes':[{}]*100},{'total':99,'offset':0,'routes':[{}]*100},{'total':100,'offset':0,'routes':[{}]*99},{'total':100,'offset':0,'routes':[{}]*101},{'total':100,'offset':0,'routes':'x'*100}):
   with self.subTest(page=page),self.assertRaises(V.Refused):V.smoke_page(page,100,0)
 def test_full_synthetic_1001_routes(self):
  total=1001;calls=[]
  def run(*args,**kwargs):
   batch=[json.loads(x) for x in kwargs["input"].splitlines()];rr=[];offsets=[]
   for req in batch:
    method=req["method"];p=req["params"]
    if method=="initialize":result={"protocolVersion":"2025-11-25"}
    elif method=="tools/list":result={"tools":[{"name":"pocket_execute"},{"name":"pocket_execution_routes"}]}
    else:
     a=p["arguments"];name=p["name"]
     if name=="pocket_execution_routes":
      offset=a["offset"];offsets.append(offset);v={"total":total,"offset":offset,"routes":[{"route":str(j),"kind":"local_compute"} for j in range(offset,min(offset+100,total))]}
     elif "steps" in a:v={"status":"WORKFLOW_EXECUTED","steps":[{},{}]};v["result_sha256"]=V.digest(v["steps"])
     elif a["route"]=="github.repository":v={"status":"READY_TO_TEST","attempted":False}
     elif a["route"]=="github.push":v={"status":"UNBOUND","attempted":False}
     elif a["arguments"]=={}:v={"status":"REFUSED","attempted":False}
     else:
      if a["route"]=="math.summary":r={"mean":4}
      elif a["route"]=="math.sha256":r={"sha256":hashlib.sha256(b"portable smoke").hexdigest()}
      else:r={"lines":["München Ω 漢字 🐸"]}
      v={"status":"EXECUTED","result":r,"result_sha256":V.digest(r)}
     result={"content":[{"text":json.dumps(v)}]}
    rr.append({"id":req["id"],"result":result})
   calls.append(offsets);return SimpleNamespace(stdout="\n".join(json.dumps(x) for x in rr))
  with patch.object(V,"host_config",return_value={"mcpServers":{"pocket-execution":{"command":sys.executable,"args":[]}}}),patch.object(V,"verify_dir",return_value={}),patch.object(V.subprocess,"run",side_effect=run):report=V.smoke(ROOT,"a"*64)
  self.assertEqual(report["declared_routes"],1001);self.assertEqual(calls,[[0],list(range(0,1001,100))]);self.assertEqual(report["verified_route_pages"],11)
if __name__=='__main__':unittest.main()

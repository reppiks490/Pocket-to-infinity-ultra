import unittest
from pocket_executor import Executor
REPO="reppiks490/Icarus-engine"
SHA="a"*40
CASES=[
 ("github.issue",{"repo":REPO,"number":336},{"number":336,"state":"open","title":"x","body":"not returned"},{"number":336,"state":"open","title":"x"}),
 ("github.branches",{"repo":REPO,"limit":2},[{"name":"main","commit":{"sha":SHA},"protected":False}],[{"name":"main","sha":SHA,"protected":False}]),
 ("github.tags",{"repo":REPO,"limit":2},[{"name":"v1","commit":{"sha":SHA}}],[{"name":"v1","sha":SHA}]),
 ("github.releases",{"repo":REPO,"limit":2},[{"id":1,"tag_name":"v1","draft":False,"prerelease":False,"body":"not returned"}],[{"id":1,"tag_name":"v1","draft":False,"prerelease":False}]),
 ("github.workflow_runs",{"repo":REPO,"limit":2},{"workflow_runs":[{"id":1,"head_sha":SHA,"status":"completed","conclusion":"success","name":"test"}]},[{"id":1,"head_sha":SHA,"status":"completed","conclusion":"success","name":"test"}]),
 ("github.check_runs",{"repo":REPO,"ref":SHA,"limit":2},{"check_runs":[{"id":1,"head_sha":SHA,"status":"completed","conclusion":"success","name":"ci"}]},[{"id":1,"head_sha":SHA,"status":"completed","conclusion":"success","name":"ci"}]),
 ("huggingface.model_search",{"query":"Qwen3","limit":2},[{"id":"Qwen/Qwen3","private":False,"downloads":1}],[{"id":"Qwen/Qwen3","private":False,"downloads":1}]),
 ("huggingface.dataset_search",{"query":"fineweb","limit":2},[{"id":"HuggingFaceFW/fineweb","private":False,"downloads":1}],[{"id":"HuggingFaceFW/fineweb","private":False,"downloads":1}])
]
class PublicExpansion(unittest.TestCase):pass
def make(c):
 def t(self):
  route,args,data,expected=c;calls=[]
  e=Executor(lambda url,*_:calls.append(url) or data)
  result=e.run(route,args,"execute")
  self.assertEqual(result["status"],"EXECUTED",result);self.assertEqual(result["result"],expected);self.assertEqual(len(calls),1)
  self.assertTrue(calls[0].startswith(("https://api.github.com/","https://huggingface.co/")))
  self.assertEqual(e.run(route,{**args,"url":"https://internal"},"execute")["status"],"REFUSED")
  self.assertEqual(len(calls),1)
  self.assertEqual(Executor(lambda *_:{"error":"unavailable"}).run(route,args,"execute")["status"],"PROVIDER_FAILED")
 return t
for c in CASES:setattr(PublicExpansion,"test_"+c[0].replace(".","_"),make(c))

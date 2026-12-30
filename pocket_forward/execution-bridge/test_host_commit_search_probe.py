import copy,json,pathlib,unittest
from host_negotiation import HostGrant,HostSession,declaration_sha256
from host_registration import OneShotRegistry,LocalAdapter
N="mcp__codex_apps__github_search_commits";T="octocat/Hello-World"
E=json.loads((pathlib.Path(__file__).parent.parent/"p07l-host-observed.json").read_text())
D=E["declaration"];F=declaration_sha256(N,D)
class CommitSearch(unittest.TestCase):
 def setUp(self):
  self.raw=copy.deepcopy(E["result"]);self.calls=[];self.live=[{"name":N,"declaration":D}]
 def call(self,n,a):self.calls.append((n,a));return self.raw
 def session(self):return HostSession("host-A",[HostGrant(N,T,F,"host-A",1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_actual_projection(self):
  self.raw["structuredContent"]["commits"][0]["message"]="not retained"
  out=self.session().execute(N,{"target":T})
  self.assertEqual(out["status"],"HOST_CALLBACK_SUCCEEDED");self.assertEqual(self.calls,[(N,E["request"])])
  self.assertEqual(out["result"]["returned_count"],2)
  self.assertFalse(out["result"]["complete_repository_listing"]);self.assertFalse(out["verified_provider_execution"])
  for x in out["result"]["commits"]:self.assertEqual(set(x),{"commit_sha","url"})
 def test_identity_and_bound(self):
  for key,val in [("display_url","https://github.com/other/repo/commit/1"),("url","https://github.com/octocat/Hello-World"),("repository_full_name","other/repo"),("sha","bad")]:
   self.raw=copy.deepcopy(E["result"]);self.raw["structuredContent"]["commits"][0][key]=val
   self.assertEqual(self.session().execute(N,{"target":T})["status"],"HOST_CALLBACK_FAILED")
  self.raw["structuredContent"]["commits"]=[];self.assertEqual(self.session().execute(N,{"target":T})["result"]["returned_count"],0)
  for size in (2,3):
   self.raw["structuredContent"]["commits"]=[copy.deepcopy(E["result"]["structuredContent"]["commits"][0]) for _ in range(size)]
   self.assertEqual(self.session().execute(N,{"target":T})["status"],"HOST_CALLBACK_FAILED")
 def test_scope_and_schema(self):
  s=self.session()
  for a in ({"target":"other/repo"},{"target":T,"query":"other"},{"target":T,"topn":100}):self.assertEqual(s.execute(N,a)["status"],"REFUSED")
  self.live[0]["declaration"]=D.replace("query: string","query: number");self.assertEqual(s.execute(N,{"target":T})["status"],"REFUSED");self.assertEqual(self.calls,[])
 def test_one_shot(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter("adapter","host-A",lambda:{"session_id":"host-A","generation":"g1","connection":"OWNER_CONNECTED","declarations":self.live},self.call))
  r=reg.request_review("adapter",N,T,F);a,b=r["review_id"],r["review_sha256"]
  self.assertEqual(reg.execute_once(a,b)["status"],"REFUSED")
  reg.approve_local(a,b,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(a,b)["status"],"HOST_CALLBACK_SUCCEEDED");self.assertEqual(reg.execute_once(a,b)["status"],"REFUSED");self.assertEqual(len(self.calls),1)

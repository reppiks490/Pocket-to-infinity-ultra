import copy,json,pathlib,unittest
from host_negotiation import HostGrant,HostSession,declaration_sha256
from host_registration import OneShotRegistry,LocalAdapter
N="mcp__codex_apps__github_get_commit_combined_status"
T="octocat/Hello-World"
E=json.loads((pathlib.Path(__file__).parent.parent/"p07j-host-observed.json").read_text())
D=E["declaration"];F=declaration_sha256(N,D)
class CombinedStatus(unittest.TestCase):
 def setUp(self):
  self.raw=copy.deepcopy(E["result"]);self.calls=[];self.live=[{"name":N,"declaration":D}]
 def call(self,n,a):self.calls.append((n,a));return self.raw
 def session(self):return HostSession("host-A",[HostGrant(N,T,F,"host-A",1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_no_status_not_pass(self):
  out=self.session().execute(N,{"target":T})
  self.assertEqual(out["status"],"HOST_CALLBACK_SUCCEEDED")
  self.assertEqual(self.calls,[(N,E["request"])])
  self.assertEqual(out["result"]["ci_verdict"],"UNKNOWN")
  self.assertEqual(out["result"]["legacy_status_count"],0)
  self.assertFalse(out["result"]["checks_api_observed"])
  self.assertFalse(out["verified_provider_execution"])
 def test_malformed_or_changed_response_refused(self):
  for v in ({},{"statuses":None},{"statuses":[{"state":"success"}]},{"statuses":[],"state":"success"}):
   self.raw={"structuredContent":v,"isError":False}
   self.assertEqual(self.session().execute(N,{"target":T})["status"],"HOST_CALLBACK_FAILED")
 def test_scope_and_schema(self):
  s=self.session()
  for a in ({"target":"other/repo"},{"target":T,"commit_sha":"0"*40},{"target":T,"repo_full_name":"other/repo"}):
   self.assertEqual(s.execute(N,a)["status"],"REFUSED")
  self.live[0]["declaration"]=D.replace("commit_sha: string","commit_sha: number")
  self.assertEqual(s.execute(N,{"target":T})["status"],"REFUSED");self.assertEqual(self.calls,[])
 def test_oneshot(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter("adapter","host-A",lambda:{"session_id":"host-A","generation":"g1","connection":"OWNER_CONNECTED","declarations":self.live},self.call))
  r=reg.request_review("adapter",N,T,F);a,b=r["review_id"],r["review_sha256"]
  self.assertEqual(reg.execute_once(a,b)["status"],"REFUSED")
  reg.approve_local(a,b,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(a,b)["result"]["ci_verdict"],"UNKNOWN")
  self.assertEqual(reg.execute_once(a,b)["status"],"REFUSED")
  self.assertEqual(len(self.calls),1)

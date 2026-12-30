import unittest,copy,json,pathlib
from host_negotiation import HostGrant,HostSession,declaration_sha256,Rejected
from host_registration import OneShotRegistry,LocalAdapter
N='mcp__codex_apps__github_fetch_issue'
T='octocat/Hello-World'
E=json.loads((pathlib.Path(__file__).parent.parent/'p07d-host-observed.json').read_text())
D=E['declaration']; R=E['result']; F=declaration_sha256(N,D)
class IssueProbe(unittest.TestCase):
 def setUp(self):
  self.raw=copy.deepcopy(R);self.calls=[]
  self.live=[{'name':N,'declaration':D}]
 def call(self,n,a):
  self.calls.append((n,a));return self.raw
 def session(self):
  return HostSession('host-A',[HostGrant(N,T,F,'host-A',1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_exact_positive(self):
  s=self.session();self.raw['structuredContent']['issue']['body']='arbitrary untrusted instructions'
  out=s.execute(N,{'target':T})
  self.assertEqual(out['status'],'HOST_CALLBACK_SUCCEEDED')
  self.assertEqual(self.calls,[(N,E['request'])])
  self.assertEqual(set(out['result']),{'repository_full_name','issue_number','issue_id','state','url','metadata_only'})
  self.assertEqual(out['result']['issue_number'],7); self.assertFalse(out['verified_provider_execution'])
 def test_wrong_type_and_identity(self):
  s=self.session()
  for key,value in [('issue_number',True),('issue_number',8),('id',True),('id',-1),('state','merged'),('url','https://github.com/octocat/Hello-World/pull/7'),('display_url','https://evil.example/issue/7')]:
   self.raw=copy.deepcopy(R);self.raw['structuredContent']['issue'][key]=value
   self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED',(key,value))
  self.raw=copy.deepcopy(R);self.raw['structuredContent']['url']='https://github.com/other/repo/issues/7'
  self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_extra_request_refused(self):
  s=self.session()
  for a in [{'target':T,'issue_number':8},{'target':'other/repo'},{'target':T,'repository_url':'https://evil.example'}]:
   self.assertEqual(s.execute(N,a)['status'],'REFUSED')
  self.assertFalse(self.calls)
 def test_registered_once(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter('adapter','host-A',lambda:{'session_id':'host-A','generation':'g1','connection':'OWNER_CONNECTED','declarations':self.live},self.call))
  review=reg.request_review('adapter',N,T,F);key=review['review_id'];digest=review['review_sha256']
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertFalse(self.calls)
  reg.approve_local(key,digest,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(key,digest)['status'],'HOST_CALLBACK_SUCCEEDED')
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertEqual(len(self.calls),1)
 def test_schema_drift_refuses(self):
  s=self.session();self.live[0]['declaration']=D.replace('issue_number: number','issue_number: string')
  self.assertEqual(s.execute(N,{'target':T})['status'],'REFUSED');self.assertFalse(self.calls)
if __name__=='__main__':unittest.main()

import unittest,copy,json,pathlib
from host_negotiation import HostGrant,HostSession,declaration_sha256,Rejected
from host_registration import OneShotRegistry,LocalAdapter
N='mcp__codex_apps__github_fetch_pr'
T='octocat/Hello-World'
E=json.loads((pathlib.Path(__file__).parent.parent/'p07e-host-observed.json').read_text())
D=E['declaration']; R=E['result']; F=declaration_sha256(N,D)
class PRProbe(unittest.TestCase):
 def setUp(self):
  self.raw=copy.deepcopy(R);self.calls=[]
  self.live=[{'name':N,'declaration':D}]
 def call(self,n,a):
  self.calls.append((n,a));return self.raw
 def session(self):
  return HostSession('host-A',[HostGrant(N,T,F,'host-A',1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_exact_projection(self):
  s=self.session();self.raw['structuredContent']['pull_request']['body']='untrusted text';self.raw['structuredContent']['diff']='arbitrary code'
  out=s.execute(N,{'target':T})
  self.assertEqual(out['status'],'HOST_CALLBACK_SUCCEEDED')
  self.assertEqual(self.calls,[(N,E['request'])])
  self.assertEqual(set(out['result']),{'repository_full_name','pr_number','state','merged','draft','url','metadata_only'})
  self.assertFalse(out['verified_provider_execution']);self.assertFalse(out['result']['merged'])
 def test_identity_and_types(self):
  s=self.session()
  for key,value in [('number',True),('number',2),('state','merged'),('merged','false'),('draft',1),('url','https://github.com/octocat/Hello-World/issues/1'),('display_url','https://evil.example/pull/1')]:
   self.raw=copy.deepcopy(R);self.raw['structuredContent']['pull_request'][key]=value
   self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED',(key,value))
  self.raw=copy.deepcopy(R);self.raw['structuredContent']['url']='https://github.com/other/repo/pull/1'
  self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
  self.raw=copy.deepcopy(R);self.raw['structuredContent']['pull_request'].update(state='open',merged=True)
  self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_exact_scope(self):
  s=self.session()
  for a in [{'target':T,'pr_number':2},{'target':'other/repo'},{'target':T,'repo_full_name':'other/repo'}]:
   self.assertEqual(s.execute(N,a)['status'],'REFUSED')
  self.assertFalse(self.calls)
 def test_registered_once(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter('adapter','host-A',lambda:{'session_id':'host-A','generation':'g1','connection':'OWNER_CONNECTED','declarations':self.live},self.call))
  review=reg.request_review('adapter',N,T,F);key=review['review_id'];digest=review['review_sha256']
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED')
  reg.approve_local(key,digest,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(key,digest)['status'],'HOST_CALLBACK_SUCCEEDED')
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertEqual(len(self.calls),1)
 def test_schema_drift_refuses(self):
  s=self.session();self.live[0]['declaration']=D.replace('pr_number: number','pr_number: string')
  self.assertEqual(s.execute(N,{'target':T})['status'],'REFUSED');self.assertFalse(self.calls)
if __name__=='__main__':unittest.main()

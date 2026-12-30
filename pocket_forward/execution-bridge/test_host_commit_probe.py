import unittest,copy,json,pathlib
from host_negotiation import HostGrant,HostSession,declaration_sha256
from host_registration import OneShotRegistry,LocalAdapter
N='mcp__codex_apps__github_fetch_commit';T='octocat/Hello-World'
E=json.loads((pathlib.Path(__file__).parent.parent/'p07f-host-observed.json').read_text())
D=E['declaration']; R=E['result']; F=declaration_sha256(N,D)
class CommitProbe(unittest.TestCase):
 def setUp(self):
  self.raw=copy.deepcopy(R);self.calls=[];self.live=[{'name':N,'declaration':D}]
 def call(self,n,a):
  self.calls.append((n,a));return self.raw
 def session(self):
  return HostSession('host-A',[HostGrant(N,T,F,'host-A',1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_exact_projection(self):
  s=self.session();self.raw['structuredContent']['commit']['message']='untrusted text';self.raw['structuredContent']['commit']['git_author_email']='not-retained'
  out=s.execute(N,{'target':T})
  self.assertEqual(out['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(self.calls,[(N,E['request'])])
  self.assertEqual(set(out['result']),{'repository_full_name','commit_sha','created_at','url','metadata_only'})
  self.assertFalse(out['verified_provider_execution'])
 def test_identity_and_timestamp(self):
  s=self.session()
  for key,value in [('sha','0'*40),('repository_full_name','other/repo'),('created_at','2026-02-30T00:00:00Z'),('created_at','2026-01-01'),('created_at','2026-01-01T00:00:00Z\n'),('html_url','https://evil.example'),('url','https://github.com/octocat/Hello-World/commit/'+E['request']['commit_sha'])]:
   self.raw=copy.deepcopy(R);self.raw['structuredContent']['commit'][key]=value
   self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED',(key,value))
  self.raw=copy.deepcopy(R);self.raw['structuredContent']['url']='https://github.com/other/repo/commit/'+E['request']['commit_sha']
  self.assertEqual(s.execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_exact_scope(self):
  s=self.session()
  for a in [{'target':T,'commit_sha':'0'*40},{'target':'other/repo'},{'target':T,'repo_full_name':'other/repo'}]:
   self.assertEqual(s.execute(N,a)['status'],'REFUSED')
  self.assertFalse(self.calls)
 def test_registered_once(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter('adapter','host-A',lambda:{'session_id':'host-A','generation':'g1','connection':'OWNER_CONNECTED','declarations':self.live},self.call))
  review=reg.request_review('adapter',N,T,F);key=review['review_id'];digest=review['review_sha256']
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED')
  reg.approve_local(key,digest,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(key,digest)['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertEqual(len(self.calls),1)
 def test_schema_drift(self):
  s=self.session();self.live[0]['declaration']=D.replace('commit_sha: string','commit_sha: number')
  self.assertEqual(s.execute(N,{'target':T})['status'],'REFUSED');self.assertFalse(self.calls)

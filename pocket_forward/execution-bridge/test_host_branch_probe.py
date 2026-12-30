import unittest,copy,json,pathlib
from host_negotiation import HostGrant,HostSession,declaration_sha256
from host_registration import OneShotRegistry,LocalAdapter
N='mcp__codex_apps__github_search_branches';T='octocat/Hello-World'
p=pathlib.Path(__file__).parent
E=json.loads((p.parent/'p07g-host-observed.json' if (p.parent/'p07g-host-observed.json').exists() else p/'p07g-host-observed.json').read_text())
D=E['declaration'];R=E['result'];F=declaration_sha256(N,D)
class BranchProbe(unittest.TestCase):
 def setUp(self):
  self.live=[{'name':N,'declaration':D}];self.raw=copy.deepcopy(R);self.calls=[]
 def call(self,n,a):
  self.calls.append((n,a));return self.raw
 def session(self):
  return HostSession('host-A',[HostGrant(N,T,F,'host-A',1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_projection(self):
  self.raw['structuredContent']['branches'][0]['secret_or_extra']='never retain'
  out=self.session().execute(N,{'target':T})
  self.assertEqual(out['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(self.calls,[(N,E['request'])])
  self.assertEqual(out['result'],{'requested_repository':T,'branch':'master','metadata_only':True,'repository_identity_independently_verified':False,'pagination_followed':False})
  self.assertFalse(out['verified_provider_execution'])
 def test_negative(self):
  for rows in ([],[{'branch':'other'}],[{'branch':'master'},{'branch':'other'}],None):
   self.raw=copy.deepcopy(R);self.raw['structuredContent']['branches']=rows
   self.assertEqual(self.session().execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_cursor_and_errors(self):
  for cursor in ('',1,'x'*513):
   self.raw=copy.deepcopy(R);self.raw['structuredContent']['cursor']=cursor
   self.assertEqual(self.session().execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
  self.raw=copy.deepcopy(R);self.raw['isError']=True
  self.assertEqual(self.session().execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_scope_and_drift(self):
  s=self.session()
  for args in ({'target':'other/repo'},{'target':T,'query':'other'},{'target':T,'cursor':'MQ'}):
   self.assertEqual(s.execute(N,args)['status'],'REFUSED')
  self.live[0]['declaration']=D.replace('query: string','query: number')
  self.assertEqual(s.execute(N,{'target':T})['status'],'REFUSED');self.assertFalse(self.calls)
 def test_oneshot(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter('adapter','host-A',lambda:{'session_id':'host-A','generation':'g1','connection':'OWNER_CONNECTED','declarations':self.live},self.call))
  review=reg.request_review('adapter',N,T,F);key=review['review_id'];digest=review['review_sha256']
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');reg.approve_local(key,digest,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(key,digest)['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertEqual(len(self.calls),1)

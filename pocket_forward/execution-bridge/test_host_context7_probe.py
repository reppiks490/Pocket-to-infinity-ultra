import unittest,copy,json,pathlib
from host_negotiation import HostGrant,HostSession,declaration_sha256
from host_registration import OneShotRegistry,LocalAdapter
N='mcp__codex_apps__context7_resolve_library_id';T='reactjs/react.dev'
p=pathlib.Path(__file__).parent
E=json.loads((p.parent/'p07i-host-observed.json' if (p.parent/'p07i-host-observed.json').exists() else p/'p07i-host-observed.json').read_text())
D=E['declaration'];R=E['result'];F=declaration_sha256(N,D)
class Context7Probe(unittest.TestCase):
 def setUp(self):
  self.live=[{'name':N,'declaration':D}];self.raw=copy.deepcopy(R);self.calls=[]
 def call(self,n,a):
  self.calls.append((n,a));return self.raw
 def session(self):
  return HostSession('host-A',[HostGrant(N,T,F,'host-A',1100)],lambda:self.live,self.call,clock=lambda:1000)
 def test_projection(self):
  out=self.session().execute(N,{'target':T})
  self.assertEqual(out['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(self.calls,[(N,E['request'])])
  self.assertEqual(out['result'],{'library_id':'/'+T,'title':'React','source_reputation_reported':'High','metadata_only':True,'source_identity_independently_verified':False,'document_query_attempted':False})
  self.assertFalse(out['verified_provider_execution'])
 def test_identity_and_text(self):
  old=R['content'][0]['text']
  for text in (old.replace('/'+T,'/other/react'),old.replace('- Title: React','- Title: React Native',1),old.replace('Source Reputation: High','Source Reputation: Low',1),old+'\n----------\n'+old.split('----------')[0]):
   self.raw=copy.deepcopy(R);self.raw['content'][0]['text']=text
   self.assertEqual(self.session().execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_scope_and_drift(self):
  s=self.session()
  for args in ({'target':'other/repo'},{'target':T,'query':'other'},{'target':T,'libraryName':'other'}):
   self.assertEqual(s.execute(N,args)['status'],'REFUSED')
  self.live[0]['declaration']=D.replace('query: string','query: number')
  self.assertEqual(s.execute(N,{'target':T})['status'],'REFUSED');self.assertFalse(self.calls)
 def test_error(self):
  self.raw['isError']=True
  self.assertEqual(self.session().execute(N,{'target':T})['status'],'HOST_CALLBACK_FAILED')
 def test_oneshot(self):
  reg=OneShotRegistry(clock=lambda:1000);reg.register(LocalAdapter('adapter','host-A',lambda:{'session_id':'host-A','generation':'g1','connection':'OWNER_CONNECTED','declarations':self.live},self.call))
  review=reg.request_review('adapter',N,T,F);key=review['review_id'];digest=review['review_sha256']
  self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');reg.approve_local(key,digest,explicitly_confirmed=True)
  self.assertEqual(reg.execute_once(key,digest)['status'],'HOST_CALLBACK_SUCCEEDED');self.assertEqual(reg.execute_once(key,digest)['status'],'REFUSED');self.assertEqual(len(self.calls),1)

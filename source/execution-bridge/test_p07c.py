import copy,json,unittest
from pathlib import Path
from host_negotiation import Rejected,declaration_sha256,GITHUB_REPO
from host_interop import inspect_transport,compare_public_repo
HOST=json.loads((Path(__file__).parent.parent/'p07c-host-observation.json').read_text());DIRECT=json.loads((Path(__file__).parent.parent/'p07c-direct-observation.json').read_text())
FP=declaration_sha256(GITHUB_REPO,HOST['declaration'])
def snapshot(connection='OWNER_CONNECTED',scope='partial',decl=True):
 return {'schema_version':1,'adapter_id':'test-adapter','session_id':'test-session','generation':'g1','transport':'native_connector','connection':connection,'inventory_scope':scope,'declarations':[{'name':GITHUB_REPO,'declaration':HOST['declaration']}] if decl else []}
class P07c(unittest.TestCase):
 def test_handshake(self):
  for state,scope,decl,want in [('OWNER_CONNECTED','partial',True,'DECLARATION_VISIBLE'),('OWNER_CONNECTED','partial',False,'NOT_OBSERVED'),('OWNER_CONNECTED','complete',False,'NOT_DECLARED_BY_HOST'),('DISCONNECTED','complete',True,'HOST_DISCONNECTED')]:
   r=inspect_transport(snapshot(state,scope,decl),GITHUB_REPO,FP);self.assertEqual(r['status'],want);self.assertFalse(r['execution_authorized'])
 def test_real_overlap(self):
  r=compare_public_repo(HOST,DIRECT,FP);self.assertEqual(r['status'],'MATCHED_NARROW_PUBLIC_FIELDS');self.assertFalse(r['equivalent']);self.assertFalse(r['execution_authorized']);self.assertEqual(r['matched_fields'],['default_branch','repository','visibility'])
 def test_decl_drift(self):
  h=copy.deepcopy(HOST);h['declaration']=h['declaration'].replace('repository_id?: number','repository_id?: string');self.assertEqual(compare_public_repo(h,DIRECT,FP)['status'],'DECLARATION_DRIFT')
 def test_refuse_tamper(self):
  for key,val in [('source','https://evil.example'),('status','PROVIDER_FAILED'),('result_sha256','0'*64),('paid_call_authorized',True),('input_sha256','0'*64)]:
   d=copy.deepcopy(DIRECT);d[key]=val;self.assertEqual(compare_public_repo(HOST,d,FP)['status'],'REFUSED')
 def test_conflict_not_equivalence(self):
  from host_negotiation import sha256
  d=copy.deepcopy(DIRECT);d['result']['default_branch']='other';d['result_sha256']=sha256(d['result'])
  r=compare_public_repo(HOST,d,FP);self.assertEqual(r['status'],'PUBLIC_FIELD_CONFLICT');self.assertEqual(r['conflicting_fields'],['default_branch']);self.assertFalse(r['equivalent']);self.assertFalse(r['automatic_fallback'])
 def test_unknown_transport(self):
  s=snapshot('UNKNOWN');r=inspect_transport(s,GITHUB_REPO,FP);self.assertEqual(r['status'],'TRANSPORT_UNCONFIRMED');self.assertFalse(r['connection_verified'])
 def test_reject_bad_manifest(self):
  for key,val in [('transport','https://evil.example'),('schema_version',2),('schema_version',True),('inventory_scope','global'),('connection','FREE_PLAN_BYPASS'),('generation','https://evil.example')]:
   s=snapshot();s[key]=val;self.assertEqual(inspect_transport(s,GITHUB_REPO,FP)['status'],'REFUSED')
  s=snapshot();s['declarations']*=2;self.assertEqual(inspect_transport(s,GITHUB_REPO,FP)['status'],'REFUSED')
 def test_declared_visibility_not_permission(self):
  r=inspect_transport(snapshot(),GITHUB_REPO,FP)
  for k in ('execution_authorized','automatic_dispatch','automatic_fallback','connection_verified','equivalent'):self.assertFalse(r[k])
  self.assertEqual(r['new_grants'],0)
 def test_portable_pin_is_not_grant(self):
  from host_interop import reviewed_public_repo_pin
  src={'actions':[{'name':GITHUB_REPO,'description':'Tool metadata only'}]}
  fp,origin=reviewed_public_repo_pin(src);self.assertEqual(fp,FP);self.assertIn('portable',origin)
  src['actions'][0]['description']='exec tool declaration:\n```ts\n'+HOST['declaration']+'\n```'
  self.assertEqual(reviewed_public_repo_pin(src),(FP,'exact_historical_registry_declaration'))
  src['actions'][0]['description']=src['actions'][0]['description'].replace('repository_id?: number','repository_id?: string')
  with self.assertRaises(Rejected):reviewed_public_repo_pin(src)
  src['actions'][0]['description']='exec tool declaration: incomplete'
  with self.assertRaises(Rejected):reviewed_public_repo_pin(src)

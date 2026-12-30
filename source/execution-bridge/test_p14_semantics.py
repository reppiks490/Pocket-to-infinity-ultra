import json,tempfile,unittest
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from evidence_manifest import EvidenceLedger,runtime_identity,verify_manifest,time_value
from workflow import run_workflow
class Semantics(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.path=Path(self.t.name)/'evidence';self.e=Executor(lambda *x:self.fail('network'))
  self.l=EvidenceLedger(self.path,runtime_identity(Path(__file__).parent))
 def tearDown(self):self.t.cleanup()
 def real(self):return self.e.run('math.summary',{'values':[1,3]},'execute')
 def partial(self):
  return run_workflow(self.e,[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.quantile','arguments':{'values':[1,3],'q':{'$ref':'a','path':'/count'}}}],'execute')
 def test_local_grade_cannot_be_public(self):
  r=self.real();r['evidence_grade']='observed_public_read'
  with self.assertRaises(Refused): self.l.append(r,'runtime')
 def test_missing_current_runtime_kind_and_execution_permission(self):
  for key in ('route_kind','execution_permitted'):
   r=self.real();r.pop(key)
   with self.subTest(key=key),self.assertRaises(Refused): self.l.append(r,'runtime')
 def test_failed_step_authority_cannot_be_hidden(self):
  raw=self.partial();self.assertEqual(raw['status'],'WORKFLOW_PARTIAL');raw['steps'][1]['receipt']['paid_call_authorized']=True;raw['result_sha256']=digest(raw['steps'])
  with self.assertRaises(Refused):self.l.append(raw,'runtime')
 def test_failed_step_cannot_claim_result(self):
  raw=self.partial();raw['steps'][1]['receipt']['result_sha256']='a'*64;raw['result_sha256']=digest(raw['steps'])
  with self.assertRaises(Refused):self.l.append(raw,'runtime')
 def test_non_success_cannot_carry_raw_result(self):
  raw=self.e.run('math.summary',{},'execute');raw['result']={'hidden':True}
  with self.assertRaises(Refused):self.l.append(raw,'runtime')
 def test_timestamp_shape_and_overflow(self):
  for v in ('2026-12-28X00:00:00Z','20261228T000000Z','0001-01-01T00:00:00+23:00','2026-12-28T00:00:00+00:00:01','2026-12-28T00:00:00+00:60'):
   with self.subTest(v=v),self.assertRaises(Refused):time_value(v)
 def test_projected_grade_cannot_change_under_recomputed_local_head(self):
  h=self.l.append(self.real(),'runtime');m=self.l.export(h);e=m['entries'][0];e['receipt']['declared_grade']='observed_public_read';e['receipt']['evidence_class']='EXTERNAL_READ_RECEIPT';e['entry_sha256']=digest({k:v for k,v in e.items() if k!='entry_sha256'});m['head']=e['entry_sha256']
  with self.assertRaises(Refused):verify_manifest(m)
  with self.assertRaises(Refused):verify_manifest(m,h)
 def test_success_step_grade_recomputed_outer_hash_refused(self):
  raw=self.partial();raw['steps'][0]['receipt']['evidence_grade']='observed_public_read';raw['result_sha256']=digest(raw['steps'])
  with self.assertRaises(Refused):self.l.append(raw,'runtime')
 def test_valid_offset_equivalence(self):
  self.assertEqual(time_value('2026-12-28T01:00:00+01:00'),time_value('2026-12-28T00:00:00Z'))
 def test_real_partial_preserves_and_no_payload(self):
  r=self.partial();h=self.l.append(r,'runtime');self.assertEqual(self.l.export(h)['entries'][0]['receipt']['status'],'WORKFLOW_PARTIAL');self.assertNotIn('"result":',self.path.read_text())
if __name__=='__main__':unittest.main()

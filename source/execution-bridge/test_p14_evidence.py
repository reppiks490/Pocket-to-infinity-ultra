import json, os, subprocess, sys, tempfile, unittest
from datetime import datetime,timezone
from pathlib import Path
from pocket_executor import Executor,digest,Refused

class EvidenceTests(unittest.TestCase):
 def setUp(self):
  from evidence_manifest import EvidenceLedger,runtime_identity
  self.t=tempfile.TemporaryDirectory();self.path=Path(self.t.name)/'ledger.json'
  self.identity=runtime_identity(Path(__file__).parent)
  self.ledger=EvidenceLedger(self.path,self.identity)
 def tearDown(self):self.t.cleanup()
 def real(self):
  return Executor(lambda *a: self.fail("network")).run("math.summary",{"values":[2,4]},"execute")
 def test_actual_and_raw_payload_not_persisted(self):
  from evidence_manifest import verify_manifest,replay_result
  r=self.real();head=self.ledger.append(r,"runtime")
  m=self.ledger.export(head)
  self.assertEqual(verify_manifest(m,head)["head"],head)
  self.assertEqual(m["entries"][0]["receipt"]["evidence_class"],"LOCAL_COMPUTE_RECEIPT")
  self.assertNotIn('"result":',json.dumps(m));self.assertNotIn('"arguments":',json.dumps(m))
  self.assertTrue(replay_result(m,head,r["request_id"],r["result"])["hash_matches"])
  self.assertFalse(replay_result(m,head,r["request_id"],{"tampered":1})["hash_matches"])
 def test_fixture_never_promoted(self):
  r=self.real();head=self.ledger.append(r,"fixture");m=self.ledger.export(head)
  self.assertEqual(m["entries"][0]["receipt"]["evidence_class"],"FIXTURE")
 def test_unbound_and_provider_failure_distinct(self):
  e=Executor(lambda *a: self.fail("network"))
  a=e.run("not.bound",{},"execute");b=e.run("math.summary",{},"execute")
  h=self.ledger.append(a,"runtime");h=self.ledger.append(b,"runtime",h)
  receipts=[x["receipt"] for x in self.ledger.export(h)["entries"]]
  self.assertEqual([r["status"] for r in receipts],["UNBOUND","REFUSED"])
  self.assertTrue(all(r["evidence_class"]=="NO_SUCCESS_RECEIPT" for r in receipts))
 def test_false_result_hash_refused(self):
  r=self.real();r["result_sha256"]="a"*64
  with self.assertRaises(Refused):self.ledger.append(r,"runtime")
 def test_expected_head_required_for_export(self):
  h=self.ledger.append(self.real(),"runtime")
  with self.assertRaises(Refused):self.ledger.export(None)
  h2=self.ledger.append(self.real(),"runtime",h)
  data=json.loads(self.path.read_text());data["entries"].pop();data["head"]=h;self.path.write_text(json.dumps(data))
  with self.assertRaises(Refused):self.ledger.export(h2)
  self.assertEqual(self.ledger.export(h)["head"],h)
 def test_corruption_and_identity_conflict(self):
  from evidence_manifest import EvidenceLedger
  r=self.real();h=self.ledger.append(r,"runtime");self.assertEqual(self.ledger.append(r,"runtime"),h)
  later=self.ledger.append(self.real(),"runtime",h);self.assertEqual(self.ledger.append(r,"runtime"),later)
  with self.assertRaises(Refused):self.ledger.append(r,"fixture")
  data=json.loads(self.path.read_text());data["entries"][0]["receipt"]["status"]="REFUSED";self.path.write_text(json.dumps(data))
  with self.assertRaises(Refused):self.ledger.export(later)
 def test_clock_inversion(self):
  r=self.real();r["finished_at"]="2000-01-01T00:00:00+00:00"
  with self.assertRaises(Refused):self.ledger.append(r,"runtime")
 def test_crash_before_replace(self):
  h=self.ledger.append(self.real(),"runtime")
  script="from pathlib import Path\nfrom evidence_manifest import EvidenceLedger,runtime_identity\nfrom pocket_executor import Executor\nimport os,sys\nEvidenceLedger(Path(sys.argv[1]),runtime_identity(Path.cwd())).append(Executor().run('math.summary',{'values':[2,4]},'execute'),'runtime',before_replace=lambda:os._exit(23))"
  p=subprocess.run([sys.executable,"-c",script,str(self.path)],cwd=Path(__file__).parent,timeout=8)
  self.assertEqual(p.returncode,23);self.assertEqual(self.ledger.export(h)["head"],h)
  with self.assertRaises(Refused):self.ledger.append(self.real(),"runtime")
  self.ledger.lock.unlink()
  self.assertNotEqual(self.ledger.append(self.real(),"runtime",h),h)

 def test_real_stdio_ledger_cli_and_fixture_scope(self):
  from evidence_manifest import verify_manifest
  def request(i,args):
   return {"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"pocket_execute","arguments":args}}
  req=[request(1,{"route":"math.summary","arguments":{"values":[2,4]},"mode":"execute"}),request(2,{"route":"math.summary","arguments":{},"mode":"execute"}),request(3,{"route":"math.summary","arguments":{"values":[2,4]},"mode":"plan"})]
  p=subprocess.run([sys.executable,"evidence_stdio.py","--evidence-log",str(self.path)],input="\n".join(map(json.dumps,req))+"\n",capture_output=True,text=True,check=True,timeout=15,cwd=Path(__file__).parent)
  rows=[json.loads(json.loads(x)["result"]["content"][0]["text"]) for x in p.stdout.splitlines()]
  self.assertEqual([r["status"] for r in rows],["EXECUTED","REFUSED","READY_TO_TEST"])
  self.assertTrue(all(r["evidence_status"]=="RECORDED" for r in rows))
  head=rows[-1]["evidence_head_sha256"]
  m=json.loads(self.path.read_text());self.assertEqual(verify_manifest(m,head)["count"],3)
  p=subprocess.run([sys.executable,"evidence_manifest.py","verify",str(self.path),"--expected-head",head],text=True,capture_output=True,check=True,cwd=Path(__file__).parent)
  self.assertEqual(json.loads(p.stdout)["count"],3)
  fixture=self.path.with_name("fixture.json")
  p=subprocess.run([sys.executable,"evidence_stdio.py","--evidence-log",str(fixture),"--fixture"],input=json.dumps(req[0])+"\n",capture_output=True,text=True,check=True,timeout=15,cwd=Path(__file__).parent)
  self.assertEqual(json.loads(fixture.read_text())["entries"][0]["receipt"]["evidence_class"],"FIXTURE")
 def test_partial_workflow_and_untrusted_import(self):
  from workflow import run_workflow
  e=Executor(lambda *a: self.fail("No network"))
  steps=[{"id":"root","route":"math.summary","arguments":{"values":[2,4]}},{"id":"fail","route":"math.quantile","arguments":{"values":[2,4],"q":{"$ref":"root","path":"/count"}}}]
  raw=run_workflow(e,steps,"execute");self.assertEqual(raw["status"],"WORKFLOW_PARTIAL")
  head=self.ledger.append(raw,"runtime")
  m=self.ledger.export(head);r=m["entries"][0]["receipt"]
  self.assertEqual(r["evidence_class"],"MIXED_WORKFLOW_RECEIPT")
  self.assertEqual([s["status"] for s in r["steps"]],["EXECUTED","REFUSED"])
  self.assertNotIn('"result":',json.dumps(m))
  new=self.ledger.append(self.real(),"external_import",head)
  self.assertEqual(self.ledger.export(new)["entries"][1]["receipt"]["evidence_class"],"IMPORTED_UNATTESTED")
 def test_recomputed_tamper_detected_by_outside_pin_and_source_drift(self):
  from evidence_manifest import verify_manifest, EvidenceLedger
  head=self.ledger.append(self.real(),"runtime")
  m=self.ledger.export(head);r=m["entries"][0]
  r["receipt"]["duration_ms"]+=1;r["entry_sha256"]=digest({k:v for k,v in r.items() if k!="entry_sha256"});m["head"]=r["entry_sha256"]
  self.assertEqual(verify_manifest(m)["external_head_pinned"],False)
  with self.assertRaises(Refused):verify_manifest(m,head)
  identity=json.loads(json.dumps(self.identity));identity["files"]["execution-bridge/pocket_executor.py"]="a"*64;identity["sha256"]=digest(identity["files"])
  with self.assertRaises(Refused):EvidenceLedger(self.path,identity).read()
 def test_imported_result_payload_wrong_authorization_refused(self):
  r=self.real();r["paid_call_authorized"]=True
  with self.assertRaises(Refused):self.ledger.append(r,"runtime")
 def test_crash_after_replace_unconfirmed_tail(self):
  h=self.ledger.append(self.real(),"runtime")
  script="from pathlib import Path\nfrom evidence_manifest import EvidenceLedger,runtime_identity\nfrom pocket_executor import Executor\nimport os,sys\nEvidenceLedger(Path(sys.argv[1]),runtime_identity(Path.cwd())).append(Executor().run('math.summary',{'values':[2,4]},'execute'),'runtime',after_replace=lambda:os._exit(24))"
  p=subprocess.run([sys.executable,"-c",script,str(self.path)],cwd=Path(__file__).parent,timeout=8)
  self.assertEqual(p.returncode,24)
  recovery=self.ledger.recovery_status(h)
  self.assertTrue(recovery["appended_tail"]);self.assertTrue(recovery["lock_present"]);self.assertFalse(recovery["lock_removed"])
  self.assertTrue(self.ledger.lock.exists());self.assertTrue(recovery["requires_operator_review"])
  with self.assertRaises(Refused):self.ledger.export(h)
  with self.assertRaises(Refused):self.ledger.recovery_status("a"*64)
  # Simulated operator review only: process already exited and new ledger chain verified.
  validated_head=recovery["candidate_head"];self.ledger.lock.unlink()
  self.assertEqual(len(self.ledger.export(validated_head)["entries"]),2)
 def test_duplicate_json_keys_fail_closed(self):
  h=self.ledger.append(self.real(),"runtime")
  raw=self.path.read_text();self.path.write_text(raw.replace('"head":','"head":"'+h+'","head":',1))
  with self.assertRaises(Refused):self.ledger.export(h)

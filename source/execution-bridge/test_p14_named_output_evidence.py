import copy,tempfile,unittest,json,subprocess,sys
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from workflow import run_workflow
from evidence_manifest import EvidenceLedger,runtime_identity,project,verify_manifest,validate_projection
STEPS=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[{'$ref':'a','path':'/mean'},4]}}]
OUTPUTS=[{'name':'Mean','step':'a','path':'/mean'},{'name':'Second','step':'b','path':'/mean'}]
class NamedOutputEvidence(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.path=self.root/'ledger';self.l=EvidenceLedger(self.path,runtime_identity(Path(__file__).parent));self.e=Executor(lambda *a:self.fail('network'))
 def tearDown(self):self.tmp.cleanup()
 def raw(self,steps=STEPS,outputs=OUTPUTS,**ctrl):return run_workflow(self.e,steps,'execute',{'outputs':outputs,**ctrl})
 def capture(self,w):
  h=self.l.append(w,'fixture');m=self.l.export(h);values=[{'id':x['id'],'value':x['receipt']['result']} for x in w['steps'] if x['receipt']['status']=='EXECUTED'];return h,m,values
 def test_complete_projection(self):
  w=self.raw();h,m,vals=self.capture(w);r=m['entries'][0]['receipt']
  self.assertEqual(r['named_outputs'][0]['value_sha256'],digest(w['outputs'][0]['value']));self.assertEqual(r['named_output_status'],'OUTPUTS_COMPLETE');self.assertNotIn('value',r['named_outputs'][0]);self.assertFalse(verify_manifest(m,h)['authenticity_proven'])
 def test_reject_tampered_value_status_summary(self):
  w=self.raw()
  for mutation in range(7):
   q=copy.deepcopy(w)
   if mutation==0:q['outputs'][0]['value']=999
   elif mutation==1:q['outputs'][0].update(status='PENDING');q['outputs'][0].pop('value')
   elif mutation==2:q['outputs'][0]['path']='/max'
   elif mutation==3:q['output_summary']['available']=1
   elif mutation==4:q['output_status']='OUTPUTS_PARTIAL'
   elif mutation==5:q['output_value_bytes']+=1
   else:q['outputs'][1]['name']=q['outputs'][0]['name']
   self.assertEqual(q['result_sha256'],w['result_sha256'])
   with self.subTest(mutation=mutation),self.assertRaises(Refused):project(q,'fixture')
 def test_legacy_projection(self):
  w=self.raw();w.pop('output_summary');w.pop('output_status');r=project(w,'fixture');self.assertEqual(r['named_output_status'],'OUTPUTS_COMPLETE')
  for k in ('named_outputs','named_output_status','named_output_summary','named_output_value_bytes'):r.pop(k)
  validate_projection(r)
 def test_pending(self):
  from evidence_manifest import replay_named_outputs
  w=self.raw(max_new_steps=1);h,m,vals=self.capture(w);r=m['entries'][0]['receipt'];self.assertEqual(r['named_output_status'],'OUTPUTS_PENDING');self.assertEqual(r['named_outputs'][1]['status'],'PENDING')
  self.assertEqual(replay_named_outputs(m,h,w['request_id'],vals)['comparison'],'INCOMPLETE_NAMED_OUTPUT_MATCH')
 def test_skipped(self):
  steps=copy.deepcopy(STEPS);steps[1]['when']={'$ref':'a','path':'/mean','equals':99};w=self.raw(steps);h,m,vals=self.capture(w);r=m['entries'][0]['receipt'];self.assertEqual(r['named_outputs'][1]['step_status'],'BRANCH_SKIPPED')
  bad=copy.deepcopy(r);bad['named_outputs'][1].update(status='AVAILABLE',value_sha256='0'*64,value_bytes=1);bad['named_outputs'][1].pop('step_status')
  with self.assertRaises(Refused):validate_projection(bad)
 def test_output_limit_reference_failure(self):
  from evidence_manifest import replay_named_outputs
  steps=[{'id':'a','route':'data.json_pointer','arguments':{'value':{'payload':'x'*9000},'pointer':'/payload'}}];outputs=[{'name':'first','step':'a','path':'/value'},{'name':'second','step':'a','path':'/value'},{'name':'missing','step':'a','path':'/absent'}]
  w=self.raw(steps,outputs);h,m,vals=self.capture(w);r=m['entries'][0]['receipt'];self.assertEqual([x['status'] for x in r['named_outputs']],['AVAILABLE','OUTPUT_LIMIT','REFERENCE_FAILED']);self.assertNotIn('value_sha256',r['named_outputs'][1]);self.assertEqual(replay_named_outputs(m,h,w['request_id'],vals)['comparison'],'INCOMPLETE_NAMED_OUTPUT_MATCH')
 def test_rehashed_self_declared_projection(self):
  from evidence_manifest import replay_named_outputs
  w=self.raw();h,m,vals=self.capture(w);m=copy.deepcopy(m);entry=m['entries'][0];entry['receipt']['named_outputs'][0]['value_sha256']='0'*64;entry['entry_sha256']=digest({k:v for k,v in entry.items() if k!='entry_sha256'});m['head']=entry['entry_sha256']
  self.assertFalse(verify_manifest(m,m['head'])['authenticity_proven']);self.assertEqual(replay_named_outputs(m,m['head'],w['request_id'],vals)['comparison'],'DIFFERENT')
 def test_actual_stdio(self):
  from evidence_manifest import replay_named_outputs,read_json
  dest=self.root/'stdio-ledger.json';request={"id":1,"jsonrpc":"2.0","method":"tools/call","params":{"name":"pocket_execute","arguments":{"steps":STEPS,"mode":"execute","controls":{"outputs":OUTPUTS}}}}
  p=subprocess.run([sys.executable,str(Path(__file__).with_name('evidence_stdio.py')),'--evidence-log',str(dest)],input=(json.dumps(request)+'\n').encode(),capture_output=True,check=True,timeout=15)
  raw=json.loads(json.loads(p.stdout)['result']['content'][0]['text']);self.assertEqual(raw['evidence_status'],'RECORDED');h=raw['evidence_head_sha256'];m=read_json(dest)
  vals=[{'id':x['id'],'value':x['receipt']['result']} for x in raw['steps'] if x['receipt']['status']=='EXECUTED'];self.assertTrue(replay_named_outputs(m,h,raw['request_id'],vals)['complete_named_outputs_match'])
 def test_replay_cli_and_wrong_pin(self):
  from evidence_manifest import replay_named_outputs
  w=self.raw();h,m,vals=self.capture(w);out=replay_named_outputs(m,h,w['request_id'],vals);self.assertTrue(out['complete_named_outputs_match']);self.assertFalse(out['selector_intent_proven']);self.assertFalse(out['authenticity_proven'])
  bad=copy.deepcopy(vals);bad[0]['value']={'wrong':1};self.assertEqual(replay_named_outputs(m,h,w['request_id'],bad)['comparison'],'NOT_COMPARABLE')
  with self.assertRaises(Refused):replay_named_outputs(m,'0'*64,w['request_id'],vals)
  p=self.root/'values.json';p.write_text(json.dumps(vals));cmd=[sys.executable,str(Path(__file__).with_name('evidence_manifest.py')),'replay-named-outputs',str(self.path),'--expected-head',h,'--request-id',w['request_id'],'--result-json',str(p)]
  result=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(json.loads(result.stdout),out)
  p.write_text(json.dumps(bad));result=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(result.returncode,1)
if __name__=='__main__':unittest.main()

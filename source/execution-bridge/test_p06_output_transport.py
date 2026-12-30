import unittest,json,subprocess,sys,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
STEPS=[{'id':'a','route':'math.summary','arguments':{'values':[2,4,6]}},{'id':'b','route':'math.summary','arguments':{'values':[10,20]},'when':{'$ref':'a','path':'/mean','equals':999}}]
def request(outputs,mode='execute',extra=None):
 return {'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'steps':STEPS,'mode':mode,'controls':{'outputs':outputs,**(extra or {})}}}}
A={'name':'mean','step':'a','path':'/mean'};B={'name':'skipped','step':'b','path':'/mean'}
def cases():
 return [(request([B]),True,'WORKFLOW_EXECUTED','OUTPUTS_UNAVAILABLE'),(request([A,B]),False,'WORKFLOW_EXECUTED','OUTPUTS_PARTIAL'),(request([A]),False,'WORKFLOW_EXECUTED','OUTPUTS_COMPLETE'),(request([B],'plan'),False,'WORKFLOW_PLANNED',None),(request([B],extra={'max_new_steps':1}),False,'WORKFLOW_PAUSED','OUTPUTS_PENDING')]
class TestOutputTransport(unittest.TestCase):
 def test_actual_stdio_envelopes(self):
  seq=cases()
  p=subprocess.run([sys.executable,'-B',str(ROOT/'mcp_stdio.py')],input=''.join(json.dumps(x[0])+'\n' for x in seq),text=True,capture_output=True,check=True,timeout=15)
  rows=list(map(json.loads,p.stdout.splitlines()));self.assertEqual(len(rows),len(seq))
  for row,(_,flag,status,outstatus) in zip(rows,seq):
   with self.subTest(status=status,output=outstatus):
    r=row['result'];v=json.loads(r['content'][0]['text']);self.assertEqual(v['status'],status);self.assertEqual(v.get('output_status'),outstatus);self.assertIs(r['isError'],flag)
    self.assertFalse(v['production_write_authorized']);self.assertFalse(v['paid_call_authorized'])
if __name__=='__main__':unittest.main()

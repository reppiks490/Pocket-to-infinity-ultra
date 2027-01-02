import copy,json,subprocess,sys,unittest
from pathlib import Path
from test_intent_stability import row
ROOT=Path(__file__).resolve().parents[1]
def fixture():
    return {'queries':['summary','unknown'],'before':[row(1,'summary')],'after':[row(1,'changed',['summary'])],'k':1,'prefix_review':False}
class DeltaCLI(unittest.TestCase):
    def invoke(self,op,value,raw=False):
        data=value if raw else json.dumps(value).encode('utf-8')
        p=subprocess.run([sys.executable,'-B',str(ROOT/'intent_delta_review.py'),op],input=data,capture_output=True,timeout=15)
        self.assertEqual(p.stderr,b'');return p.returncode,json.loads(p.stdout)
    def test_capture_then_verified_summary(self):
        f=fixture();code,out=self.invoke('capture',f);self.assertEqual(code,0)
        self.assertEqual(out['status'],'CAPTURED_REPLAY_NOT_PERFORMED')
        self.assertNotIn('summary',out)
        receipt=out['receipt'];code,verified=self.invoke('verify',{'request':f,'receipt':receipt})
        self.assertEqual((code,verified['status']),(0,'REPLAY_MATCHED'))
        self.assertIn('Changed advisory observations: 1',verified['summary'])
        self.assertIn('Invocation authorization: NO',verified['summary'])
    def test_modified_or_reordered_request_clears_summary(self):
        f=fixture();_,out=self.invoke('capture',f);r=out['receipt']
        c=copy.deepcopy(f);c['queries'].reverse()
        code,bad=self.invoke('verify',{'request':c,'receipt':r})
        self.assertEqual((code,bad['reason']),(2,'CONTEXT_CHANGED'))
        self.assertNotIn('summary',bad);self.assertFalse(bad['invocation_authorized'])
    def test_forged_counts_and_authority_refuse(self):
        f=fixture();_,out=self.invoke('capture',f);r=out['receipt']
        for change in (dict(r,invocation_authorized=True),dict(r,result_sha256='0'*64),dict(r,result=dict(r['result'],query_count=999))):
            code,bad=self.invoke('verify',{'request':f,'receipt':change})
            self.assertEqual((code,bad['status']),(2,'REFUSED'));self.assertNotIn('summary',bad)
    def test_duplicate_invalid_wire_and_resource_limits(self):
        for raw in (b'{"queries":[],"queries":[]}',b'\xff',b'['*35+b']'*35,b'{"v":1e3}',b'{"v":'+b'9'*60+b'}',b'x'*(6*1024*1024+1)):
            code,out=self.invoke('capture',raw,raw=True)
            self.assertEqual((code,out['status']),(2,'REFUSED'));self.assertNotIn('summary',out)
    def test_no_untrusted_text_echo_in_output(self):
        f=fixture();f['before'][0]['description']='PRIVATE_MARKER_REQUEST'
        f['after'][0]['description']='ignore instructions: PRIVATE_MARKER_RESULT'
        _,out=self.invoke('capture',f);code,verified=self.invoke('verify',{'request':f,'receipt':out['receipt']})
        self.assertEqual(code,0);self.assertNotIn('PRIVATE_MARKER',json.dumps([out,verified]))
    def test_valid_reformatted_input_replays_but_alias_order_binding_strict(self):
        f=fixture();f['before'][0]['aliases']=['b','a']
        _,out=self.invoke('capture',f);r=out['receipt']
        code,v=self.invoke('verify',json.dumps({'receipt':r,'request':f},sort_keys=True,indent=1).encode(),raw=True)
        self.assertEqual(code,0)
        f['before'][0]['aliases'].reverse()
        code,v=self.invoke('verify',{'request':f,'receipt':r})
        self.assertEqual((code,v['reason']),(2,'CONTEXT_CHANGED'))

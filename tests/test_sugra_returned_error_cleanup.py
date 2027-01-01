"""Non-success returned responses must bind the same status after cleanup."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
import test_sugra_status_attribution as fixture

class ReturnedErrorCleanup(unittest.TestCase):
    def call(self,status,mutation=None,late=False):
        op=fixture_opener();r=op.open.return_value;r.status=200 if late else status
        def decode(_):r.status=status;return {'fixture':True}
        def close(*args):
            if mutation=='target':r.geturl.side_effect=None;r.geturl.return_value=m.BASE+'/other'
            elif mutation=='status':r.status=503 if status!=503 else 429
            elif mutation=='range':del r.headers['Content-Range']
            return False
        if mutation=='range':r.headers['Content-Range']='bytes 0-1/2'
        r.__exit__.side_effect=close
        with patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as exc:m.fetch('/fixture',False)
        self.assertEqual(exc.exception.code,1);self.assertEqual(reader.call_count,int(late));r.__exit__.assert_called_once()
        return json.loads(out.getvalue())
    def test_returned_status_and_target_mutations(self):
        for status in (206,429,503):
            for mutation in ('target','status'):
                with self.subTest(status=status,mutation=mutation):self.assertEqual(self.call(status,mutation),{'error_code':'INVALID_RESPONSE'})
        self.assertEqual(self.call(200,'range'),{'error_code':'INVALID_RESPONSE'})
    def test_late_observed_status_rebound(self):
        self.assertEqual(self.call(206,'target',late=True),{'error_code':'INVALID_RESPONSE'})
        self.assertEqual(self.call(206,late=True),{'error_code':'PARTIAL_RESPONSE','http_status':206})
    def test_stable_returned_status(self):
        self.assertEqual(self.call(429),{'error_code':'RATE_LIMITED','http_status':429})
    def test_unobserved_adapter_status_not_attributed(self):
        for stage in ('build','open','enter','read','exit'):
            with self.subTest(stage=stage):self.assertEqual(fixture.StatusAttribution.call(self,stage,m.ResponseRefused('RATE_LIMITED',429)),(1,{'error_code':'INVALID_RESPONSE'}))

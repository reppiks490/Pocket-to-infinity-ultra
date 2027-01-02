"""Do not publish injected or mutated statusless error labels."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
import test_sugra_status_attribution as fixture

class RefusalOrigin(unittest.TestCase):
    def test_unobserved_statusless_refusal(self):
        for stage in ('build','open','enter','read','exit'):
            for label in ('synthetic-private-fixture','EMPTY_RESPONSE',{'fixture':True}):
                with self.subTest(stage=stage,label=label):
                    self.assertEqual(fixture.StatusAttribution.call(self,stage,m.ResponseRefused(label)),
                                     (1,{'error_code':'INVALID_RESPONSE'}))
    def empty(self,mutate):
        op=fixture_opener();r=op.open.return_value
        r.headers['Content-Length']='0';r.length=0
        def cleanup(typ,err,tb):
            if mutate:err.code='synthetic-mutation'
            return False
        r.__exit__.side_effect=cleanup
        with patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response') as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as exc:m.fetch('/fixture',False)
        reader.assert_not_called();self.assertEqual(exc.exception.code,1)
        return json.loads(out.getvalue())
    def test_observed_refusal_mutated_in_cleanup(self):
        self.assertEqual(self.empty(True),{'error_code':'INVALID_RESPONSE'})
    def test_genuine_statusless_refusal(self):
        self.assertEqual(self.empty(False),{'error_code':'EMPTY_RESPONSE'})

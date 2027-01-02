"""Lengthless framing cannot silently acquire an incompatible known parser length."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
import test_sugra_response_framing as framing
import test_sugra_status_attribution as stages

class LengthlessReceipt(unittest.TestCase):
    def test_explicit_parser_length_before_adapter(self):
        for value in (0,10,True):
            with self.subTest(value=value):
                self.assertEqual(framing.DeclaredLength().call(lengths=(),before=value,after=None),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_lengthless_parser_mutation_during_decode(self):
        for value in (0,10,False):
            with self.subTest(value=value):
                self.assertEqual(framing.DeclaredLength().call(lengths=(),before=None,after=value),(1,{'error_code':'INVALID_RESPONSE'},1))
    def test_lengthless_parser_mutation_during_cleanup(self):
        op=fixture_opener();r=op.open.return_value;r.length=None
        def close(*args):r.length=0;return False
        r.__exit__.side_effect=close
        with patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',return_value={'fixture':True}),contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit):m.fetch('/fixture',False)
        self.assertEqual(json.loads(out.getvalue()),{'error_code':'INVALID_RESPONSE'})
    def test_actual_output_budget_and_injected_exception_separate(self):
        for stage in ('build','open','enter','read','exit'):
            with self.subTest(stage=stage):
                self.assertEqual(stages.StatusAttribution.call(self,stage,m.PayloadLimit()),(1,{'error_code':'INVALID_RESPONSE'}))
        from test_sugra_receipts import ConnectorReceipts
        code,value=ConnectorReceipts().fake({'value':'x'*9000})
        self.assertEqual((code,value['error_code']),(1,'OUTPUT_LIMIT'))
    def test_explicit_none_stays_adapter_owned(self):
        self.assertEqual(framing.DeclaredLength().call(lengths=(),before=None,after=None),(0,{'fixture':True},1))
    def test_standard_lengthless_parser_keeps_unknown_length(self):
        from http.client import HTTPResponse
        from unittest.mock import Mock
        sock=Mock();sock.makefile.return_value=io.BytesIO(b'HTTP/1.0 200 OK\r\nContent-Type: application/json\r\n\r\ntrue')
        with contextlib.closing(HTTPResponse(sock)) as reply:
            reply.begin();self.assertIsNone(m.declared_length(reply));self.assertIsNone(reply.length)
            m.verify_declared_length(reply,None)
            self.assertEqual(reply.read(),b'true')
            m.verify_declared_length(reply,None,consumed=True)

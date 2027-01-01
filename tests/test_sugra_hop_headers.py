"""Fake broker cannot nominate changed hop semantics or body metadata."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class HopHeaders(unittest.TestCase):
    def refusal(self,header,value,store):
        op=fixture_opener()
        def broker(req,*a,**kw):getattr(req,store)(header,value)
        with patch.object(m,'add_surrogate_to_request',side_effect=broker),patch.object(m.urllib.request,'build_opener',return_value=op) as transport,patch.object(m,'read_json_response',return_value={}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit):m.fetch('/fixture',True)
            self.assertEqual(json.loads(out.getvalue()),{'error_code':'REQUEST_CHANGED'})
            transport.assert_not_called();reader.assert_not_called()
    def test_hop_by_hop_controls(self):
        for header,value in [('Connection','Accept, Authorization'),('Proxy-Connection','keep-alive'),('Keep-Alive','timeout=1')]:
            for store in ('add_header','add_unredirected_header'):
                with self.subTest(header=header,store=store):self.refusal(header,value,store)
    def test_body_specific_metadata_on_bodyless_read(self):
        for header,value in [('Content-Range','bytes 0-1/2'),('Content-Encoding','gzip'),('Content-Type','application/json')]:
            for store in ('add_header','add_unredirected_header'):
                with self.subTest(header=header,store=store):self.refusal(header,value,store)
    def test_ordinary_credential_header_unchanged(self):
        op=fixture_opener()
        def broker(req,*a,**kw):req.add_unredirected_header('X-Fixture-Auth','synthetic')
        with patch.object(m,'add_surrogate_to_request',side_effect=broker),patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',return_value={'ok':True}),contextlib.redirect_stdout(io.StringIO()) as out:
            m.fetch('/fixture',True)
            self.assertEqual(json.loads(out.getvalue()),{'ok':True})

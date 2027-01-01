"""Credential adapter must not silently alter conditional/protocol read controls."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class ConditionalHeaders(unittest.TestCase):
    def assert_refused(self,field,store):
        op=fixture_opener()
        def broker(req,*a,**kw):getattr(req,store)(field,"synthetic")
        with patch.object(m,"add_surrogate_to_request",side_effect=broker),patch.object(m.urllib.request,"build_opener",return_value=op) as transport,patch.object(m,"read_json_response",return_value={}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit):m.fetch("/fixture",True)
            self.assertEqual(json.loads(out.getvalue()),{"error_code":"REQUEST_CHANGED"})
            transport.assert_not_called();reader.assert_not_called()
    def test_conditional_header_controls_in_each_store(self):
        for field in ("If-Match","If-None-Match","If-Modified-Since","If-Unmodified-Since"):
            for store in ("add_header","add_unredirected_header"):
                with self.subTest(field=field,store=store):self.assert_refused(field,store)
    def test_protocol_transfer_controls_in_each_store(self):
        for field in ("Expect","Upgrade","TE","Trailer"):
            for store in ("add_header","add_unredirected_header"):
                with self.subTest(field=field,store=store):self.assert_refused(field,store)
    def test_ordinary_credential_label_preserved(self):
        op=fixture_opener()
        def broker(req,*a,**kw):req.add_header("X-Fixture-Auth","synthetic")
        with patch.object(m,"add_surrogate_to_request",side_effect=broker),patch.object(m.urllib.request,"build_opener",return_value=op),patch.object(m,"read_json_response",return_value={"ok":True}),contextlib.redirect_stdout(io.StringIO()) as out:
            m.fetch("/fixture",True)
            self.assertEqual(json.loads(out.getvalue()),{"ok":True})
            self.assertEqual(op.open.call_args.args[0].get_header("X-fixture-auth"),"synthetic")

"""The broker must not alter retrieval/framing invariants; fake transport only."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class NonordinaryText(str):pass

class RequestContract(unittest.TestCase):
    def assert_refused(self,mutate):
        opener=fixture_opener()
        with patch.object(m,"add_surrogate_to_request",side_effect=lambda req,*a,**k:mutate(req)),patch.object(m.urllib.request,"build_opener",return_value=opener) as transport,patch.object(m,"read_json_response",return_value={}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:m.fetch("/fixture",auth=True)
            self.assertEqual(err.exception.code,1)
            self.assertEqual(json.loads(out.getvalue()),{"error_code":"REQUEST_CHANGED"})
            transport.assert_not_called();reader.assert_not_called()

    def test_response_negotiation_cannot_be_changed_or_duplicated(self):
        for mutate in (
            lambda r:r.add_header("Accept-Encoding","gzip"),
            lambda r:r.add_unredirected_header("Accept-Encoding","identity"),
            lambda r:r.remove_header("Accept-encoding"),
            lambda r:r.add_header("Accept","text/plain"),
            lambda r:r.add_unredirected_header("Accept","application/json"),
            lambda r:r.add_header("Accept-Encoding",NonordinaryText("identity")),
        ):
            with self.subTest(mutate=mutate):self.assert_refused(mutate)

    def test_request_framing_and_host_ambiguity_refused(self):
        for key,value in (("Content-Length","0"),("Transfer-Encoding","chunked"),("Range","bytes=0-3"),("If-Range","fixture")):
            with self.subTest(key=key):
                self.assert_refused(lambda r:r.add_header(key,value))
        def both(req):
            req.add_header("Host","sugra.ai")
            req.add_unredirected_header("Host","sugra.ai")
        self.assert_refused(both)

    def test_ordinary_synthetic_broker_header_and_exact_host_accepted(self):
        opener=fixture_opener()
        def broker(req,*args,**kwargs):
            req.add_header("Host","sugra.ai")
            req.add_unredirected_header("X-Fixture","synthetic")
        with patch.object(m,"add_surrogate_to_request",side_effect=broker),patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value={"ok":True}),contextlib.redirect_stdout(io.StringIO()) as out:
            m.fetch("/fixture",auth=True)
        self.assertEqual(json.loads(out.getvalue()),{"ok":True})
        req=opener.open.call_args.args[0]
        self.assertEqual(req.get_header("Accept-encoding"),"identity")
        self.assertEqual(req.get_header("Accept"),"application/json")
        self.assertEqual(req.get_header("X-fixture"),"synthetic")

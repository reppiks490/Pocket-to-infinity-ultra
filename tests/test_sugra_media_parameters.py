"""Explicit media parameters cannot contradict ordinary JSON negotiation."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class MediaParameters(unittest.TestCase):
    def check(self,label):
        op=fixture_opener();reply=op.open.return_value.__enter__.return_value
        reply.headers["Content-Type"]=label
        with patch.object(m.urllib.request,"build_opener",return_value=op),patch.object(m,"read_json_response",return_value={"fixture":True}) as read,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue()),read.call_count
    def test_malformed_and_duplicate_parameters_refuse(self):
        for label in ("application/json;","application/json; charset","application/json; charset=",
                      "application/json; charset=utf-8; CHARSET=utf-8","application/json; profile=\"unterminated",
                      "application/json; profile=a,b"):
            with self.subTest(label=label):self.assertEqual(self.check(label),(1,{"error_code":"INVALID_RESPONSE"},0))
    def test_conflicting_charset_refuses_before_adapter(self):
        for label in ("application/json; charset=iso-8859-1","application/problem+json; charset=\"utf-16\""):
            with self.subTest(label=label):self.assertEqual(self.check(label),(1,{"error_code":"UNSUPPORTED_CONTENT_TYPE"},0))
    def test_well_formed_utf8_and_opaque_parameters(self):
        for label in ('application/json; charset="UTF-8"','application/problem+json; profile="a;b"; charset=utf-8',
                      'application/json; profile=abc'):
            with self.subTest(label=label):self.assertEqual(self.check(label),(0,{"fixture":True},1))

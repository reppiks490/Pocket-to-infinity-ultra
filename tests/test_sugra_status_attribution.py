"""An adapter exception is not an observed HTTP status at transport open."""
import contextlib,io,json,unittest,urllib.error
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class StatusAttribution(unittest.TestCase):
    def call(self,stage,error):
        op=fixture_opener()
        build={"return_value":op}
        read={"return_value":{"fixture":True}}
        if stage=="build":build={"side_effect":error}
        elif stage=="open":op.open.side_effect=error
        elif stage=="enter":op.open.return_value.__enter__.side_effect=error
        elif stage=="read":read={"side_effect":error}
        elif stage=="exit":op.open.return_value.__exit__.side_effect=error
        with patch.object(m.urllib.request,"build_opener",**build),patch.object(m,"read_json_response",**read),contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue())
    def error(self):return urllib.error.HTTPError("https://example.invalid/fixture",429,"fixture",None,io.BytesIO(b"synthetic"))
    def test_http_status_only_at_transport_open(self):
        for stage in ("build","enter","read","exit"):
            with self.subTest(stage=stage):self.assertEqual(self.call(stage,self.error()),(1,{"error_code":"INVALID_RESPONSE"}))
        self.assertEqual(self.call("open",self.error()),(1,{"http_status":429,"error_code":"RATE_LIMITED"}))
    def test_redirect_label_only_at_transport_open(self):
        for stage in ("build","read","exit"):
            with self.subTest(stage=stage):self.assertEqual(self.call(stage,m.RedirectRefused("fixture")),(1,{"error_code":"INVALID_RESPONSE"}))
        self.assertEqual(self.call("open",m.RedirectRefused("fixture")),(1,{"error_code":"REDIRECT_REFUSED"}))
    def test_success_preserved(self):
        self.assertEqual(self.call("none",None),(0,{"fixture":True}))

"""Conservative explicit encoding policy; fake transport/adapter only."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class ContentEncoding(unittest.TestCase):
    def call(self,encodings=(),change=None,suppress=False):
        opener=fixture_opener();context=opener.open.return_value
        context.__exit__.return_value=suppress
        reply=context.__enter__.return_value
        for v in encodings:reply.headers["Content-Encoding"]=v
        reply.headers["Content-Length"]="4";reply.length=4
        def decode(_):
            reply.length=0
            if change is not None:
                if "Content-Encoding" in reply.headers:del reply.headers["Content-Encoding"]
                if change!="ABSENT":reply.headers["Content-Encoding"]=change
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",auth=False);code=0
            except SystemExit as exc:code=exc.code
        return code,json.loads(out.getvalue()),reader.call_count
    def test_nonidentity_encoding_refuses_before_adapter(self):
        for e in ("gzip","br","deflate","identity, gzip",""):
            with self.subTest(encoding=e):
                self.assertEqual(self.call((e,)),(1,{"error_code":"UNSUPPORTED_CONTENT_ENCODING"},0))
        self.assertEqual(self.call(("gzip",),suppress=True),(1,{"error_code":"INVALID_RESPONSE"},0))
    def test_duplicate_or_changed_encoding_no_success(self):
        cases=[(("identity","identity"),None,"INVALID_RESPONSE",0),
               (("identity",),"gzip","UNSUPPORTED_CONTENT_ENCODING",1),
               ((),"identity","INVALID_RESPONSE",1),
               (("identity",),"ABSENT","INVALID_RESPONSE",1)]
        for enc,change,code,n in cases:
            with self.subTest(enc=enc,change=change):
                self.assertEqual(self.call(enc,change=change),(1,{"error_code":code},n))
    def test_explicit_identity_and_legacy_absence_preserved(self):
        for values in ((),("identity",),(" IDENTITY\t",)):
            self.assertEqual(self.call(values),(0,{"fixture":True},1))

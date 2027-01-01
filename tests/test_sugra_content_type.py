"""Explicit non-JSON or unstable response media labels cannot certify receipt."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class ContentType(unittest.TestCase):
    def call(self,values=(),change=None):
        op=fixture_opener();reply=op.open.return_value.__enter__.return_value
        for v in values:reply.headers["Content-Type"]=v
        def decode(_):
            if change is not None:
                if "Content-Type" in reply.headers:del reply.headers["Content-Type"]
                if change!="ABSENT":reply.headers["Content-Type"]=change
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=op),patch.object(m,"read_json_response",side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue()),reader.call_count
    def test_explicit_non_json_refuses_before_adapter(self):
        for v in ("text/html","text/plain","application/octet-stream","", "application/json, text/html"):
            with self.subTest(v=v):self.assertEqual(self.call((v,)),(1,{"error_code":"UNSUPPORTED_CONTENT_TYPE"},0))
        self.assertEqual(self.call(("application/json","application/json")),(1,{"error_code":"INVALID_RESPONSE"},0))
    def test_changed_content_type_cannot_publish(self):
        for vals,new,error in [(("application/json",),"text/html","UNSUPPORTED_CONTENT_TYPE"),
                               (("application/json",),"ABSENT","INVALID_RESPONSE"),
                               ((),"application/json","INVALID_RESPONSE"),
                               (("application/json",),"application/problem+json","INVALID_RESPONSE")]:
            with self.subTest(new=new):self.assertEqual(self.call(vals,new),(1,{"error_code":error},1))
    def test_json_vendor_and_legacy_absence_preserved(self):
        for values in ((),(" application/json; charset=utf-8 ",),("Application/problem+json",)):
            self.assertEqual(self.call(values),(0,{"fixture":True},1))
if __name__=="__main__":unittest.main()

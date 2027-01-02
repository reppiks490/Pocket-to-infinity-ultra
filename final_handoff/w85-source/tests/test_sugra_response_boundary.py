"""Fake transport only: partial, unexpected and stale target response controls."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class ResponseBoundary(unittest.TestCase):
    def result(self,status=200,headers=None,other_url=None,mutate=False):
        opener=fixture_opener()
        response=opener.open.return_value.__enter__.return_value
        response.status=status
        for key,value in (headers or {}).items():response.headers[key]=value
        if other_url is not None:response.geturl.side_effect=None;response.geturl.return_value=other_url
        def decode(_):
            if mutate:response.status=206
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=decode) as adapter,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",auth=False);code=0
            except SystemExit as err:code=err.code
        self.assertEqual(opener.open.call_count,1)
        opener.open.return_value.__exit__.assert_called_once()
        return code,json.loads(out.getvalue()),adapter.call_count
    def test_complete_exact_target(self):
        self.assertEqual(self.result(),(0,{"fixture":True},1))
    def test_partial_status_and_content_range_refuse_before_decode(self):
        for status,headers in [(206,None),(200,{"Content-Range":"bytes 0-3/10"})]:
            code,result,calls=self.result(status,headers)
            self.assertEqual((code,result.get("error_code"),calls),(1,"PARTIAL_RESPONSE",0))
    def test_noncomplete_status_and_rate_limit_no_retry(self):
        for status,expected in [(202,"HTTP_ERROR"),(204,"HTTP_ERROR"),(429,"RATE_LIMITED"),(True,"INVALID_RESPONSE")]:
            code,result,calls=self.result(status)
            self.assertEqual((code,result.get("error_code"),calls),(1,expected,0))
    def test_stale_or_changed_target_refuses_before_decode(self):
        code,result,calls=self.result(other_url="https://example.invalid/fixture")
        self.assertEqual((code,result.get("error_code"),calls),(1,"RESPONSE_TARGET_CHANGED",0))
    def test_adapter_mutation_never_publishes_payload(self):
        code,result,calls=self.result(mutate=True)
        self.assertEqual((code,result.get("error_code"),calls),(1,"PARTIAL_RESPONSE",1))
        self.assertNotIn("fixture",result)

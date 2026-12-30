import contextlib,importlib.util,io,json,pathlib,sys,types,unittest,urllib.error
from unittest.mock import patch,MagicMock
ROOT=pathlib.Path(__file__).resolve().parents[1]
with patch.dict(sys.modules,{"dynamic_credentials":types.SimpleNamespace(add_surrogate_to_request=lambda *a,**k:None,read_json_response=lambda r:None)}):
    spec=importlib.util.spec_from_file_location("sugra_fixture",ROOT/"connectors/sugra/bin/sugra.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ConnectorReceipts(unittest.TestCase):
    def fake(self,value=None,error=None):
        opener=MagicMock()
        if error: opener.open.side_effect=error
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value=value),contextlib.redirect_stdout(io.StringIO()) as out:
            try: m.fetch("/fixture",auth=False); code=0
            except SystemExit as e: code=e.code
        self.assertEqual(opener.open.call_count,1)
        return code,json.loads(out.getvalue())
    def test_small_success(self):
        self.assertEqual(self.fake({"data":[1]}),(0,{"data":[1]}))
    def test_oversized_valid_structured_refusal(self):
        code,value=self.fake({"data":"x"*9000})
        self.assertEqual(code,1);self.assertEqual(value["error_code"],"OUTPUT_LIMIT")
        self.assertNotIn("data",value)
    def test_http_error_no_raw_payload(self):
        err=urllib.error.HTTPError("https://example.invalid/fixture",429,"fixture",None,io.BytesIO(b"private fixture marker"))
        code,value=self.fake(error=err)
        self.assertEqual(code,1);self.assertEqual(value["http_status"],429)
        self.assertNotIn("body",value)
if __name__=="__main__": unittest.main()

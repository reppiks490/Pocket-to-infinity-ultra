"""Malformed notification and content type labels cannot certify a reply."""
import json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class ProtocolLabels(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def call(self,*frames):
        wire=b"\n".join(json.dumps(f).encode() for f in frames)
        with patch.object(pocket,"APP",self.app),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,wire,b"")):
            return pocket.mcp_call("fixture",{})
    def reply(self,**kw):
        return {"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":True},**kw}}
    def test_bad_notification_names_refuse_before_or_after_result(self):
        for method in (""," ","fixture\n","fixture\x00","a"*4097,"é"*2049):
            note={"jsonrpc":"2.0","method":method}
            for frames in ((note,self.reply()),(self.reply(),note)):
                with self.subTest(length=len(method)):
                    with self.assertRaises(pocket.Refusal) as err:self.call(*frames)
                    self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_bad_content_type_never_certifies_structured_result(self):
        for label in (None,False,1,[],{},""," ","bad\x00","x"*4097):
            with self.subTest(type=type(label).__name__):
                with self.assertRaises(pocket.Refusal) as err:
                    self.call(self.reply(content=[{"type":label,"text":"fixture"}]))
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_supported_and_opaque_well_typed_positive(self):
        self.assertEqual(self.call({"jsonrpc":"2.0","method":"notifications/progress","params":{"n":1}},self.reply(content=[{"type":"image","data":"synthetic"},{"text":"human summary"}])),{"ok":True})
if __name__=="__main__":unittest.main()

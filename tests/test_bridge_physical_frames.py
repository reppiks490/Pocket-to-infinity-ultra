"""Physical LF/CRLF frame boundaries; mocked bridge only."""
import json,pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket

def frame(i,value):
    return json.dumps({"jsonrpc":"2.0","id":i,"result":value},separators=(",",":")).encode()
class PhysicalFrames(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir()
        (self.app/"MCPLaunch.py").write_text("# inert")
        self.init=frame(1,{"protocolVersion":"2025-06-18"})
        self.valid=frame(2,{"structuredContent":{"ok":True}})
        self.note=b'{"jsonrpc":"2.0","method":"notifications/message"}'
    def call(self,data):
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,data,b"")):
            return pocket.mcp_call("fixture",{})
    def test_bare_cr_is_not_a_frame_separator(self):
        for bad in (self.init+b"\r"+self.valid,self.note+b"\r"+self.valid,
                    self.valid+b"\r",self.init+b"\r\r\n"+self.valid):
            with self.subTest(length=len(bad)):
                with self.assertRaises(pocket.Refusal) as err:self.call(bad)
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_lf_crlf_and_final_eof_legacy_positive(self):
        for sep in (b"\n",b"\r\n"):
            for tail in (b"",sep):
                with self.subTest(sep=sep,tail=tail):
                    self.assertEqual(self.call(sep+self.init+sep+sep+self.note+sep+self.valid+tail),{"ok":True})
        self.assertEqual(self.call(self.valid),{"ok":True})
    def test_escaped_cr_in_value_is_not_physical_boundary(self):
        msg=frame(2,{"structuredContent":{"fixture":"a\rb"}})
        self.assertEqual(self.call(msg+b"\r\n"),{"fixture":"a\rb"})

"""Known terminal bridge failures stop parsing further untrusted frames."""
import json,pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket
REPLY=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"answer":1}}}'
NOTICE=b'{"jsonrpc":"2.0","method":"notifications/progress","params":{}}'
class TerminalRefusal(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def call(self,code,stdout):
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],code,stdout,b"")):
            return pocket.mcp_call("fixture",{})
    def test_nonzero_child_does_not_parse_output(self):
        with patch.object(pocket,"strict_bridge_json",wraps=pocket.strict_bridge_json) as parse:
            with self.assertRaises(pocket.Refusal) as e:self.call(7,REPLY)
            self.assertEqual(e.exception.code,"BRIDGE_FAILED")
            parse.assert_not_called()
    def test_duplicate_reply_stops_before_later_output(self):
        with patch.object(pocket,"strict_bridge_json",wraps=pocket.strict_bridge_json) as parse:
            with self.assertRaises(pocket.Refusal) as e:self.call(0,b"\n".join([REPLY,REPLY,NOTICE]))
            self.assertEqual(e.exception.code,"BRIDGE_FAILED")
            self.assertEqual(parse.call_count,2)
        with patch.object(pocket,"strict_bridge_json",wraps=pocket.strict_bridge_json) as parse:
            with self.assertRaises(pocket.Refusal) as e:self.call(0,b"\n".join([b'{"jsonrpc":"2.0","id":2,"error":{"code":-1}}',NOTICE]))
            self.assertEqual(e.exception.code,"BRIDGE_FAILED")
            self.assertEqual(parse.call_count,1)
    def test_notification_and_unique_success_remain(self):
        self.assertEqual(self.call(0,b"\n".join([NOTICE,REPLY,NOTICE])),{"answer":1})

"""Bound physical frame counts before allocating the split list."""
import json,pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket
class BridgeFrameBudget(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
        self.reply=json.dumps({"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":True}}}).encode()
    def call(self,wire):
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,wire,b"")):
            return pocket.mcp_call("fixture",{})
    def test_non_json_whitespace_not_silently_ignored(self):
        for bad in (b"\x0b",b"\x0c",b" \t\x0b"):
            with self.subTest(raw=bad):
                with self.assertRaises(pocket.Refusal) as err:self.call(bad+b"\n"+self.reply)
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_frame_budget_includes_blank_and_notification_lines(self):
        with patch.object(pocket,"MAX_BRIDGE_FRAMES",3,create=True):
            note=b'{"jsonrpc":"2.0","method":"notifications/message"}'
            for wire in (b"\n"*3+self.reply, (note+b"\n")*3+self.reply):
                with self.subTest(length=len(wire)):
                    with self.assertRaises(pocket.Refusal) as err:self.call(wire)
                    self.assertEqual(err.exception.code,"OUTPUT_LIMIT")
    def test_exact_budget_and_valid_whitespace(self):
        with patch.object(pocket,"MAX_BRIDGE_FRAMES",3,create=True):
            for tail in (b"",b"\n"):
                self.assertEqual(self.call(b" \t\n\r\n"+self.reply+tail),{"ok":True})

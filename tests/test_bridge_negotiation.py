"""Synthetic explicit initialization transcript checks; no actual bridge."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import pocket

def frame(i,result):
    return {"jsonrpc":"2.0","id":i,"result":result}

def wire(frames):
    return b"\n".join(json.dumps(v,separators=(",",":")).encode() for v in frames)

class ExplicitNegotiation(unittest.TestCase):
    def call(self,frames):
        with tempfile.TemporaryDirectory() as root:
            base=Path(root);app=base/"app";app.mkdir();(app/"MCPLaunch.py").write_text("# inert, never run")
            with patch.object(pocket,"ROOT",base),patch.object(pocket,"APP",app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,wire(frames),b"")):
                return pocket.mcp_call("fixture",{})

    def setUp(self):
        self.result=frame(2,{"structuredContent":{"ok":True}})
        self.init=frame(1,{"protocolVersion":"2025-06-18"})

    def test_explicit_other_version_or_invalid_version_refused(self):
        for p in [{"protocolVersion":"2024-11-05"},{"protocolVersion":None},{"protocolVersion":True},{}]:
            with self.subTest(p=p):
                with self.assertRaises(pocket.Refusal) as e:self.call([frame(1,p),self.result])
                self.assertEqual(e.exception.code,"BRIDGE_FAILED")

    def test_explicit_initialization_after_call_cannot_certify(self):
        with self.assertRaises(pocket.Refusal) as e:self.call([self.result,self.init])
        self.assertEqual(e.exception.code,"BRIDGE_FAILED")

    def test_expected_version_and_legacy_absence_remain_distinct(self):
        self.assertEqual(self.call([self.init,self.result]),{"ok":True})
        self.assertEqual(self.call([self.result]),{"ok":True})
        # The legacy path does not demonstrate negotiated protocol support.
        note={"jsonrpc":"2.0","method":"notifications/message","params":{"data":"inert"}}
        self.assertEqual(self.call([note,self.init,note,self.result]),{"ok":True})

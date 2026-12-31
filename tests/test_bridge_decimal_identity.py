"""Prevent lossy numeric conversion from certifying an exact bridge receipt."""
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import pocket

def response(value):
    return b'{"jsonrpc":"2.0","id":2,"result":'+value+b'}'

class BridgeDecimalIdentity(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name);self.app=self.root/"app";self.app.mkdir()
        (self.app/"MCPLaunch.py").write_text("# inert")
    def call(self,value):
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,response(value),b"")):
            return pocket.mcp_call("fixture",{})
    def test_lossy_decimal_in_structured_reply_refused(self):
        for number in (b"1e-999",b"1.0000000000000001",b"9007199254740993.0",b"-1e-999"):
            with self.subTest(number=number):
                with self.assertRaises(pocket.Refusal) as err:
                    self.call(b'{"structuredContent":{"value":'+number+b'}}')
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_dual_representation_cannot_mask_lossy_decimal(self):
        for raw,structured in (("1e-999","0.0"),("1.0000000000000001","1.0"),("9007199254740993.0","9007199254740992.0")):
            content=json.dumps([{"type":"text","text":'{"value":'+raw+'}'}]).encode()
            with self.subTest(raw=raw):
                with self.assertRaises(pocket.Refusal) as err:
                    self.call(b'{"structuredContent":{"value":'+structured.encode()+b'},"content":'+content+b'}')
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_legacy_json_text_also_refuses_loss_and_preserves_small_nonzero(self):
        content=json.dumps({"content":[{"type":"text","text":'{"value":1e-999}'}]}).encode()
        with self.assertRaises(pocket.Refusal) as err:self.call(content)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")
        for raw,value in ((b"1e-100",1e-100),(b"0.1",0.1),(b"1.00",1.0),(b"-0.0",-0.0)):
            with self.subTest(raw=raw):
                actual=self.call(b'{"structuredContent":{"value":'+raw+b'}}')
                self.assertEqual(json.dumps(actual),json.dumps({"value":value}))

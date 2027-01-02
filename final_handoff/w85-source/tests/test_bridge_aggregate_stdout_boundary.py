"""Receive envelope independently enforces typed bounded aggregate bytes."""
import pathlib,subprocess,tempfile,unittest,json
from unittest.mock import patch
import pocket
class AggregateStdoutBoundary(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/'app';self.app.mkdir();(self.app/'MCPLaunch.py').write_text('# inert')
        self.reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
    def call(self,wire,returncode=0):
        with patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket,'bounded_bridge',return_value=subprocess.CompletedProcess([],returncode,wire,b'')):
            return pocket.mcp_call('fixture',{})
    def test_oversized_aggregate_with_individually_small_frames_refuses_before_parse(self):
        raw=b' '*600+b'\n'+b' '*600+b'\n'+self.reply
        with patch.object(pocket.core,'LIMIT',1024),patch.object(pocket,'strict_bridge_json',wraps=pocket.strict_bridge_json)as parse:
            with self.assertRaises(pocket.Refusal)as e:self.call(raw)
            self.assertEqual(e.exception.code,'OUTPUT_LIMIT');parse.assert_not_called()
    def test_typed_completion_shape(self):
        for rc,wire in ((False,self.reply),(0,self.reply.decode()),(0,bytearray(self.reply)),(0,None)):
            with self.subTest(type=type(wire).__name__,rc=rc),self.assertRaises(pocket.Refusal)as e:self.call(wire,rc)
            self.assertEqual(e.exception.code,'INVALID_RESPONSE')
    def test_exact_aggregate_boundary_and_nonzero_exit(self):
        with patch.object(pocket.core,'LIMIT',1024):
            self.assertEqual(self.call(b' '*(1024-len(self.reply)-1)+b'\n'+self.reply),{'ok':True})
        with self.assertRaises(pocket.Refusal)as e:self.call(self.reply,1)
        self.assertEqual(e.exception.code,'BRIDGE_FAILED')

"""Aggregate UTF-8 scalar bytes must be bounded before request serialization."""
import pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket
class BridgeTextBudget(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def test_aggregate_raw_utf8_keys_and_values(self):
        with patch.object(pocket,"MAX_BRIDGE_TEXT_BYTES",6,create=True):
            pocket.validate_bridge_data({"é":"😀"})
            with self.assertRaises(ValueError):pocket.validate_bridge_data({"é":"😀x"})
    def test_large_request_refused_before_serialization_or_launch(self):
        with patch.object(pocket,"MAX_BRIDGE_TEXT_BYTES",512,create=True),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{}}}',b"")) as launch,patch.object(pocket.json,"dumps",wraps=pocket.json.dumps) as serialize:
            with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call("fixture",{"x":["é"*200,"é"*200]})
            self.assertEqual(err.exception.code,"INPUT_LIMIT");serialize.assert_not_called();launch.assert_not_called()
    def test_response_scalar_bound_and_positive(self):
        with patch.object(pocket,"MAX_BRIDGE_TEXT_BYTES",30,create=True):
            self.assertEqual(pocket.strict_bridge_json(b'{"data":"ok"}'),{"data":"ok"})
            with self.assertRaises(pocket.Refusal) as err:pocket.strict_bridge_json(b'{"data":"'+b'x'*31+b'"}')
            self.assertEqual(err.exception.code,"INVALID_RESPONSE")

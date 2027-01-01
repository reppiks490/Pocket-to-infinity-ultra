"""Byte cap alone does not bound JSON node traversal."""
import json,pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket
class BridgeNodes(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def call(self,arguments,result):
        wire=json.dumps({"jsonrpc":"2.0","id":2,"result":{"structuredContent":result}}).encode()
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,wire,b"")) as launch:
            return pocket.mcp_call("fixture",arguments)
    def test_wide_request_refuses_before_launch(self):
        with patch.object(pocket,"MAX_BRIDGE_JSON_NODES",100,create=True),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{}}}',b"")) as launch:
            with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call("fixture",{"x":[0]*101})
            self.assertEqual(err.exception.code,"INPUT_INVALID");launch.assert_not_called()
    def test_wide_response_refuses_before_publication(self):
        with patch.object(pocket,"MAX_BRIDGE_JSON_NODES",100,create=True):
            with self.assertRaises(pocket.Refusal) as err:self.call({},{"x":[0]*101})
            self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_dict_keys_count_and_exact_bound(self):
        with patch.object(pocket,"MAX_BRIDGE_JSON_NODES",5,create=True):
            pocket.validate_bridge_data({"a":1,"b":2})
            with self.assertRaises(ValueError):pocket.validate_bridge_data({"a":1,"b":2,"c":3})

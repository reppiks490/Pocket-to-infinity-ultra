"""Malformed direct tools/call shape cannot cross mock subprocess boundary."""
import json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class RequestShape(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
        self.reply=subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}',b"")
    def test_tool_name_requires_nonblank_scalar_identity(self):
        for name in (3,True,None,"","  ","fixture\x00","fixture\n","a"*4097):
            with self.subTest(type=type(name).__name__),patch.object(pocket,"APP",self.app),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"bounded_bridge",return_value=self.reply) as bridge:
                with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call(name,{})
                self.assertEqual(err.exception.code,"INPUT_INVALID");bridge.assert_not_called()
    def test_arguments_must_be_json_object(self):
        for args in (None,True,3,"text",[],["x"]):
            with self.subTest(type=type(args).__name__),patch.object(pocket,"APP",self.app),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"bounded_bridge",return_value=self.reply) as bridge:
                with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call("fixture.read",args)
                self.assertEqual(err.exception.code,"INPUT_INVALID");bridge.assert_not_called()
    def test_valid_object_name_and_arguments_preserved(self):
        with patch.object(pocket,"APP",self.app),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"bounded_bridge",return_value=self.reply) as bridge:
            self.assertEqual(pocket.mcp_call("fixture.read",{"x":[1,None,"é"]}),{"ok":True})
            wire=bridge.call_args.args[3]
            self.assertEqual(json.loads(wire.splitlines()[2])["params"],{"name":"fixture.read","arguments":{"x":[1,None,"é"]}})
if __name__=="__main__":unittest.main()

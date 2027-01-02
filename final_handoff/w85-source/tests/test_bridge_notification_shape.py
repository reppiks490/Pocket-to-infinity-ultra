"""Synthetic JSON-RPC notification shape before a correlated reply."""
import json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class NotificationShape(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
        self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def call(self,note,after=False):
        result={"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"fixture":True}}}
        frames=[result,note] if after else [note,result]
        data="".join(json.dumps(f)+"\n" for f in frames).encode()
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,data,b"")):
            return pocket.mcp_call("fixture",{})
    def test_scalar_notification_params_refuse_before_or_after_reply(self):
        for value in (None,False,1,"bad"):
            for after in (False,True):
                with self.subTest(value=value,after=after):
                    with self.assertRaises(pocket.Refusal) as err:
                        self.call({"jsonrpc":"2.0","method":"notifications/message","params":value},after)
                    self.assertEqual(err.exception.code,"INVALID_RESPONSE")
    def test_absent_object_or_array_notification_params_still_accept(self):
        base={"jsonrpc":"2.0","method":"notifications/message"}
        for note in (base,{**base,"params":{}},{**base,"params":[]},{**base,"params":{"fixture":True}}):
            with self.subTest(note=note):
                self.assertEqual(self.call(note),{"fixture":True})
if __name__=="__main__":unittest.main()

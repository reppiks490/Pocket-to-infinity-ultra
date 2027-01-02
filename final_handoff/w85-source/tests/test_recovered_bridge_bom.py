import unittest,json
import pocket
import test_bridge_bounds as fixture
class RecoveredBridgeBom(unittest.TestCase):
    setUp=fixture.BridgeBound.setUp
    fake_reply=fixture.BridgeBound.fake_reply
    def test_bom_json_shaped_not_human_summary(self):
        for raw in ('\ufeff{"ok":false}',' \ufeff {"ok":true}','\ufeff[1]'):
            reply=json.dumps({'jsonrpc':'2.0','id':2,'result':{'structuredContent':{'ok':True},'content':[{'type':'text','text':raw}]}}).encode()
            with self.assertRaises(pocket.Refusal):self.fake_reply(reply)
    def test_plain_summary(self):
        reply=json.dumps({'jsonrpc':'2.0','id':2,'result':{'structuredContent':{'ok':True},'content':[{'type':'text','text':'\ufeff summary'}]}}).encode()
        self.assertEqual(self.fake_reply(reply),{'ok':True})

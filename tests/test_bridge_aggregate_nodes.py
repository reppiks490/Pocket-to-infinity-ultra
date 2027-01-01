"""All received frames and nested JSON text share a traversal budget."""
import json,subprocess,unittest
from unittest.mock import patch
import pocket
import test_bridge_json_node_budget as fixtures
def count(x):
    if isinstance(x,dict):return 1+sum(1+count(v) for v in x.values())
    if isinstance(x,list):return 1+sum(map(count,x))
    return 1
class AggregateNodes(unittest.TestCase):
    setUp=fixtures.BridgeNodes.setUp
    def call(self,frames,budget):
        wire=b'\n'.join(json.dumps(f).encode() for f in frames)
        with patch.object(pocket,'ROOT',self.root),patch.object(pocket,'APP',self.app),patch.object(pocket,'MAX_BRIDGE_RESPONSE_NODES',budget,create=True),patch.object(pocket,'bounded_bridge',return_value=subprocess.CompletedProcess([],0,wire,b'')):
            return pocket.mcp_call('fixture',{})
    def test_notifications_charge_before_later_result(self):
        notice={'jsonrpc':'2.0','method':'fixture','params':[0]*40}
        reply={'jsonrpc':'2.0','id':2,'result':{'structuredContent':{}}}
        frames=[notice,notice,reply];total=sum(map(count,frames))
        self.assertEqual(self.call(frames,total),{})
        with self.assertRaises(pocket.Refusal) as err:self.call(frames,total-1)
        self.assertEqual(err.exception.code,'INVALID_RESPONSE')
    def test_nested_json_text_reparse_charged(self):
        payload={'items':[0]*30}
        reply={'jsonrpc':'2.0','id':2,'result':{'structuredContent':payload,'content':[{'type':'text','text':json.dumps(payload)}]}}
        total=count(reply)+count(payload)
        self.assertEqual(self.call([reply],total),payload)
        with self.assertRaises(pocket.Refusal) as err:self.call([reply],total-1)
        self.assertEqual(err.exception.code,'INVALID_RESPONSE')

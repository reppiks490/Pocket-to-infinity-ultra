"""Wire size admission must precede full request serialization."""
import json,random,subprocess,unittest
from unittest.mock import patch
import pocket
import test_bridge_numeric_budget as f

class BridgeRequestWire(unittest.TestCase):
    setUp=f.BridgeNumericBudget.setUp
    def preflight_refusal(self,value):
        with patch.object(pocket,'ROOT',self.root),patch.object(pocket,'APP',self.app),patch.object(pocket.core,'LIMIT',1024),patch.object(pocket,'bounded_bridge') as launch,patch.object(pocket.json,'dumps',wraps=pocket.json.dumps) as serialize:
            with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call('fixture',{'value':value})
            self.assertEqual(err.exception.code,'INPUT_LIMIT');serialize.assert_not_called();launch.assert_not_called()
    def test_aggregate_legal_integers_over_wire_cap(self):
        self.preflight_refusal([10**100]*12)
    def test_escape_expansion_refused_before_full_encoder(self):
        self.preflight_refusal('😀'*200)
        self.preflight_refusal('\x00'*200)
    def test_independent_exact_wire_oracle(self):
        rng=random.Random(5205);leaves=[None,True,False,0,-1,10**100,-10**100,1e100,-0.0,'','é','😀','\x00\n\t"\\','a'*16500]
        def value(depth):
            if not depth or rng.randrange(3)==0:return rng.choice(leaves)
            if rng.randrange(2):return [value(depth-1) for _ in range(rng.randrange(4))]
            return {rng.choice(('a','é','😀','\x00'))+str(i):value(depth-1) for i in range(rng.randrange(4))}
        for _ in range(120):
            msgs=[{'x':value(3)},{'z':value(3)}];expected=sum(len(json.dumps(m,allow_nan=False).encode())+1 for m in msgs)
            self.assertEqual(pocket.admit_bridge_request_wire(msgs,expected),expected)
            with self.assertRaises(pocket.BridgeWireBudget):pocket.admit_bridge_request_wire(msgs,expected-1)
    def test_exact_message_boundary_and_one_byte_under(self):
        reply=subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{}}}',b'')
        args={'mixed':['é😀\x00',10**200,False,None]}
        with patch.object(pocket,'ROOT',self.root),patch.object(pocket,'APP',self.app),patch.object(pocket,'bounded_bridge',return_value=reply) as launch:
            self.assertEqual(pocket.mcp_call('fixture',args),{});size=len(launch.call_args.args[3]);launch.reset_mock()
            with patch.object(pocket.core,'LIMIT',size):self.assertEqual(pocket.mcp_call('fixture',args),{})
            launch.reset_mock()
            with patch.object(pocket.core,'LIMIT',size-1),patch.object(pocket.json,'dumps',wraps=pocket.json.dumps) as encode:
                with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call('fixture',args)
                self.assertEqual(e.exception.code,'INPUT_LIMIT');encode.assert_not_called();launch.assert_not_called()

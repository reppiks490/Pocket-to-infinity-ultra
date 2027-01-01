"""Typed equality without full canonical serialization; bound published wire."""
import json,random,subprocess,unittest
from unittest.mock import patch
import pocket
import test_bridge_numeric_budget as f
class ResultWire(unittest.TestCase):
    setUp=f.BridgeNumericBudget.setUp
    def call(self,payload,cap=800):
        wire=json.dumps({'jsonrpc':'2.0','id':2,'result':payload},ensure_ascii=False,separators=(',',':')).encode()
        with patch.object(pocket,'ROOT',self.root),patch.object(pocket,'APP',self.app),patch.object(pocket.core,'LIMIT',cap),patch.object(pocket,'bounded_bridge',return_value=subprocess.CompletedProcess([],0,wire,b''))as launch:
            return pocket.mcp_call('fixture',{})
    def test_raw_small_unicode_result_that_expands_past_publication_cap(self):
        value={'value':'😀'*100}
        self.assertLess(len(json.dumps(value,ensure_ascii=False).encode()),800)
        with self.assertRaises(pocket.Refusal)as err:self.call({'structuredContent':value})
        self.assertEqual(err.exception.code,'OUTPUT_LIMIT')
        self.assertEqual(self.call({'structuredContent':{'value':'😀'*10}}),{'value':'😀'*10})
    def test_strict_decoder_does_not_reserialize_whole_frame(self):
        with patch.object(pocket.json,'dumps',wraps=pocket.json.dumps)as encode:
            self.assertEqual(pocket.strict_bridge_json(b'{"unicode":"\xc3\xa9","n":1.0}'),{'unicode':'é','n':1.0});encode.assert_not_called()
    def test_typed_equality_matches_prior_canonical_oracle(self):
        rng=random.Random(5417);leaf=[None,True,False,0,1,-1,0.0,-0.0,1.0,1e-100,'é','😀','']
        def gen(n):
            if not n or rng.randrange(3)==0:return rng.choice(leaf)
            if rng.randrange(2):return [gen(n-1)for _ in range(rng.randrange(4))]
            return {str(i):gen(n-1)for i in range(rng.randrange(4))}
        for _ in range(300):
            a=gen(3);b=gen(3)if rng.randrange(2)else json.loads(json.dumps(a));oracle=json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
            self.assertEqual(pocket.same_bridge_json(a,b),oracle)
        for a,b in ((1,True),(1,1.0),(0.0,-0.0),({'a':[1]},{'a':[1.0]})):
            self.assertFalse(pocket.same_bridge_json(a,b))
    def test_dual_type_mismatch_refused_and_key_order_positive(self):
        for a,b in (({'x':1},{'x':1.0}),({'x':0.0},{'x':-0.0}),({'x':True},{'x':1})):
            with self.assertRaises(pocket.Refusal)as err:self.call({'structuredContent':a,'content':[{'type':'text','text':json.dumps(b)}]})
            self.assertEqual(err.exception.code,'INVALID_RESPONSE')
        self.assertEqual(self.call({'structuredContent':{'a':1,'b':2},'content':[{'type':'text','text':'{"b":2,"a":1}'}]}),{'a':1,'b':2})

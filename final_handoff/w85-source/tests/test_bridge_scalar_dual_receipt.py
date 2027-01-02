"""An entire JSON scalar is ambiguous with the structured receipt, not prose."""
import json,unittest
import test_bridge_result_wire as f
import pocket
class ScalarDualReceipt(unittest.TestCase):
    setUp=f.ResultWire.setUp
    def call(self,text):
        return f.ResultWire.call(self,{'structuredContent':{'ok':True},'content':[{'type':'text','text':text}]},cap=20000)
    def test_standalone_scalar_contradictions_refused(self):
        for raw in ('false','true','null','0','-0','1.25','1e9','"failed"','"hello\\u0020world"','\ufeff null',' \t "ok" \r\n','9'*5000):
            with self.subTest(raw=raw[:20]):
                with self.assertRaises(pocket.Refusal) as e:self.call(raw)
                self.assertEqual(e.exception.code,'INVALID_RESPONSE')
    def test_human_summary_remains_compatible(self):
        for raw in ('Human-readable summary','42 rows processed','true result reported','"quoted phrase" followed by text','"first" and "second"'):
            with self.subTest(raw=raw):self.assertEqual(self.call(raw),{'ok':True})
    def test_lexical_scan_matches_scalar_oracle_without_decoder(self):
        import random
        from unittest.mock import patch
        rng=random.Random(84002)
        for _ in range(400):
            v=rng.choice([None,True,False,rng.randint(-10**15,10**15),rng.uniform(-1e9,1e9),
                          ''.join(rng.choice(['a','é','😀','"','\\','\n','\x00']) for _ in range(rng.randrange(20)))])
            raw=json.dumps(v,ensure_ascii=bool(rng.randrange(2)))
            self.assertEqual(json.loads(raw),v)
            with patch.object(pocket.json,'loads',side_effect=AssertionError('must not decode')):
                self.assertTrue(pocket.bridge_standalone_scalar_text(raw))
                self.assertFalse(pocket.bridge_standalone_scalar_text(raw+' status'))
        for raw in ('NaN','Infinity','-Infinity','"\\ud800"'):
            with self.assertRaises(pocket.Refusal):self.call(raw)

"""Refuse known excessive JSON depth before decoder; exact depth boundaries."""
import json,unittest
from unittest.mock import patch
import pocket
class BridgeDepthAdmission(unittest.TestCase):
    def test_deep_json_refused_before_decoder(self):
        for raw in ('['*102+']'*102,'['*101+'0'+']'*101,'{"x":'*101+'0'+'}'*101,'['*10000+']'*10000):
            with self.subTest(length=len(raw)),patch.object(pocket.json,'loads',wraps=json.loads) as loads:
                with self.assertRaises(pocket.Refusal) as err:pocket.strict_bridge_json(raw)
                self.assertEqual(err.exception.code,'INVALID_RESPONSE');loads.assert_not_called()
    def test_exact_depth_and_quoted_delimiters_preserved(self):
        for raw in ('['*101+']'*101,'['*100+'0'+']'*100,'{"x":'*100+'{}'+'}'*100,json.dumps({'literal':'{['*2000+'\\\"'})):
            with self.subTest(length=len(raw)):
                self.assertEqual(pocket.strict_bridge_json(raw),json.loads(raw))
    def test_wide_json_not_mistaken_for_depth(self):
        value=[{'x':{'y':[i]}} for i in range(2000)]
        self.assertEqual(pocket.strict_bridge_json(json.dumps(value)),value)

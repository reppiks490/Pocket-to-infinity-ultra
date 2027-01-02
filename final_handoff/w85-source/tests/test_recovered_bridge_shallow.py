import unittest,json,random
from unittest.mock import patch
import pocket

class RecoveredBridgeShallow(unittest.TestCase):
    def test_wide_shallow_avoids_exact_scan(self):
        value=[{'x':[i,'quoted [{]}']} for i in range(2000)]
        raw=json.dumps(value,ensure_ascii=False)
        with patch.object(pocket,'preflight_bridge_depth',wraps=pocket.preflight_bridge_depth) as scan:
            self.assertEqual(pocket.strict_bridge_json(raw),value)
            scan.assert_not_called()
    def test_deep_and_escaped_fallback(self):
        raw='['*103+'0'+']'*103
        with patch.object(pocket.json,'loads',wraps=json.loads) as loads:
            with self.assertRaises(pocket.Refusal):pocket.strict_bridge_json(raw)
            loads.assert_not_called()
        v=[{'x':'[\\]' } for _ in range(120)]
        with patch.object(pocket,'preflight_bridge_depth',wraps=pocket.preflight_bridge_depth) as scan:
            self.assertEqual(pocket.strict_bridge_json(json.dumps(v)),v);scan.assert_called_once()
    def test_seeded_oracle_exact(self):
        rng=random.Random(74)
        for _ in range(600):
            value=[{'x':[rng.randint(-99,99),'a[{}]'*rng.randint(0,10)]} for j in range(rng.randint(0,180))]
            raw=json.dumps(value,ensure_ascii=False)
            self.assertEqual(pocket.strict_bridge_json(raw),json.loads(raw))
    def test_bound_never_admits_exact_scanner_refusal(self):
        rng=random.Random(7401)
        seeds=['['*101+']'*101,'['*100+'{}'+']'*100,'["'+('['*1000)+'"]','['*100+']'*100,''] 
        for _ in range(1000):
            seeds.append(''.join(rng.choice(['[',']','{','}','0','"',' ',':',',']) for _ in range(rng.randrange(30,1500))))
        for raw in seeds:
            if pocket.bridge_shallow_depth_proven(raw):
                pocket.preflight_bridge_depth(raw)

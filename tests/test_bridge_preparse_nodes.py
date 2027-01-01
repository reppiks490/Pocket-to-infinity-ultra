"""Refuse a known node overflow before JSON allocates the full parsed tree."""
import json,random,unittest
from unittest.mock import patch
import pocket
class PreparseNodes(unittest.TestCase):
    def test_per_frame_node_cap_before_json_loads(self):
        raw='[0,0,0,0]'
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',4),patch.object(pocket.json,'loads',wraps=json.loads) as loads:
            with self.assertRaises(pocket.Refusal) as err:pocket.strict_bridge_json(raw)
            self.assertEqual(err.exception.code,'INVALID_RESPONSE');loads.assert_not_called()
    def test_remaining_budget_before_second_parse(self):
        budget=pocket.BridgeResponseNodeBudget();budget.remaining=7
        self.assertEqual(pocket.strict_bridge_json('{"key":[0]}',node_budget=budget),{'key':[0]})
        self.assertEqual(budget.remaining,3)
        with patch.object(pocket.json,'loads',wraps=json.loads) as loads:
            with self.assertRaises(pocket.Refusal):pocket.strict_bridge_json('{"k":[1]}',node_budget=budget)
            loads.assert_not_called()
        self.assertEqual(budget.remaining,3)
    def test_quoted_delimiters_and_escapes_not_counted(self):
        value={'{[":,]\\': ['x,[]{}', '\\\"', 0, None, True, -1.25]}
        size=pocket.validate_bridge_data(value)
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',size):
            self.assertEqual(pocket.strict_bridge_json(json.dumps(value)),value)
    def test_preparse_count_matches_independent_tree_oracle(self):
        rng=random.Random(4905)
        def make(depth=0):
            if depth>3 or rng.randrange(4)==0:return rng.choice([None,False,0,-17,'[x,]\\\"','é',1.25])
            if rng.randrange(2):return [make(depth+1) for _ in range(rng.randrange(4))]
            return {f'k{i}\\\"':make(depth+1) for i in range(rng.randrange(4))}
        def count(x):
            return 1+sum(1+count(v) for v in x.values()) if type(x)is dict else 1+sum(map(count,x)) if type(x)is list else 1
        for _ in range(240):
            v=make();raw=json.dumps(v,ensure_ascii=rng.choice([False,True]));self.assertEqual(pocket.preflight_bridge_nodes(raw,100000),count(v))
            self.assertEqual(pocket.strict_bridge_json(raw),v)

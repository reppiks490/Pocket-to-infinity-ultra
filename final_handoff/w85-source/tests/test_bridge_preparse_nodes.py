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

class ConservativeAdmission(unittest.TestCase):
    def test_fast_bounds_avoid_exact_scan_without_replacing_strict_parse(self):
        values=[None,False,[],{},[0]*100,{'k':[1,2,3]},'x'*4096]
        for value in values:
            raw=json.dumps(value);limit=pocket.validate_bridge_data(value)
            # Nonempty flat structures fit the punctuation bound exactly;
            # the short length bound covers compact singleton values.
            with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',limit),patch.object(pocket,'preflight_bridge_nodes',wraps=pocket.preflight_bridge_nodes) as scan:
                self.assertEqual(pocket.strict_bridge_json(raw),value)
                if value in ([0]*100,{'k':[1,2,3]},'x'*4096):
                    scan.assert_not_called()

    def test_admission_matches_independent_tree_oracle_at_exact_and_below(self):
        rng=random.Random(5005)
        def make(depth=0):
            if depth>4 or rng.randrange(3)==0:return rng.choice([None,True,-3,0,1.25,'x'*40,'[{:,,,]\\\"','é','😀'])
            if rng.randrange(2):return [make(depth+1) for _ in range(rng.randrange(5))]
            return {f'k{i}[:,{{\\\"':make(depth+1) for i in range(rng.randrange(5))}
        def count(x):
            return 1+sum(1+count(v) for v in x.values()) if type(x)is dict else 1+sum(map(count,x)) if type(x)is list else 1
        for _ in range(400):
            value=make();raw=json.dumps(value,ensure_ascii=rng.choice([False,True]),separators=rng.choice([(',',':'),(', ',': ')]));n=count(value)
            self.assertEqual(pocket.preflight_bridge_nodes(raw,n),n)
            with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n):
                self.assertEqual(pocket.strict_bridge_json(raw),value)
            with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n-1),patch.object(pocket.json,'loads',wraps=json.loads) as loads:
                with self.assertRaises(pocket.Refusal):pocket.strict_bridge_json(raw)
                loads.assert_not_called()

    def test_quoted_punctuation_and_empty_containers_force_safe_fallback(self):
        value=[{},[],{'literal':'{[,:}'*100}]
        raw=json.dumps(value);n=pocket.validate_bridge_data(value)
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n),patch.object(pocket,'preflight_bridge_nodes',wraps=pocket.preflight_bridge_nodes) as scan:
            self.assertEqual(pocket.strict_bridge_json(raw),value)
            scan.assert_called_once_with(raw,n)
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n-1),patch.object(pocket.json,'loads',wraps=json.loads) as loads:
            with self.assertRaises(pocket.Refusal):pocket.strict_bridge_json(raw)
            loads.assert_not_called()

    def test_fast_admission_does_not_validate_malformed_or_duplicate_json(self):
        for raw in ('[0 1]','{"k":1,}', '{"k":1,"k":2}', '[NaN]', '"unterminated', '[0] [1]', '1e999'):
            with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',10000),patch.object(pocket,'preflight_bridge_nodes',wraps=pocket.preflight_bridge_nodes) as scan:
                with self.assertRaises((pocket.Refusal,ValueError)):pocket.strict_bridge_json(raw)
                scan.assert_not_called()

class LongStringScan(unittest.TestCase):
    def test_escape_boundary_and_malformed_lexical_parity(self):
        # Independent straightforward reference to the previous lexical
        # contract, not a JSON syntax validator.
        def reference(text):
            n=i=0
            while i<len(text):
                ch=text[i];i+=1
                if ch in ' \t\r\n,]}:':continue
                n+=1
                if ch=='"':
                    while i<len(text):
                        c=text[i];i+=1
                        if c=='\\':i+=1
                        elif c=='"':break
                elif ch not in '{[':
                    while i<len(text) and text[i] not in '{}[],: \t\r\n"':i+=1
            return n
        rng=random.Random(5105);alphabet='a0[]{}:, "\\\t\n😀'
        cases=['"'+('x'*i)+suffix for i in range(25,40) for suffix in ('\\\"x",0','\\\\",0','\\','",0','😀",0')]
        cases+=[''.join(rng.choice(alphabet) for _ in range(rng.randrange(1,350))) for _ in range(600)]
        cases+=['"'+('\\\"'*5000)+'",0','"'+('x'*10000),'["'+('[,:]'*20000)+'",0]']
        for raw in cases:
            n=reference(raw);self.assertEqual(pocket.preflight_bridge_nodes(raw,n),n)
            if n:
                with self.assertRaises(pocket.Refusal):pocket.preflight_bridge_nodes(raw,n-1)

    def test_long_quoted_value_strict_and_node_refusal(self):
        value={'x':['[,:]'*2000+'\\\"😀'*130,0]}
        raw=json.dumps(value,ensure_ascii=False);n=pocket.validate_bridge_data(value)
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n):
            self.assertEqual(pocket.strict_bridge_json(raw),value)
        with patch.object(pocket,'MAX_BRIDGE_JSON_NODES',n-1),patch.object(pocket.json,'loads',wraps=json.loads) as loads:
            with self.assertRaises(pocket.Refusal):pocket.strict_bridge_json(raw)
            loads.assert_not_called()

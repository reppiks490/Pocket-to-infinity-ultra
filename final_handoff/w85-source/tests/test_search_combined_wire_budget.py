"""Bound the actual final selection before emitting escaped JSON."""
import contextlib,io,json,types,unittest
from unittest.mock import patch
import pocket
import test_search_literal as f
class CombinedWireBudget(unittest.TestCase):
    setUp=f.LiteralSearch.setUp
    def attempt(self,found,legacy,limit,budget,query="needle"):
        a=types.SimpleNamespace(cmd="search",query=query,limit=limit,kind=None)
        out=io.StringIO()
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),patch.object(pocket,"registry_search",return_value=legacy),patch.object(pocket,"local_rows",return_value=found),patch.object(pocket,"SEARCH_WIRE_BYTES",budget),contextlib.redirect_stdout(out):
            try:pocket.main()
            except pocket.Refusal as e:return e.code,out.getvalue()
        return None,out.getvalue()
    def test_individually_bounded_surfaces_can_exceed_joint_limit(self):
        left=[{"name":"needle","discovery_rank":0,"description":"x"*80}]
        right=[{"name":"ultra.needle","description":"雪"*16}]
        bound=max(len(json.dumps(left)),len(json.dumps(right)))
        self.assertEqual(self.attempt(right,left,2,bound),("CATALOG_QUERY_FAILED",""))
    def test_exact_escaped_payload_boundary(self):
        found=[{"name":"ultra.needle","description":"雪😀"}]
        n=len(json.dumps(found,ensure_ascii=True,allow_nan=False))
        self.assertEqual(self.attempt(found,[],1,n-1),("CATALOG_QUERY_FAILED",""))
        code,raw=self.attempt(found,[],1,n);self.assertIsNone(code);self.assertEqual(json.loads(raw),found)
    def test_final_limit_applied_before_budget(self):
        left=[{"name":"needle","discovery_rank":0}]
        right=[{"name":"ultra.needle","description":"x"*500}]
        code,raw=self.attempt(right,left,1,len(json.dumps(left)))
        self.assertIsNone(code);self.assertEqual(json.loads(raw),left)

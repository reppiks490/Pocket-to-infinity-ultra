import json
import unittest
from unittest.mock import patch
from local_discovery import find
from pocket_executor import Executor
import mcp_stdio
from routing import recommendation, _route_terms


class Discovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe=Executor(http=lambda *_: (_ for _ in ()).throw(AssertionError("Unexpected external call")))

    def test_bounded_and_never_runs(self):
        with patch.object(self.exe,"run",side_effect=AssertionError("Search dispatched")):
            result=find(self.exe,{"query":"monthly payments on a fixed mortgage","fields":["principal"],"limit":1})
            self.assertFalse(result["attempted"])
            row,=result["suggestions"]
            self.assertEqual("finance.loan_schedule",row["route"])
            self.assertEqual(row["matched"],["principal"])
            self.assertEqual(set(row["missing"]),{"apr","months"})
            self.assertFalse(find(self.exe,{"query":"github.repository"})["suggestions"])
            for req in [{"query":"a","limit":0},{"query":"a","fields":{"field":"value"}},
                        {"query":"a","execute":True},{"query":" a ","fields":["x"*100]},
                        {"query":0},{"query":" "},{"query":"x"*513},{"query":"a","limit":True}]:
                with self.assertRaises(ValueError):
                    find(self.exe,req)

    def test_recipe_requires_bound_local_steps(self):
        def recipe(name,source):
            return dict(workflow=True,route=name,description="Sample",example_arguments={"steps":[{"route":source}]})
        rows=[recipe("workflow.valid","math.summary"),recipe("workflow.remote","github.repository")]
        self.assertEqual(find(self.exe,{"query":"workflow.valid"},rows)["suggestions"][0]["route"],"workflow.valid")
        self.assertEqual(find(self.exe,{"query":"workflow.remote"},rows)["suggestions"],[])

    def test_mcp(self):
        def call(**kw):
            return mcp_stdio.reply(dict(jsonrpc="2.0",id=42,method="tools/call",
                                          params=dict(name="pocket_execution_routes",arguments=kw)))
        result=json.loads(call(local_search="doc.xlsx_read")["result"]["content"][0]["text"])
        self.assertEqual(result["suggestions"][0]["score"],100)
        self.assertFalse(result["attempted"])
        self.assertIn("error",call(local_search="doc.xlsx_read",mode="execute"))
        self.assertIn("error",call(local_search="doc.xlsx_read",fields={"data":1}))

    def test_repeated_search_reuses_static_contracts(self):
        _route_terms.cache_clear()
        for n in (7,13):
            actual=recommendation(self.exe,"mean median",{"route_arguments":{"values":[n,2]}})
            self.assertEqual(actual["selected"],"math.summary")
        info=_route_terms.cache_info()
        self.assertEqual(info.misses,len(self.exe.routes))
        self.assertGreaterEqual(info.hits,len(self.exe.routes))


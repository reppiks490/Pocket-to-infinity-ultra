"""End-to-end and refusal tests for the common local planner."""
from contextlib import contextmanager
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit import recipes
from orbit.catalog import Catalog
from orbit.flow import Runner
from orbit.pilot import Service, atlas
from ultra.common import Refusal, parse
from ultra.runtime import serve


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=Catalog()
        cls.inputs=json.loads((ROOT/"examples/orbit-inputs.json").read_text())

    def setUp(self):
        self.runner=Runner(self.catalog)

    def execute(self,flow,name="req"):
        return self.runner.run(flow,self.runner.plan(flow)["plan_sha256"],name)

    def test_inventory_reconciled(self):
        counts=self.catalog.counts()
        self.assertEqual(counts["ids"],264+counts["on_device"])
        self.assertEqual(counts["by_engine"]["process"],18)
        self.assertEqual(counts["overlap_ids_removed"],76)
        self.assertEqual(counts["by_engine"]["instrument"],13)
        self.assertEqual(counts["by_engine"]["response"],7)
        self.assertEqual(counts["workflows"],15)
        self.assertNotIn("public_read",counts["by_engine"])

    def test_new_utility_and_diagram_workflows_are_typed_and_composed(self):
        text=self.execute(recipes.prepare("text_inspection",self.inputs["text_inspection"]),"text-tools")
        self.assertEqual(text["status"],"EXECUTED")
        self.assertTrue(text["result"]["readability"]["heuristic_only"])
        self.assertFalse(text["result"]["unicode"]["normalization_applied"])
        self.assertEqual(text["result"]["case"]["formatted"],"pocket_toolbox")
        graph=self.inputs["diagram_audit"]["diagram"]
        audit=self.execute(recipes.prepare("diagram_audit",self.inputs["diagram_audit"]),"diagram-tools")
        self.assertEqual(audit["status"],"EXECUTED")
        roundtrip=audit["result"]["roundtrip"]
        self.assertEqual(roundtrip["nodes"],graph["nodes"])
        canonical=lambda value:{tuple(sorted(edge)) for edge in value["edges"]}
        self.assertEqual(canonical(roundtrip),canonical(graph))
        self.assertTrue(audit["result"]["comparison"]["unchanged"])
        self.assertEqual(audit["result"]["components"]["component_count"],2)
        self.assertEqual(audit["result"]["forest"]["cycle_rank"],1)
        for route in ("math.integer_base_convert","diagram.compare_structure","text.unicode_inventory"):
            self.assertTrue(self.catalog.entries[route]["outputs"])
            self.assertIn(route,self.catalog.examples)

    def test_without_node(self):
        with patch.dict(os.environ,PATH=""):
            catalog=Catalog()
            self.assertFalse(catalog.entries["ultra.validation.point"]["available"])
            runner=Runner(catalog)
            flow=recipes.prepare("scenario_choice",self.inputs["scenario_choice"])
            self.assertEqual(runner.run(flow,runner.plan(flow)["plan_sha256"],"one")["status"],"EXECUTED")
            with self.assertRaises(Refusal):
                runner.plan(recipes.prepare("forecast_audit",self.inputs["forecast_audit"]))

    def test_recipe_missing_and_extras(self):
        for recipe in recipes.recipes():
            name=recipe["recipe"]
            self.assertEqual(recipes.prepare(name,{})["missing"],recipe["inputs"])
            with self.assertRaises(Refusal):
                recipes.prepare(name,dict(secret_field="marker"))
        with self.assertRaises(Refusal):
            recipes.prepare("evidence_report",dict(query="x",characters=True,documents=[]))

    def test_result_check_rejects_wrong_value_and_prefix(self):
        f=recipes.prepare("unit_report",self.inputs["unit_report"])
        f["steps"][1]["checks"]=[dict(path=["table_body_row_count"],equals=True)]
        o=self.execute(f)
        self.assertEqual(o["status"],"STEP_REFUSED")
        self.assertNotIn("result",o)
        self.assertEqual(o["verified_prefix"],1)
        self.assertNotIn("0.5000",json.dumps(o))

    def test_escaped_data(self):
        x=dict(self.inputs["evidence_report"],query="weekday bus <script>alert(1)</script>")
        f=recipes.prepare("evidence_report",x)
        o=self.execute(f)
        self.assertEqual(o["status"],"EXECUTED")
        self.assertNotIn("<script>",o["result"]["html"])

    @unittest.skipUnless(shutil.which("node"),"Node required for table operations")
    def test_cross_pack_agreement_and_mismatch(self):
        f=recipes.prepare("forecast_audit",self.inputs["forecast_audit"])
        result=self.execute(f)
        self.assertEqual(result["status"],"EXECUTED")
        self.assertAlmostEqual(result["result"]["rolling"]["mae"],1.5467948717948719)
        f["steps"][-1]["checks"][0]["near"]["$from"]="baseline"
        self.assertEqual(self.execute(f,"change")["failed_step"],"score")
        f["steps"][-1]["checks"][0]["near"]["$from"]="score"
        with self.assertRaises(Refusal):
            self.runner.plan(f)

    def test_result_cache_corruption(self):
        f=recipes.prepare("scenario_choice",self.inputs["scenario_choice"])
        self.execute(f)
        self.runner.cache["req"]["payload"]=b"{}"
        with self.assertRaises(Refusal):
            self.execute(f)

    def test_projection_and_invalid_wires(self):
        f=recipes.prepare("scenario_choice",self.inputs["scenario_choice"])
        f["return"]["first"]={"$from":"risk","path":["regrets"],"each":[0]}
        r=self.execute(f)
        self.assertEqual(r["result"]["first"],[0,6,9])
        for path in [[True],[-1],["x"]*13]:
            f["return"]["first"]["each"]=path
            with self.assertRaises(Refusal):
                self.runner.plan(f)
        f=recipes.prepare("scenario_choice",self.inputs["scenario_choice"])
        f["steps"][1]["args"]["values"]["path"]=["value"]
        with self.assertRaises(Refusal):
            self.runner.plan(f)

    def test_block_external_and_disconnected(self):
        f=recipes.prepare("unit_report",self.inputs["unit_report"])
        for name in ["unknown.route","https://example.invalid","invoke","shell","registry.get"]:
            f["steps"][0]["route"]=name
            with self.assertRaises(Refusal):
                self.runner.plan(f)
        f=recipes.prepare("unit_report",self.inputs["unit_report"])
        f["return"]={"$from":"convert","path":[]}
        with self.assertRaises(Refusal):
            self.runner.plan(f)

    def test_mcp_bad_inputs_and_recovery(self):
        def rpc(i,method,args):
            return json.dumps(dict(id=i,method=method,params=args,jsonrpc="2.0")).encode()+b"\n"
        request=rpc(1,"initialize",{})+b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        request+=b'{"id":2,"id":3}\n'+b'x'*524290+b"\n"
        request+=rpc(4,"tools/call",dict(name="pocket_pipeline",arguments=dict(flow={},mode="execute")))
        request+=rpc(5,"tools/list",{})+rpc(6,"ping",{})
        out=BytesIO()
        serve(Service(self.catalog),BytesIO(request),out)
        rows=[parse(r) for r in out.getvalue().splitlines()]
        self.assertTrue("error" in rows[1] and "error" in rows[2])
        self.assertTrue(rows[3]["result"]["isError"])
        self.assertEqual(len(rows[4]["result"]["tools"]),9)
        self.assertEqual(rows[5]["result"],{})

    def test_dump_escapes_markup(self):
        with patch.dict(self.catalog.examples,{"decision.regret":{"test":"</script><img>"}}):
            page=atlas(self.catalog)
        self.assertNotIn("</script><img>",page)
        self.assertIn(r"\u003c/script\u003e",page)
        self.assertNotIn("__POCKET_ENTRIES__",page)

    def test_outer_plan_budgets(self):
        f=recipes.prepare("unit_report",self.inputs["unit_report"])
        f["inputs"]["too_big"]="x"*500000
        with self.assertRaises(Refusal):
            self.runner.plan(f)
        with self.assertRaises(Refusal):
            self.runner.plan({"steps":f["steps"]*6,"return":{}})


if __name__=="__main__":
    unittest.main()

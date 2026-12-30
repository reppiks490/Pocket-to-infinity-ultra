"""Local route receipts and typed workflow composition, including failed adapters."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultra.local import ROUTES, dispatch, normalized
from ultra.local.contracts import digest, load_json
from ultra.tasks import run_task
from ultra.bundle import pack, verify


def sample(name):
    return json.loads((ROOT / "samples" / (name + ".json")).read_text())


class Executions(unittest.TestCase):
    def test_all_bindings(self):
        data = sample("routes")
        self.assertEqual(set(data), set(ROUTES))
        for route, inputs in data.items():
            with self.subTest(route=route):
                before = digest(inputs)
                plan = dispatch(route,inputs)
                self.assertFalse(plan["attempted"])
                self.assertEqual(plan["status"],"READY_TO_TEST")
                self.assertEqual(digest(normalized(route,inputs)),plan["input_sha256"])
                r = dispatch(route,inputs,True)
                self.assertEqual(r["status"],"EXECUTED")
                self.assertEqual(r["result_sha256"],digest(r["result"]))
                self.assertEqual(r["input_sha256"],plan["input_sha256"])
                self.assertEqual(before,digest(inputs))
                self.assertFalse(r["trading_authorized"])
                self.assertFalse(r["production_write_authorized"])
                self.assertFalse(r["paid_call_authorized"])
                invalid = dispatch(route,dict(**inputs,unexpected=True),True)
                self.assertFalse(invalid["attempted"])
                self.assertEqual(invalid["status"],"REFUSED")

    def test_all_examples(self):
        review = {"ambiguous","coverage","verify_quotes","conflict"}
        for name,req in sample("tasks").items():
            with self.subTest(task=name):
                files = {}
                plan = run_task(req)
                self.assertEqual(plan["status"],"TASK_PLANNED")
                self.assertFalse(plan["receipts"])
                req.update(execute_authorized=True,reviewed_workflow_sha256=plan["workflow_sha256"])
                task = run_task(req,run=True,files=files)
                self.assertEqual(task["status"], "TASK_PARTIAL" if name in review else "TASK_EXECUTED")
                self.assertTrue(all(r["status"]=="EXECUTED" for r in task["receipts"]))
                self.assertEqual(len(task["receipts"]),len(plan["steps"]))
                self.assertEqual(verify(pack(files,task))["status"],"VERIFIED")

    def test_two_grants_and_plan_scope(self):
        request = sample("tasks")["totals"]
        pin = run_task(request)["workflow_sha256"]
        with patch("ultra.tasks.dispatch") as mocked:
            for value in (None,False,1,"yes",[]):
                blocked = run_task(dict(request, execute_authorized=value),run=True)
                self.assertEqual(blocked["status"], "TASK_BLOCKED")
            request["execute_authorized"] = True
            self.assertFalse(run_task(request)["attempted"])
            request["permissions"] = {"allow_local_compute":True}
            request["reviewed_workflow_sha256"] = pin
            self.assertEqual(run_task(request,run=True)["status"],"TASK_BLOCKED")
            mocked.assert_not_called()
        self.assertEqual(dispatch("table.totals",request["inputs"],"yes")["status"],"REFUSED")

    def test_caller_precision_cannot_change_a_verified_total(self):
        from decimal import localcontext
        with localcontext() as ctx:
            ctx.prec=2
            request=dict(goal="Report totals",inputs=dict(csv="A,B\nNorth,123.49",group="A",value="B"),execute_authorized=True)
            response=run_task(request,run=True)
        self.assertEqual(response["status"],"TASK_EXECUTED")
        self.assertIn("123.49",response["summary"])

    def test_incompatible_intent(self):
        for goal, sample_id in (("Build me a video game","digest"),("Find scientific sources on the web","digest"),
                                ("Calculate the average and report by bath","totals"),("Buy products and report totals","totals")):
            r = run_task(dict(sample("tasks")[sample_id],goal=goal,execute_authorized=True),run=True)
            self.assertEqual(r["status"],"TASK_BLOCKED")
            self.assertFalse(r["attempted"])

    def test_planning_does_not_render_charts(self):
        from ultra.local import visualization_artifacts, visualization_advanced
        from unittest.mock import Mock
        render=Mock(side_effect=AssertionError("renderer called before approval"))
        for bindings in [visualization_artifacts.BUILDERS, visualization_advanced._BUILD]:
            with patch.dict(bindings,dict.fromkeys(bindings,render)):
                for name in bindings:
                    self.assertEqual(dispatch(name,sample("routes")[name])["status"],"READY_TO_TEST")
        render.assert_not_called()

    def test_reject_injected_data(self):
        for blob in ['{"x":1,"x":2}','{"x":NaN}']:
            with self.assertRaises(ValueError):
                load_json(blob)
        for key in ("$ref","__proto__","secret_key"):
            self.assertEqual(dispatch("table.totals",{key:True},True)["status"],"REFUSED")
        self.assertEqual(dispatch("unknown",{},True)["status"],"REFUSED")

    def test_wrong_sum_even_with_matching_hash(self):
        def corrupted(route,args,run):
            r = dispatch(route,args,run)
            if route=="table.totals":
                r["result"]["groups"][0]["total"]="100"
                r["result_sha256"]=digest(r["result"])
            return r
        f = {}
        with patch("ultra.tasks.dispatch",side_effect=corrupted):
            r = run_task(dict(sample("tasks")["brief"],execute_authorized=True),run=True,files=f)
        self.assertEqual(r["status"],"TASK_PARTIAL")
        self.assertEqual([x["status"] for x in r["receipts"]][-2:],["FAILED","SKIPPED"])
        self.assertIn("citations.csv",f)
        self.assertNotIn("totals.csv",f)
        self.assertNotIn("chart.svg",f)

    def test_partial_failure_no_automatic_replay(self):
        for fault in ("transport","input_sha256","result_sha256","route","attempted","paid_call_authorized"):
            calls = []
            def provider(route,args,run):
                calls.append(route)
                if route=="docs.digest" and fault=="transport":
                    raise TimeoutError("DO_NOT_ECHO")
                r = dispatch(route,args,run)
                if route=="docs.digest":
                    r[fault]="corrupted"
                return r
            f = {}
            with patch("ultra.tasks.dispatch",side_effect=provider):
                r = run_task(dict(sample("tasks")["brief"],execute_authorized=True),run=True,files=f)
            self.assertEqual(r["status"],"TASK_PARTIAL")
            self.assertNotIn("DO_NOT_ECHO",str(r))
            self.assertEqual(calls,["docs.digest","table.totals","table.check_totals","viz.bar_chart"])
            self.assertEqual([x["status"] for x in r["receipts"]][:2],["FAILED","SKIPPED"])
            self.assertIn("chart.svg",f)
            self.assertNotIn("citations.csv",f)


if __name__=="__main__":
    unittest.main()

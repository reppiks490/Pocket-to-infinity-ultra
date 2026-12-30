"""Use flat inputs and full templates across every named workflow."""
from copy import deepcopy
import base64
import io
import json
import unittest
import zipfile
from pocket_executor import Executor, Refused
from workflow import run_workflow
from local_recipes import bind, describe, recipes
from lab_readers import xlsx_read
from local_discovery import find
import mcp_stdio


class NamedWorkflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError("External request")))
        cls.rows=recipes()

    def test_live_contracts(self):
        self.assertGreaterEqual(len(self.rows),23)
        for rec in self.rows:
            name=rec["route"]
            with self.subTest(name=name):
                schema=describe(self.e,name)
                self.assertTrue(schema["input_schema"]["required"])
                self.assertEqual(find(self.e,{"query":name},self.rows)["suggestions"][0]["route"],name)
                inputs=schema["example_arguments"]
                steps=bind(self.e,name,inputs)
                self.assertEqual(steps,bind(self.e,name,rec["example_arguments"]))
                self.assertEqual(steps,rec["example_arguments"]["steps"])
                plan=run_workflow(self.e,steps)
                result=run_workflow(self.e,steps,"execute")
                self.assertEqual(plan["status"],"WORKFLOW_PLANNED")
                self.assertEqual(result["status"],"WORKFLOW_EXECUTED")
                self.assertEqual(result["workflow_sha256"],plan["workflow_sha256"])
                self.assertTrue(all(s["receipt"]["route_kind"]=="local_compute" for s in result["steps"]))
                last=result["steps"][-1]["receipt"]["result"]
                if "file" in last:
                    raw=base64.b64decode(last["file"]["base64"],validate=True)
                    if raw.startswith(b'PK'):
                        with zipfile.ZipFile(io.BytesIO(raw)) as z:
                            self.assertIsNone(z.testzip())
                if name=="workflow.evidence_digest":
                    self.assertTrue(last["all_exact"])
                bad={**inputs,"extra":"unbound"}
                with self.assertRaises(Refused):
                    bind(self.e,name,bad)
                missing=inputs.copy()
                missing.pop(schema["input_schema"]["required"][0])
                with self.assertRaises(Refused):
                    bind(self.e,name,missing)

    def test_cross_tab(self):
        args=dict(text="Route,Zone,Miles\nA1,X,5\nA1,Y,8\nA1,X,7\nB2,Y,2\n",
                   types={"Miles":"number"},index=["Route"],column="Zone",value="Miles")
        steps=bind(self.e,"workflow.csv_crosstab",args)
        result=run_workflow(self.e,steps,"execute")
        book=xlsx_read(result["steps"][-1]["receipt"]["result"]["file"]["base64"])
        self.assertEqual(book["headers"],["Route","X","Y"])
        self.assertEqual(book["rows"],[["A1",12,8],["B2",0,2]])

    def test_reject_changed_graph(self):
        rec=self.rows[0]
        for edit in [{"route":"github.repository"},{"id":"unknown"},{"arguments":{"text":{"$ref":"a","path":"/a"}}}]:
            specimen=deepcopy(rec["example_arguments"])
            specimen["steps"][0].update(edit)
            with self.assertRaises(Refused):
                bind(self.e,rec["route"],specimen)
        specimen=deepcopy(rec["example_arguments"])
        specimen["steps"][1]["arguments"]["headers"]["path"]="/other"
        with self.assertRaises(Refused):
            bind(self.e,rec["route"],specimen)
        with self.assertRaises(Refused):
            bind(self.e,rec["route"],{"text":{"$ref":"network","path":"/items"}})
        with self.assertRaises(Refused):
            bind(self.e,"workflow.unknown",{})

    def test_mcp_by_name(self):
        def call(name,**args):
            rpc=mcp_stdio.reply({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":args}})
            return json.loads(rpc["result"]["content"][0]["text"])
        n="workflow.pendulum_lab"
        contract=call("pocket_execution_routes",describe_route=n)
        self.assertEqual(contract["kind"],"local_workflow")
        args={"route":n,"arguments":{"length_m":1.5,"angle_deg":45,"duration_s":5}}
        review=call("pocket_execute",**args)
        self.assertEqual(review["status"],"WORKFLOW_PLANNED")
        self.assertFalse(review["attempted"])
        result=call("pocket_execute",mode="execute",**args)
        self.assertEqual(review["workflow_sha256"],result["workflow_sha256"])
        self.assertEqual(result["steps"][-1]["receipt"]["result"]["file"]["mime"],"image/svg+xml")


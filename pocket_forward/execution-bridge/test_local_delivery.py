"""Local requests, compact plans, withheld results, original limits and realistic file delivery."""
import base64
import hashlib
import io
import zipfile
from unittest import TestCase
from unittest.mock import patch
from pocket_executor import Executor, digest, canonical
from lab_core import TOOLS
from task_intelligence import run_task, MAX_RESPONSE
from local_delivery import run_local_task
from workflow import run_workflow


class LocalDelivery(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Executor(http=lambda *_:(_ for _ in ()).throw(AssertionError("External request")))

    def ask(self,goal,mode="execute",**kw):
        return run_local_task(self.e,{"goal":goal,"mode":mode,**kw})

    def file(self,r):
        self.assertEqual("TASK_EXECUTED",r["status"],str(r.get("recovery")))
        f=r["artifact"]["file"]
        raw=base64.b64decode(f["file"]["base64"],validate=True)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),f["sha256"])
        self.assertEqual(len(raw),f["bytes"])
        return raw

    def test_native(self):
        tasks=[("turn CSV into Excel","csv","item,value\nWidget,0042\n","doc.xlsx_create"),
               ("Create a PowerPoint slide deck","outline","Sales\nWest\n- Early growth\nEast\n- Delayed launch","doc.pptx_create"),
               ("Make a PDF","note","Sales\nRising every month.","doc.pdf_create"),
               ("Make an Excel list of Python imports","python","import os\nfrom sys import argv","doc.xlsx_create"),
               ("Build a 3-bin histogram","numbers","1 2 3,4 5 6","plot.histogram"),
               ("Create a dashboard","csv","name,amount\nSoup,20\n","data.schema_infer")]
        for goal,kind,text,end in tasks:
            with self.subTest(goal=goal):
                req=dict(format=kind,text=text)
                plan=self.ask(goal,"plan",**req)
                self.assertEqual("TASK_PLANNED",plan["status"],plan)
                self.assertFalse(plan["attempted"])
                self.assertNotIn("file",plan["artifact"])
                self.assertEqual(end,plan["steps"][-1]["route"])
                reply=self.ask(goal,review=plan["workflow_sha256"],**req)
                raw=self.file(reply)
                self.assertEqual(reply["workflow_sha256"],plan["workflow_sha256"])
                self.assertTrue(all(r.get("hash_verified") for r in reply["receipts"]))
                if raw.startswith(b"PK"):
                    with zipfile.ZipFile(io.BytesIO(raw)) as z:
                        self.assertIsNone(z.testzip())
                        if kind=="outline":
                            self.assertIn(b"Early growth",z.read("ppt/slides/slide2.xml"))

    def test_value(self):
        for goal,req,route in [
            ("Compress this text to 10 words",dict(text="First sentence. Another interesting sentence. Context.",format="text"),"knowledge.compress"),
            ("Compute earliest arrival",dict(inputs=TOOLS["transit.earliest"].example),"transit.earliest"),
            ("When is sunset",dict(inputs=TOOLS["sky.daylight"].example),"sky.daylight"),
            ("Show the source for layout.nest",dict(inputs={}),"rea.source"),
            ("Find mean",dict(text="10 40 90",format="numbers"),"math.summary")]:
            with self.subTest(goal=goal):
                r=self.ask(goal,**req)
                self.assertEqual("TASK_EXECUTED",r["status"],r.get("next_action"))
                self.assertEqual(r["steps"][-1]["route"],route)
                art=r["artifact"]
                self.assertEqual(digest(art["value"]),art["value_sha256"])
                self.assertEqual(art["value_sha256"],r["receipts"][-1]["result_sha256"])

    def test_budget(self):
        req=dict(title="The long version",text="word "*3900)
        local=self.ask("Write a PDF",inputs=req)
        content=self.file(local)
        self.assertGreater(len(content),MAX_RESPONSE)
        self.assertTrue(content.startswith(b"%PDF"))
        limited=run_task(self.e,dict(goal="Write a PDF",inputs=req,execute_authorized=True),"execute")
        self.assertLessEqual(len(canonical(limited)),MAX_RESPONSE)
        self.assertEqual(limited["status"],"TASK_PARTIAL")
        self.assertNotIn("file",limited["artifact"])

    def test_no_external_activity(self):
        for goal,params in [
            ("Send an email",{}),("crossref.search",{"inputs":{"query":"rain"}}),
            ("Drop files",{"local_delivery":True}),("Do not run learn.knn",{"inputs":TOOLS["learn.knn"].example}),
            ("Read unknown.tool",{"permissions":{"allow_public_reads":True}}),
            ("Build a PDF",{"format":"json","text":'{"a":1,"a":2}'}),
            ("Build a PDF",{"format":"note","text":"A\nB","inputs":{}}),
            ("Make a PowerPoint",{"format":"outline","text":"Header\nNo body"}),
            ("Get the mean",{"format":"numbers","text":"1,3,no"}),
            ("Write a PDF",{"inputs":{"title":"T","text":"password=local_fixture"}}),
            ("Make an Excel and a PDF",{}),
            ("unavailable",{"inputs":"wrong"})]:
            with self.subTest(goal=goal):
                reply=self.ask(goal,**params)
                self.assertFalse(reply["attempted"],reply)
                self.assertNotIn("file",reply["artifact"])

    def test_csv_cannot_mask_unsupported_goal(self):
        csv=dict(format="csv",text="title,count\nA,1\n")
        for goal in ("Send this file by email","Upload those files to Dropbox","Email this PDF",
                     "Share this table with Sam","Post this table online","Fly me to Mars"):
            result=self.ask(goal,**csv)
            self.assertFalse(result["attempted"],goal)
            self.assertNotIn("value",result["artifact"])
        self.file(self.ask("Give me an Excel file",**csv))
        self.assertEqual("TASK_EXECUTED",self.ask("Inspect the table schema",**csv)["status"])

    def test_mutated_after_plan(self):
        req=dict(format="csv",text="x,y\n3,5\n")
        goal="Make an Excel file"
        old=self.ask(goal,"plan",**req)
        self.assertFalse(old["attempted"])
        req["text"]="x,y\n5,3\n"
        with patch.object(self.e,"run",wraps=self.e.run) as spy:
            r=self.ask(goal,review=old["workflow_sha256"],**req)
        self.assertFalse(r["attempted"])
        self.assertIn("reviewed_workflow_sha256",r["permission_gates"])
        self.assertTrue(all(c.args[-1]=="plan" for c in spy.call_args_list))
        self.file(self.ask(goal,**req))

    def test_named_exports(self):
        bundles=[("Download standalone tool mapping.utm","__main__.py"),
                 ("Get source ZIP for mapbox/earcut","LICENSE.txt")]
        for goal,entry in bundles:
            answer=self.ask(goal)
            raw=self.file(answer)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                self.assertIn(entry,z.namelist())
                self.assertIn("SHA256SUMS.txt",z.namelist())

    def test_no_false_completeness(self):
        args=dict(carton=[4,4,4],boxes=[[4,4,4],[3,3,3]])
        r=self.ask("Draw a packing diagram",inputs=args)
        self.assertEqual("TASK_PARTIAL",r["status"])
        self.assertNotIn("file",r["artifact"])
        self.assertTrue(r["contradictions"])
        args.update(carton=[4,4,8])
        self.assertIn(b"<svg",self.file(self.ask("Draw a packing diagram",inputs=args)))

    def test_mismatched_digest(self):
        def alter(*args,**kwargs):
            r=run_workflow(*args,**kwargs)
            if r["status"]=="WORKFLOW_EXECUTED":
                r["steps"][0]["receipt"]["result_sha256"]="f"*64
            return r
        with patch("task_intelligence.run_workflow",side_effect=alter):
            r=self.ask("Plot a 4-bin histogram",format="numbers",text="1 2 3 4 5 6")
        self.assertNotIn("file",r["artifact"])
        self.assertNotIn("value",r["artifact"])
        self.assertEqual("TASK_PARTIAL",r["status"])
        self.assertTrue(r["contradictions"])

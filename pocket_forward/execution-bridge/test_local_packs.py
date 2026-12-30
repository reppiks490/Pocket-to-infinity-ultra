"""Tests for local-only imports, reviewed exports, discovery, and withheld results."""
import base64
import io
import json
import zipfile
from unittest import TestCase
from unittest.mock import patch

from lab_core import TOOLS
from local_delivery import run_local_task
from local_discovery import find
from local_exports import export
from local_recipes import recipes
from pocket_executor import Executor, Refused, digest
from workflow import run_workflow


class FieldKit(TestCase):
    @classmethod
    def setUpClass(cls):
        def offline(*args, **kwargs):
            raise AssertionError("Unexpected network access")
        cls.e = Executor(http=offline)
        cls.examples = dict(gpx=TOOLS["track.gpx_read"].example["text"],
                            ics=TOOLS["agenda.ics_read"].example["text"],
                            png=TOOLS["raster.png_read"].example["data"],
                            csv=TOOLS["insights.csv_profile"].example["text"])

    def ask(self, fmt, goal, mode="execute", **extra):
        return run_local_task(self.e, dict(format=fmt, goal=goal, mode=mode,
                              text=self.examples[fmt], **extra))

    def test_suggest_only(self):
        for query, name in [
            ("draw a map of my hike", "workflow.track_map"),
            ("turn GPS into Excel", "workflow.track_excel"),
            ("audit a messy spreadsheet", "workflow.spreadsheet_insights"),
            ("share availability without titles", "workflow.calendar_busy_only"),
            ("flag overlapping meetings", "workflow.calendar_conflicts"),
            ("plot climbs over distance", "workflow.track_profile"),
            ("find strange entries in my csv", "insights.csv_exceptions"),
            ("when am I free between appointments", "workflow.calendar_free")]:
            with self.subTest(query=query):
                row = find(self.e, {"query":query,"limit":1}, recipes())
                self.assertFalse(row["attempted"])
                self.assertEqual(name, row["suggestions"][0]["route"])

    def test_informal_requests(self):
        for fmt, goal, name in [
                ("gpx","Plot my hike","track.map_svg"),
                ("gpx","How far did I go?","track.stats"),
                ("gpx","Plot climbs over distance","track.profile_svg"),
                ("ics","When am I free between appointments?","agenda.free_windows"),
                ("ics","Find overlapping meetings","agenda.conflicts"),
                ("csv","Audit this CSV","insights.csv_report"),
                ("csv","Find strange entries in my csv","insights.csv_exceptions"),
                ("png","Trace this image using 4 colors","art.trace_svg")]:
            with self.subTest(goal=goal):
                result = self.ask(fmt,goal)
                self.assertEqual("TASK_EXECUTED",result["status"])
                self.assertTrue(all(r["hash_verified"] for r in result["receipts"]))
                self.assertEqual(name,result["receipts"][-1]["route"])

    def test_unavailable_and_ambiguous(self):
        for fmt, goal in [
                ("gpx","Map and elevation profile"),("gpx","Trim endpoints by 30 feet"),
                ("ics","Find free time Friday"),("ics","Find free time after 4pm"),
                ("ics","Cancel overlapping meetings"),("ics","Email this agenda pack"),
                ("png","Trace using 200 colors"),("csv","Create an analysis report in PDF")]:
            with self.subTest(goal=goal):
                result = self.ask(fmt,goal)
                self.assertFalse(result["attempted"])
                self.assertNotIn("file",result["artifact"])

    def test_review_covers_output_and_input(self):
        req = {"format":"csv", "output":"analysis_zip", "text":self.examples["csv"]}
        captures = []
        plan = export(self.e,req,"plan",captures.append)
        pin = plan["review_sha256"]
        self.assertNotEqual(pin,plan["workflow_sha256"])
        for updates in [{}, {"review":plan["workflow_sha256"]},
                        {"review":pin,"text":"A,B\n1,2\n"}, {"review":pin,"output":"report_html"}]:
            r = export(self.e,{**req,**updates},"execute",captures.append)
            self.assertFalse(r["attempted"])
            self.assertEqual("TASK_BLOCKED",r["status"])
        self.assertEqual(captures,[])
        r = export(self.e,dict(req,review=pin),"execute",captures.append)
        self.assertEqual(len(captures),1)
        self.assertEqual(captures[0]["workflow_sha256"],plan["workflow_sha256"])
        raw = base64.b64decode(r["artifact"]["file"]["file"]["base64"],validate=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            meta = json.loads(z.read("manifest.json"))
            self.assertEqual(meta["review_sha256"],pin)
            self.assertEqual(set(plan["bundle"]["outputs"].values()),set(z.namelist())-{"manifest.json","SHA256SUMS.txt"})

    def test_export_contract(self):
        req = {"format":"csv", "output":"analysis_zip", "text":self.examples["csv"]}
        for bad in [dict(sheet="bad"),dict(review="0"*64),dict(output="trip_zip"),
                    dict(permissions={}),dict(url="example"),dict(text=42),dict(format=[])]:
            with self.assertRaises(Refused):
                export(self.e,{**req,**bad},"plan",None)

    def test_modified_nonterminal_result(self):
        def altered(*args):
            flow = run_workflow(*args)
            if flow.get("status") != "WORKFLOW_EXECUTED":
                return flow
            first = next(s for s in flow["steps"] if s["id"]=="stats")
            first["receipt"]["result"]["altered"] = True
            flow["result_sha256"] = digest(flow["steps"])
            return flow
        with patch("task_intelligence.run_workflow",side_effect=altered):
            r = self.ask("gpx","Trip pack")
        self.assertTrue(r["attempted"])
        self.assertNotIn("file",r["artifact"])
        self.assertTrue(r["contradictions"])

    def test_location_and_calendar_exports(self):
        for fmt,goal,marker,excluded in [
                ("ics","Export availability without titles",b"VFREEBUSY",[b"SUMMARY:",b"LOCATION:",b"Studio review"]),
                ("gpx","Trim endpoints by 100 m",b"trkpt",[b"<time>",b"<ele>"])]:
            with self.subTest(goal=goal):
                r = self.ask(fmt,goal)
                self.assertEqual("TASK_EXECUTED",r["status"])
                self.assertEqual("source_file",r["receipts"][0]["result_omitted"])
                raw = base64.b64decode(r["artifact"]["file"]["file"]["base64"])
                self.assertIn(marker,raw)
                for key in excluded:
                    self.assertNotIn(key,raw)

    def test_sheet_empty_values(self):
        def records(**kw):
            return self.e.run("table.sheet_records",kw,"execute")
        res = records(headers=["ID","Observed"],rows=[["004",False],[None,""],[0,None]],skip_empty=True)
        self.assertEqual(res["result"],{"columns":["ID","Observed"],"source_rows":[1,3],
                         "rows":[{"ID":"004","Observed":False},{"ID":0,"Observed":None}]})
        for key in ["ID","$ref","__proto__","constructor"]:
            self.assertNotEqual("EXECUTED",records(headers=["ID",key],rows=[["A",2]])["status"])

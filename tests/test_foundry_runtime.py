"""Integration, safety and acceptance checks for Pocket Foundry. Temporary state only."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pocket_foundry.catalog import Catalog, TOOLS, workflows
from pocket_foundry.engine import Engine
from pocket_foundry.cli import decode
from pocket_foundry.store import digest


class Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "test.sqlite3"
        self.e = Engine(self.db, self.catalog)
        self.addCleanup(self.e.close)
        self.call = self.e.dispatch

    def test_catalog(self):
        entries = self.call({"action": "catalog"})["tools"]
        self.assertEqual(len({d["id"] for d in entries}), len(TOOLS) + 226)
        for key, (_, args, _) in TOOLS.items():
            with self.subTest(key=key):
                result = self.call({"action": "run", "tool": key, "args": args})
                self.assertIsInstance(result["result"], dict)
                self.assertFalse(result["steps"][0]["cached"])
                self.assertEqual(result, self.e.store.get(result["id"]))

    def test_whole_library(self):
        for workflow in workflows():
            with self.subTest(workflow=workflow["id"]):
                run = self.e.execute(workflow["request"])
                self.assertEqual(len(run["steps"]), len(workflow["request"]["steps"]))
                if workflow["id"] == "forecast":
                    self.assertEqual(run["steps"][0]["output"]["drift"]["available"], -40)
                if workflow["id"] == "portfolio":
                    self.assertTrue(run["result"]["passed"])

    def test_gateway(self):
        step = {"id": "paragraph", "tool": "text.paragraph_spans", "args": {"text": "Alpha\n\nBravo"}}
        check = {"id": "proof", "tool": "verify.equal",
                 "args": {"actual": {"$ref": "paragraph.paragraphs.1.text"}, "expected": "Bravo"}}
        result = self.call({"action": "run", "steps": [step, check]})
        self.assertEqual(result["result"], {"passed": True, "verified": "Bravo"})

    def test_regression_dashboard(self):
        r = workflows()[1]["request"]
        task = self.call({"action": "task", "goal": "Build a sales dashboard", "inputs": {"csv": r["inputs"]["csv"]}})
        self.assertFalse(task["executed"])
        self.assertEqual(self.call(task["suggestion"])["result"]["total"], 480)
        self.assertEqual(self.e.execute(r)["result"]["verified"], 480)
        r["inputs"]["csv"] = "product,revenue\nA,50"
        with self.assertRaisesRegex(ValueError, "metric"):
            self.e.execute(r)

    def test_incremental_and_approval(self):
        r = workflows()[0]["request"]
        a = self.e.execute(r)
        self.assertEqual(a["result"]["available"], 56)
        r["inputs"]["capacity"] = 200
        b = self.e.execute(r)
        self.assertEqual(b["result"]["available"], 16)
        self.assertEqual([s["id"] for s in b["steps"] if s["cached"]], ["captions"])
        self.assertEqual(a["steps"][1]["output_hash"], b["steps"][1]["output_hash"])
        dest = {"id": a["id"], "audience": "crew", "destination": "local review", "cost": 0}
        token = self.call(dict(dest, action="preview"))["fingerprint"]
        self.assertFalse(self.call(dict(dest, action="approve", fingerprint=token))["sent"])
        for changed in ({"cost": 1}, {"id": b["id"]}, {"audience": "other"}, {"destination": "new"}):
            with self.assertRaises(ValueError):
                self.call({**dest, **changed, "action": "approve", "fingerprint": token})
        r["inputs"]["capacity"] = 160
        self.assertEqual(self.e.execute(r)["result"]["status"], "oversold")
        r["inputs"]["confirmed"] = False
        self.assertIsNone(self.e.execute(r)["result"]["available"])

    def test_pack_round_trip(self):
        req = workflows()[0]["request"]
        saved = self.call({"action": "save", "id": self.e.execute(req)["id"], "name": "event"})
        ident = saved["tool"]
        changed = dict(req["inputs"], capacity=190)
        child = self.e.execute({"tool": ident, "args": changed})
        self.assertEqual(child["result"]["available"], 6)
        wrap = self.call({"action": "save", "id": child["id"], "name": "venue_copy"})
        req["inputs"]["capacity"] = 300
        revised = self.call({"action": "save", "id": self.e.execute(req)["id"], "name": "event"})
        self.assertNotEqual(revised["version"], saved["version"])
        self.assertEqual(len(self.call({"action": "versions", "tool": ident})), 2)
        self.assertEqual(self.call(dict(saved, action="rollback")), saved)
        self.assertTrue(self.call(dict(saved, action="test"))["passed"])
        exported = self.call({"action": "export", "tool": wrap["tool"]})
        self.assertEqual(len(exported["tools"]), 2)
        other = Engine(":memory:", self.catalog)
        self.addCleanup(other.close)
        bad = copy.deepcopy(exported)
        bad["tools"][-1]["expected"] = {}
        bad["checksum"] = digest({k: v for k, v in bad.items() if k != "checksum"})
        with self.assertRaises(ValueError):
            other.dispatch({"action": "import", "pack": bad})
        self.assertEqual(other.store.db.execute("SELECT COUNT(*) FROM versions").fetchone()[0], 0)
        self.assertEqual(other.dispatch({"action": "import", "pack": exported}), wrap)
        self.assertEqual(other.execute({"tool": wrap["tool"], "args": changed})["result"], child["result"])

    def test_reject_invalid_graph_and_data(self):
        for raw in [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"__proto__":1}', b'[]']:
            with self.assertRaises(ValueError):
                decode(raw)
        for tool in ["os.system", "provider.send", "saved.unknown"]:
            with self.assertRaises(ValueError):
                self.e.execute({"tool": tool, "args": {}})
        s = {"id": "t", "tool": "verify.equal", "args": {"actual": 1, "expected": {"$ref": "t.foo"}}}
        for steps in [[], [s], [s, s], [dict(s, args={"actual": {"$ref": "missing"}})]]:
            with self.assertRaises(ValueError):
                self.e.execute({"steps": steps})
        req = workflows()[1]["request"]
        req["inputs"]["expected"] = 1
        with self.assertRaises(ValueError):
            self.e.execute(req)
        self.assertEqual(self.e.store.history(), [])
        self.assertEqual(self.e.store.db.execute("SELECT COUNT(*) FROM cache").fetchone()[0], 0)

    def test_notes_and_competition(self):
        self.call({"action": "note", "title": "Crew", "text": "Stage reserved"})
        second = Engine(self.db, self.catalog)
        self.addCleanup(second.close)
        self.assertEqual(second.dispatch({"action": "search", "query": "stage crew"})[0]["title"], "Crew")
        data = {"action": "compare", "baseline": "business.capacity", "candidate": "business.capacity",
                "cases": [{"args": {"capacity": 11, "booked": 10}, "field": "available", "expected": 1}]}
        trial = self.call(data)
        self.assertEqual([d["passed"] for d in trial["results"]], [1, 1])
        self.assertEqual(trial["recommendation"], "retain baseline")
        self.assertFalse(trial["activated"])

    def test_saved_workflow_retains_files_and_checks_changed_pin(self):
        for index in (0, 1):
            spec = workflows()[index]["request"]
            saved = self.e.save({"id": self.e.execute(spec)["id"], "name": "retained"})
            req = {"tool": saved["tool"], "args": spec["inputs"]}
            output = self.e.execute(req)["result"]
            self.assertTrue(output["artifact"]["text"])
            if index == 0:
                self.assertIn("WEBVTT", output["attachments"][0]["text"])
            else:
                self.assertIn("480", output["artifact"]["text"])
            self.assertEqual(output, self.e.execute(req)["result"])
        old = self.catalog.versions["sales.dashboard"]
        try:
            self.catalog.versions["sales.dashboard"] = "changed"
            with self.assertRaisesRegex(ValueError, "version changed"):
                self.e.execute(req)
        finally:
            self.catalog.versions["sales.dashboard"] = old

    def test_float_pack_and_numeric_comparison(self):
        from pocket_foundry.catalog import equal
        self.assertFalse(equal(True, 1))
        self.assertTrue(equal(480.0, 480))
        run = self.e.execute({"tool": "business.capacity", "args": {"booked": 2, "capacity": 4, "price": 5.0}})
        saved = self.e.save({"id": run["id"], "name": "numeric"})
        text = self.call({"action": "export_text", "tool": saved["tool"]})
        self.assertIn('"price":5.0', text)
        self.assertEqual(self.call({"action": "import_text", "text": text}), saved)

    def test_mcp(self):
        messages = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
            {"id": 3, "method": "tools/call", "params": {"name": "pocket_foundry",
             "arguments": {"action": "run", "tool": "business.capacity", "args": {"capacity": 44, "booked": 12}}}},
        ]
        proc = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "pocket.py"), "foundry", "mcp",
                               "--db", str(self.db)], capture_output=True, timeout=75, check=True,
                              input=b"".join((json.dumps(dict(m, jsonrpc="2.0")) + "\n").encode() for m in messages))
        a, b, c = map(json.loads, proc.stdout.splitlines())
        self.assertEqual(a["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(b["result"]["tools"][0]["name"], "pocket_foundry")
        self.assertEqual(json.loads(c["result"]["content"][0]["text"])["result"]["result"]["available"], 32)


if __name__ == "__main__":
    unittest.main()

"""One process audit across the CLI library, transport and replay boundaries."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit import labs,recipes
from orbit.catalog import Catalog
from orbit.flow import Runner
from orbit.pilot import Service,atlas
from ultra.common import Refusal


class SharedCalculations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=Catalog()
        cls.example=json.loads((ROOT/"examples/orbit-inputs.json").read_text())["process_review"]

    def test_missing_runtime_preserves_browser_and_discovery(self):
        with patch("offline_cli.node_runtime",return_value=None):
            c=Catalog()
            self.assertTrue(c.lab_routes)
            for n in c.lab_routes:
                entry=c.describe(n)
                self.assertTrue(entry["on_device"])
                self.assertFalse(entry["available"])
                self.assertEqual(entry["permission"],"local_compute")
            with self.assertRaises(Refusal):
                Runner(c).plan(recipes.prepare("process_review",self.example))
            self.assertIn("PocketDevice.execute",atlas(c))
            with self.assertRaises(Refusal):
                labs.invoke("process.align",{})

    def test_descriptor_pin_corruption(self):
        with patch.dict("orbit.catalog.PINS",{"orbit/lab/process.js":"0"*64}):
            with self.assertRaises(Refusal):
                Catalog()

    @unittest.skipUnless(shutil.which("node"), "Local execution requires Node.js")
    def test_exact_resume_does_not_recalculate_a_verified_prefix(self):
        c=self.catalog
        runner=Runner(c)
        flow=recipes.prepare("process_review",self.example)
        token=runner.plan(flow)["plan_sha256"]
        seen=[]
        original=c.execute
        def fault(route,args):
            seen.append(route)
            if len(seen)==4:
                raise KeyboardInterrupt()
            return original(route,args)
        with patch.object(c,"execute",side_effect=fault):
            interrupted=runner.run(flow,token,"recover")
            self.assertEqual(interrupted["status"],"INTERRUPTED")
            self.assertNotIn("result",interrupted)
            self.assertEqual(interrupted["verified_prefix"],3)
            with self.assertRaises(Refusal):
                runner.run(flow,token,"recover")
            ok=runner.run(flow,token,"recover",resume=True)
            self.assertEqual(ok["status"],"EXECUTED")
            self.assertEqual(ok["reused_steps"],3)
            self.assertEqual(ok["result"]["repair"]["total_cost"],2)
            self.assertEqual(seen.count("process.build_log"),1)
            self.assertEqual(seen.count(seen[3]),2)
            self.assertEqual(len(seen),11)
            self.assertTrue(runner.run(flow,token,"recover")["replayed"])
            self.assertEqual(len(seen),11)
            altered=copy.deepcopy(flow)
            altered["inputs"]["remove_cost"]=50
            with self.assertRaises(Refusal):
                runner.run(altered,runner.plan(altered)["plan_sha256"],"recover")

    @unittest.skipUnless(shutil.which("node"), "Local execution requires Node.js")
    def test_malformed_result_and_disagreement_withhold_data(self):
        c=self.catalog
        flow=recipes.prepare("process_review",self.example)
        runner=Runner(c)
        token=runner.plan(flow)["plan_sha256"]
        original=labs.invoke
        def wrong(name,args):
            value=original(name,args)
            if name=="process.wait_hotspots":
                value["wait_seconds"]+=1
            return value
        with patch.object(labs,"invoke",side_effect=wrong):
            failed=runner.run(flow,token,"wrong")
        self.assertEqual(failed["status"],"STEP_REFUSED")
        self.assertEqual(failed["failed_step"],"idle")
        self.assertNotIn("result",failed)
        with patch.object(labs,"invoke",return_value={"events":["forged"]}):
            failed=runner.run(flow,token,"malformed")
        self.assertEqual(failed["verified_prefix"],0)
        self.assertNotIn("result",failed)
        with patch.object(labs,"invoke",side_effect=subprocess.TimeoutExpired("worker",15)):
            failed=runner.run(flow,token,"timeout")
        self.assertEqual(failed["status"],"TIMEOUT")
        self.assertNotIn("result",failed)

    @unittest.skipUnless(shutil.which("node"), "Verification requires Node.js")
    def test_fixed_runner_rejects_bad_frames_without_echo(self):
        for raw in (b"\xff",b"[]",b"{"*32,b'{"route":"marker","args":{},"args":{}}',
                    b'{"route":"marker","args":{}}',b"a"*530001):
            proc=subprocess.run([shutil.which("node"),str(labs.HERE/"runner.mjs")],
                                env=labs.ENV,input=raw,capture_output=True,timeout=12)
            self.assertEqual(proc.returncode,3)
            self.assertEqual(json.loads(proc.stdout)["status"],"REFUSED")
            self.assertNotIn(b"marker",proc.stdout)
            self.assertFalse(proc.stderr)

    def test_recipe_projections(self):
        s=Service(self.catalog)
        minimal={k:self.example[k] for k in ("columns","table","clock")}
        spec=s.tool("pocket_recipe",{"recipe":"process_observe","inputs":minimal})
        self.assertEqual(len(spec["steps"]),8)
        self.assertNotIn("repair",spec["return"])
        self.assertNotIn("model",spec["inputs"])
        with self.assertRaises(Refusal):
            s.tool("pocket_recipe",{"recipe":"process_observe","inputs":self.example})


if __name__=="__main__":
    unittest.main()

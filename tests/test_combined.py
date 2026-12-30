from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ultra.combined import Combined, core, Refusal
from ultra.common import digest

ROUTE="ultra.validation.point"


class Integration(unittest.TestCase):
    def test_missing_node(self):
        with patch.object(core,"node_runtime",return_value=None):
            rt=Combined()
            self.assertIn("research.window_stack",rt.catalog)
            self.assertNotIn(ROUTE,rt.catalog)
            with self.assertRaises(Refusal):
                rt.discover(route=ROUTE)

    def test_catalog_collision(self):
        with patch.object(core,"node_runtime",return_value="/fixture"),\
             patch.object(core,"manifest",return_value={"tools":[{"id":"research.event_overlap"}]}):
            with self.assertRaises(Refusal):
                Combined()

    @unittest.skipUnless(core.node_runtime(),"Requires trusted Node 22+")
    def test_authorization_and_replay(self):
        rt=Combined()
        self.assertEqual(len(rt.bundles),83)
        self.assertEqual(rt.tool("pocket_discover",{"query":ROUTE})["matches"][0]["route"],ROUTE)
        spec=rt.tool("pocket_discover",{"route":ROUTE})
        self.assertIn("actual",spec["input_schema"]["properties"])
        request=dict(route=ROUTE,arguments=dict(actual=[3,5],predicted=[2,6]))
        p=rt.tool("pocket_research",request)
        self.assertFalse(p["attempted"])
        go=dict(request,mode="execute",execute_authorized=True,plan_sha256=p["plan_sha256"],request_id="example")
        result=rt.tool("pocket_research",go)
        self.assertEqual(result["result"]["mae"],1)
        self.assertEqual(result["result_sha256"],digest(result["result"]))
        with patch.object(core,"request_local",side_effect=AssertionError):
            self.assertTrue(rt.tool("pocket_research",go)["replayed"])

    def test_mismatched_worker_bundle(self):
        with patch.object(core,"node_runtime",return_value="/fixture"):
            rt=Combined()
        bad=dict(status="EXECUTED",mode="execute",offline=True,route=ROUTE,
                 permission="local_compute",bundle_sha256="changed")
        with patch.object(core,"request_local",return_value=(bad,0)):
            with self.assertRaises(Refusal):
                rt.call(ROUTE,{},"execute")


if __name__=="__main__":
    unittest.main()

"""Readiness summary does not promote malformed future/legacy evidence."""
import contextlib
import io
import json
import pathlib
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class DoctorTypedEvidence(unittest.TestCase):
    def render(self,x,args=("--summary",)):
        with patch.object(sys,"argv",["pocket.py","doctor",*args]),patch.object(pocket,"inventory",return_value=x),contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(pocket.main(),0)
        return output.getvalue()
    def base(self):
        return {"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"bridge_present":True,"total":1,"executable":1,"references":0}
    def test_explicit_unrecognized_catalog_status_never_falls_back_to_present(self):
        for status in ("stale","UNVERIFIED",None,[],False):
            with self.subTest(status=status):
                x=self.base();x["catalog_status"]=status
                out=self.render(x)
                self.assertIn("Catalog: unknown",out)
                self.assertIn("Declared catalog: unknown",out)
                self.assertNotIn("Catalog: present",out)
        self.assertIn("Catalog: present",self.render(self.base()))
    def test_malformed_offline_and_bridge_evidence_not_truthy_or_counted(self):
        for offline in (None,[],{"registered":True,"node_on_path":"false"},{"registered":-1,"node_on_path":1},{"registered":"83","node_on_path":None},
                        {"registered":83,"node_on_path":"false","packs":{"fixture":82}}):
            with self.subTest(offline=offline):
                x=self.base();x.update(offline=offline,bridge_present="false")
                out=self.render(x)
                self.assertIn("Offline tools: unknown; Node status unknown",out)
                self.assertIn("Bridge: unknown",out)
                self.assertNotIn("Node on PATH",out)
        x=self.base();x["offline"]={"registered":83,"node_on_path":True,"packs":{"a":50,"b":33}}
        out=self.render(x);self.assertIn("83 registered; Node on PATH",out)
    def test_valid_empty_packs_and_raw_json_still_preserved(self):
        x=self.base();x["offline"]={"registered":0,"node_on_path":False,"packs":{}}
        x["bridge_present"]=False
        self.assertIn("0 registered; Node unavailable",self.render(x))
        self.assertIn("Bridge: missing",self.render(x))
        x["catalog_status"]="future status";x["bridge_present"]="false"
        self.assertEqual(json.loads(self.render(x,args=())),x)

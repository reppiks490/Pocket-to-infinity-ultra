import contextlib,io,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket
class DoctorSummary(unittest.TestCase):
    def run_doctor(self,args,inventory):
        with patch.object(sys,"argv",["pocket.py","doctor",*args]),patch.object(pocket,"inventory",return_value=inventory),contextlib.redirect_stdout(io.StringIO()) as o:
            code=pocket.main()
        return code,o.getvalue()
    def test_json_default_unchanged(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":False,"bridge_present":False}
        code,out=self.run_doctor([],x)
        self.assertEqual(code,0);self.assertEqual(json.loads(out),x)
    def test_summary_does_not_equate_metadata_with_execution(self):
        x={"offline":{"registered":83,"node_on_path":False},"catalog_available":False,"catalog_status":"invalid","bridge_present":True}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("83 registered",out)
        self.assertIn("Node unavailable",out)
        self.assertIn("Catalog: invalid",out)
        self.assertIn("Bridge: present; not a connectivity test",out)
    def test_legacy_inventory_present_is_not_runnable(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"bridge_present":True}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("Catalog: present",out)
        self.assertIn("Node on PATH (version not tested)",out)
        self.assertIn("Registration is not a completed invocation.",out)
        self.assertNotIn("Catalog: ready",out)
    def test_ready_catalog_does_not_imply_connectivity(self):
        x={"offline":{"registered":83,"node_on_path":False},"catalog_available":True,"catalog_status":"ready","bridge_present":False}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("Catalog: ready",out)
        self.assertIn("Bridge: missing",out)
        self.assertIn("Node unavailable",out)
        self.assertIn("Registration is not a completed invocation.",out)
if __name__=="__main__":unittest.main()

"""Replay the exact reviewed fixed candidate; no network or arbitrary input dispatch."""
import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import unittest

def get_files():
    p=pathlib.Path(__file__).resolve().parent
    return ((p/"csv_scale.py").read_text(),(p/"AQ03-V2-source.zip").read_bytes(),json.loads((p/"BENCHMARK.json").read_text()))

def invoke(source,blob,quick):
    return subprocess.run([sys.executable,"-I","-B","-c",source,*(["--quick"] if quick else [])],
      input=blob,capture_output=True,timeout=150)

class ScaleTests(unittest.TestCase):
    def test_exact_full_replay(self):
        source,blob,reference=get_files()
        p=invoke(source,blob,False)
        self.assertEqual(p.returncode,0,p.stderr)
        observed=json.loads(p.stdout)
        self.assertEqual(observed["exact"],reference["exact"])
        self.assertEqual([x["rows"] for x in observed["measurement"]["runs"]],[1001,10000,100003,500000])
        self.assertEqual([len(x["runs"]) for x in observed["measurement"]["runs"]],[2]*4)
        self.assertTrue(all(x["median_wall_ms"]>0 for x in observed["measurement"]["runs"]))
        self.assertEqual(observed["exact"]["scale"][-1]["expected_receipt"][-1]["width_mismatch"],100000)
    def test_quick_boundaries(self):
        source,blob,_=get_files()
        p=invoke(source,blob,True)
        self.assertEqual(p.returncode,0,p.stderr)
        o=json.loads(p.stdout)["exact"]
        self.assertEqual([x["expected_receipt"][-1]["rows"] for x in o["scale"]],[0,1,10,1001])
        self.assertEqual([x["expected_receipt"][-1]["chunks"] for x in o["scale"]],[0,1,1,1])
        self.assertEqual(o["scale"][2]["expected_receipt"][-1]["missing"],2)
        self.assertEqual(len(o["refusals"]),3)
    def test_pinned_archive_tamper(self):
        source,blob,_=get_files()
        for altered in [b"",blob[:-1],blob+b"x"]:
            p=invoke(source,altered,True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,b"")
            self.assertIn(b"unapproved",p.stderr)

if __name__=="__main__":
    unittest.main()

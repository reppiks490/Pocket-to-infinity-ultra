"""Validate benchmark replay and pin refusal from supplied AQ06 archive."""
import json,pathlib,subprocess,sys,unittest
EXPECTED="806ae42eed5cab8ed2252ca78219aa43efa708c93778fd7336dee70f6923e049"
if "HARNESS_SOURCE" not in globals():
    HARNESS_SOURCE=pathlib.Path(__file__).with_name("benchmark.py").read_text()
if "PINNED_ZIP" not in globals():
    PINNED_ZIP=sys.stdin.buffer.read(20000)
def run(blob):
    p=subprocess.run([sys.executable,"-I","-B","-c",HARNESS_SOURCE],input=blob,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def test_replay(self):
        rc,r=run(PINNED_ZIP);self.assertEqual(rc,0)
        self.assertEqual(r["deterministic_receipt_sha256"],EXPECTED)
        self.assertEqual([x["n"] for x in r["performance"]],[4,8,12,16])
        for x in r["performance"]:
            self.assertEqual(len(x["runs"]),3)
            self.assertTrue(all(v["elapsed_ns"]>0 and v["returncode"]==0 for v in x["runs"]))
    def test_pin_refusal(self):
        for invalid in (b"",PINNED_ZIP[:-1],PINNED_ZIP+b"x"):
            self.assertEqual(run(invalid),(2,{"error":"source_pin_mismatch"}))
if __name__=="__main__":unittest.main()

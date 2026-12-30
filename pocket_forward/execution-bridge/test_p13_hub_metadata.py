"""Normal local response completeness fixtures; no network or host calls."""
import unittest,json
from pathlib import Path
from pocket_executor import Executor,digest
C=json.loads(Path(__file__).with_name('p13-hub-metadata-cases.json').read_text())
class HubMetadataTests(unittest.TestCase):
 def test_receipt_truthfulness(self):
  for c in C:
   with self.subTest(case=c["label"]):
    calls=[];e=Executor(lambda url,*_:calls.append(url) or c["body"])
    r=e.run(c["route"],c["args"],"plan");self.assertEqual(r["status"],"READY_TO_TEST");self.assertEqual(calls,[])
    r=e.run(c["route"],c["args"],"execute")
    self.assertEqual(len(calls),1);self.assertTrue(r["attempted"])
    self.assertEqual(r["status"],"EXECUTED" if c["good"] else "PROVIDER_FAILED",r)
    if c["good"]:
     self.assertEqual(r["result_sha256"],digest(r["result"]));self.assertEqual(r["result"],c["expected"])
    else:
     self.assertNotIn("result",r);self.assertNotIn("result_sha256",r)
if __name__=="__main__":unittest.main()

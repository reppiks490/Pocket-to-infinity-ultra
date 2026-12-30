import json, unittest
from pathlib import Path
from pocket_executor import Executor
CASES=json.loads(Path(__file__).with_name("structured-cases.json").read_text())
class StructuredTests(unittest.TestCase):
 def test_cases(self):
  e=Executor(lambda *a: self.fail("Unexpected network call"))
  for c in CASES:
   with self.subTest(route=c["route"]):
    plan=e.run(c["route"],c["args"],"plan")
    self.assertEqual(plan["status"],"READY_TO_TEST",plan)
    out=e.run(c["route"],c["args"],"execute")
    self.assertEqual(out["status"],"EXECUTED",out)
    self.assertEqual(out["result"],c["expected"])
    self.assertEqual(e.run(c["route"],c["invalid"],"execute")["status"],"REFUSED")
    self.assertIsNotNone(e.describe(c["route"])["input_schema"])

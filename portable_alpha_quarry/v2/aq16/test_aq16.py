import json,sys,subprocess,unittest,xml.etree.ElementTree as E
SRC=sys.argv.pop(1)
def call(x):
 p=subprocess.run([sys.executable,"-I","-B","-c",SRC],input=json.dumps(x).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 return p.returncode,json.loads(p.stdout)
def fixture():
 return {"title":"Synthetic budget <X>","unit":"m²","total":"7","terms":[{"label":"Sensor & scale","variance":"10"},{"label":"Shared covariance","variance":"-3"},{"label":"Zero","variance":"0"}]}
class Tests(unittest.TestCase):
 def test_artifacts(self):
  rc,o=call(fixture());self.assertEqual(rc,0);self.assertTrue(o["reconciled"]);self.assertEqual(o["computed_total"],"7")
  root=E.fromstring(o["svg"]); ns={"s":"http://www.w3.org/2000/svg"}
  self.assertEqual(root.attrib["role"],"img");self.assertEqual(root.find("s:title",ns).text,"Synthetic budget <X>")
  self.assertIn("Sensor &amp; scale",o["html"]);self.assertIn("Shared covariance",o["text"]);self.assertIn("<table>",o["html"])
 def test_oracle_coordinates(self):
  rc,o=call(fixture());self.assertEqual(rc,0)
  self.assertEqual([(r["x"],r["width"]) for r in o["geometry"]],[(320,230),(251,69),(320,0)])
 def test_mismatch(self):
  x=fixture();x["total"]="6";rc,o=call(x);self.assertEqual(rc,0);self.assertFalse(o["reconciled"]);self.assertEqual(o["difference"],"1");self.assertIn("MISMATCH",o["text"])
 def test_exact_decimal(self):
  x=fixture();x["total"]="0.3";x["terms"]=[{"label":"A","variance":"0.1"},{"label":"B","variance":"0.2"}]
  rc,o=call(x);self.assertEqual(rc,0);self.assertTrue(o["reconciled"])
 def test_zero(self):
  x=fixture();x["total"]="0";x["terms"]=[{"label":"zero","variance":"0"}];rc,o=call(x);self.assertEqual(rc,0);self.assertEqual(o["geometry"][0]["width"],0)
 def test_invalid(self):
  for change in [{"total":"-1"},{"total":"NaN"},{"terms":[]},{"terms":[{"label":"a","variance":"1e3"}]},{"terms":[{"label":"a","variance":5}]},{"terms":[{"label":"a","variance":"-10"}]},{"terms":[{"label":"a","variance":"1"},{"label":"a","variance":"2"}]},{"extra":1}]:
   x=fixture();x.update(change);rc,o=call(x);self.assertEqual(rc,2);self.assertIn("error",o)
if __name__=="__main__": unittest.main()

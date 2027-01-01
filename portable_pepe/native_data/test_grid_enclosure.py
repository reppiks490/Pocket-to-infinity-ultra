import unittest,json,subprocess,shutil
from portable_enclosure import evaluate
class Test(unittest.TestCase):
 def test_boundary(self):
  for n in (1,2**53-1,2**53,2**53+1,10**32+1):
   r=evaluate({"bounds":["0",str(n-1)],"places":0})
   self.assertEqual(r["grid_points"],{"exact":str(n),"safe_number":n if n<2**53 else None})
 def test_precision(self):
  r=evaluate({"bounds":["0","1"],"places":32});self.assertEqual(r["grid_points"]["exact"],str(10**32+1));self.assertIsNone(r["grid_points"]["safe_number"])
  r=evaluate({"bounds":["1/1001","1/1000"],"places":2});self.assertEqual(r["grid_points"],{"exact":"0","safe_number":0});self.assertIsNone(r["inner"])
 @unittest.skipUnless(shutil.which('node'),'optional Node transport check')
 def test_node(self):
  r=evaluate({"bounds":["0","9007199254740992"],"places":0})
  q=subprocess.run(["node","-e","let x=JSON.parse(require('fs').readFileSync(0,'utf8'));if(BigInt(x.grid_points.exact)!==9007199254740993n||x.grid_points.safe_number!==null)process.exit(2);console.log(x.grid_points.exact)"],input=json.dumps(r),text=True,check=True,capture_output=True)
  self.assertEqual(q.stdout.strip(),"9007199254740993")
 def test_invalid(self):
  for o in [{"bounds":["1","0"],"places":0},{"bounds":["0","1"],"places":True},{"bounds":["0","1"],"places":33}]:
   with self.assertRaises(ValueError):evaluate(o)
if __name__=="__main__":unittest.main()

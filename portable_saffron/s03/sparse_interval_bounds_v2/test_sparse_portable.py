import unittest,json,subprocess
from sparse_portable import evaluate
class Test(unittest.TestCase):
 def test_states(self):
  a={"items":[{"id":"a","op":"add","left":["0","9007199254740992"],"right":["0","0"]},{"id":"b","op":"divide","left":["0","0"],"right":["0","1"]},{"id":"c","op":"add","right":None},{"id":"d","op":"add","left":9007199254740993,"right":False}],"places":0}
  r=evaluate(a);self.assertEqual(r["schema_version"],2);x,y,z,w=r["items"]
  self.assertEqual(x["grid"]["grid_points"],{"exact":"9007199254740993","safe_number":None})
  self.assertIsNone(y["grid"]);self.assertEqual(z["right_raw_json"],"null");self.assertNotIn("left_raw_json",z)
  self.assertEqual(w["left_raw_json"],"9007199254740993");self.assertEqual(w["right_raw_json"],"false")
  q=subprocess.run(["node","-e","let r=JSON.parse(require('fs').readFileSync(0,'utf8'));if(BigInt(r.items[0].grid.grid_points.exact)!==9007199254740993n||r.items[3].left_raw_json!=='9007199254740993')process.exit(2)"],input=json.dumps(r),text=True,check=True)
 def test_zero(self):
  r=evaluate({"items":[{"id":"a","op":"add","left":["1/1001","1/1000"],"right":["0","0"]}],"places":2})
  self.assertEqual(r["items"][0]["grid"]["grid_points"],{"exact":"0","safe_number":0})
 def test_max(self):
  r=evaluate({"items":[{"id":str(i),"op":"add","left":["0","1"],"right":["0","0"]} for i in range(64)],"places":32})
  self.assertEqual(r["bounded"],64);self.assertEqual(r["items"][-1]["grid"]["grid_points"]["exact"],str(10**32+1))
 def test_refusal(self):
  with self.assertRaises(ValueError):evaluate({"items":[{"id":"a","op":"add","left":float("nan")}],"places":0})
  with self.assertRaises(ValueError):evaluate({"items":[],"places":0})
if __name__=="__main__":unittest.main()

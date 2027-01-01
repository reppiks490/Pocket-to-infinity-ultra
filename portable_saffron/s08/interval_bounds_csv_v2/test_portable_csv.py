import unittest,json,csv,io,subprocess
from portable_csv import export,read_rows
class Test(unittest.TestCase):
 def test_v2(self):
  a={"items":[{"id":"a","op":"add","left":["0","9007199254740992"],"right":["0","0"]},{"id":"b","op":"add","left":9007199254740993},{"id":"c","op":"add","left":None},{"id":"d","op":"divide","left":["0","0"],"right":["0","1"]}],"places":0}
  s=export(a);r=read_rows(s);self.assertEqual(r[0]["detail"],2);x,y,z,w=r[-4:]
  self.assertEqual(x["grid_points_exact"],"9007199254740993");self.assertIsNone(x["grid_points_safe"]);self.assertEqual(y["left_raw_json"],"9007199254740993");self.assertEqual(z["left_raw_json"],"null");self.assertIsNone(z["right_raw_json"]);self.assertIsNone(w["grid_points_exact"])
  raw=list(csv.reader(io.StringIO(s,newline="")));v=json.dumps(raw[-4]);res=subprocess.run(["node","-e","const c=JSON.parse(require('fs').readFileSync(0,'utf8')).map(JSON.parse);if(BigInt(c[14])!==9007199254740993n||c[15]!==null)process.exit(2)"],input=v,text=True,check=True)
 def test_max(self):
  a={"items":[{"id":str(i),"op":"add","left":["0","1"],"right":["0","0"]} for i in range(64)],"places":32}
  r=read_rows(export(a));self.assertEqual(len(r),83);self.assertEqual(len(r[-1]),17);self.assertEqual(r[-1]["grid_points_exact"],str(10**32+1))
 def test_zero(self):
  a={"items":[{"id":"a","op":"add","left":["1/1001","1/1000"],"right":["0","0"]}],"places":2};r=read_rows(export(a))[-1];self.assertEqual(r["grid_points_exact"],"0");self.assertEqual(r["grid_points_safe"],0)
 def test_refusal(self):
  with self.assertRaises(ValueError):export({"items":[{"id":"a","op":"add","left":"x"*4095}],"places":0})
  with self.assertRaises(ValueError):read_rows("old\r\n")
if __name__=="__main__":unittest.main()

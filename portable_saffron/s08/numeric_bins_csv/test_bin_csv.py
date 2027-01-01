import unittest,json
from bin_csv import export,read_rows
class Test(unittest.TestCase):
 def test_sample(self):
  from pathlib import Path
  r=read_rows(export(json.loads(Path("example.json").read_text())))
  self.assertEqual(len(r),34);b=[x for x in r if x["kind"]=="bin"]
  self.assertEqual([(x["count"],x["weight"],x["weight_share"]) for x in b],[(1,"1/2","1/4"),(3,"3/2","3/4")])
  x=[v for v in r if v["kind"]=="outside" and v["id"]=="above"][0];self.assertIsNone(x["weight"])
 def test_max(self):
  a={"grid":{"mode":"uniform","lower":"0","upper":"1/1000","bins":64,"places":1},"items":[{"id":str(i),"value":str(i)+"/64000","weight":"1"} for i in range(64)]}
  r=read_rows(export(a));self.assertEqual(len(r),153);self.assertEqual(len(r[-1]),18);self.assertEqual(r[-1]["assignment"],63)
 def test_literal(self):
  a={"grid":{"mode":"explicit","edges":["0","1"]},"items":[{"id":"a","value":"é,\r\n","weight":False},{"id":"b","value":9007199254740993}]}
  r=read_rows(export(a));self.assertEqual(json.loads(r[-2]["value_raw_json"]),"é,\r\n");self.assertEqual(r[-1]["value_raw_json"],"9007199254740993")
 def test_refuse(self):
  a={"grid":{"mode":"explicit","edges":["0","1"]},"items":[{"id":"a","value":"x"*4095}]}
  with self.assertRaises(ValueError):export(a)
  with self.assertRaises(ValueError):read_rows("wrong\r\n")
if __name__=="__main__":unittest.main()

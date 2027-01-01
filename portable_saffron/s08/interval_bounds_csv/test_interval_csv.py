import unittest,json
from interval_csv import export,read_rows
class Test(unittest.TestCase):
 def test_states(self):
  a={"items":[{"id":"a","op":"multiply","left":["-2","3"],"right":["-4","5"]},{"id":"b","op":"divide","left":["0","0"],"right":["-1","1"]},{"id":"c","op":"add","right":None},{"id":"d","op":"add","left":'é,\r\n"',"right":False}],"places":2}
  r=read_rows(export(a));self.assertEqual(len(r),22);x,y,z,w=r[-4:]
  self.assertEqual(x["exact_lower"],"-12");self.assertEqual(x["outer_upper"],"15.00");self.assertEqual(x["grid_points"],2701)
  self.assertEqual(y["status"],"undefined_possible_zero");self.assertIsNone(y["exact_lower"])
  self.assertEqual((z["left_state"],z["right_state"]),("absent","null"))
  self.assertEqual(w["left_raw"],'é,\r\n"');self.assertIs(w["right_raw"],False)
 def test_max(self):
  a={"items":[{"id":str(i),"op":"add","left":["1/3","2/3"],"right":["0","0"]} for i in range(64)],"places":32}
  r=read_rows(export(a));self.assertEqual(len(r),82);self.assertEqual(r[-1]["outer_lower"],"0."+"3"*32)
 def test_refuse(self):
  a={"items":[{"id":"a","op":"add","left":"a"*4095}],"places":0}
  with self.assertRaises(ValueError):export(a)
  with self.assertRaises(ValueError):read_rows("wrong\r\n")
 def test_bound(self):
  a={"items":[{"id":"a","op":"add","left":"a"*4094}],"places":0}
  s=export(a);self.assertEqual(read_rows(s)[-1]["left_raw"],"a"*4094);self.assertEqual(s,export(a))
if __name__=="__main__":unittest.main()

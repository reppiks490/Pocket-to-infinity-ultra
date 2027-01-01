import unittest
from xml.etree import ElementTree as E
from geometry import render
NS={"s":"http://www.w3.org/2000/svg"}
class Test(unittest.TestCase):
 def test_nesting(self):
  a={"items":[{"id":"i","op":"add","left":["-1/3","2/3"],"right":["0","0"]}],"places":1}
  root=E.fromstring(render(a));lines=root.findall(".//s:line",NS)
  self.assertEqual([(x.get("x1"),x.get("x2")) for x in lines],[("100","452"),("121","441"),("132","420")])
 def test_empty_point(self):
  a={"items":[{"id":"a","op":"add","left":["1/31","1/30"],"right":["0","0"]},{"id":"b","op":"add","left":["0","0"],"right":["0","0"]},{"id":"c","op":"divide","left":["1","2"],"right":["-1","1"]}],"places":1}
  r=E.fromstring(render(a));t=" ".join(r.itertext());self.assertIn("No inner grid point",t);self.assertIn("undefined_possible_zero",t);self.assertEqual(len(r.findall(".//s:circle",NS)),3)
 def test_large_count(self):
  a={"items":[{"id":"a","op":"add","left":["0","9007199254740992"],"right":["0","0"]},{"id":"b","op":"divide","left":["0","0"],"right":["0","1"]}],"places":0}
  r=E.fromstring(render(a));lines=r.findall(".//s:line",NS);self.assertEqual(len(lines),3)
  self.assertTrue(all((x.get("x1"),x.get("x2"))==("100","452") for x in lines));self.assertIn("undefined_possible_zero"," ".join(r.itertext()))
 def test_max(self):
  a={"items":[{"id":str(i),"op":"add","left":["-1/3","2/3"],"right":["0","0"]} for i in range(64)],"places":32}
  r=E.fromstring(render(a));self.assertEqual(len(r.findall(".//s:line",NS)),192)
if __name__=="__main__":unittest.main()

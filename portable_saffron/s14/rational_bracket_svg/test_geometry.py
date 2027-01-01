import unittest,json
from xml.etree import ElementTree as ET
from geometry import render
NS={"s":"http://www.w3.org/2000/svg"}
class Test(unittest.TestCase):
 def test_exact(self):
  d={"items":[{"id":"p","value":"1/8"},{"id":"n","value":"-1/8"},{"id":"z","value":"0"}],"max_denominator":7,"tolerance":"0"}
  root=ET.fromstring(render(d));cs=root.findall(".//s:circle",NS)
  self.assertEqual([c.get("cx") for c in cs],["420","120","270"])
  self.assertEqual(root.get("viewBox"),"0 0 500 188")
 def test_max(self):
  d={"items":[{"id":str(i),"value":"-1/8"} for i in range(64)],"max_denominator":7,"tolerance":"0"}
  root=ET.fromstring(render(d));self.assertEqual(len(root.findall(".//s:circle",NS)),64)
 def test_missing(self):
  d={"items":[{"id":"a"},{"id":"b","value":None},{"id":"c","value":" "}],"max_denominator":7,"tolerance":"0"}
  root=ET.fromstring(render(d));self.assertEqual(len(root.findall(".//s:circle",NS)),0)
  self.assertEqual(len(root.findall(".//s:line",NS)),0)
if __name__=="__main__":unittest.main()

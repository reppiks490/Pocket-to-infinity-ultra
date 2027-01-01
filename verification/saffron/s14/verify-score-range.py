"""Independent exact interval source geometry including point marker, no rendered claim."""
import json
from fractions import Fraction as F
from xml.etree import ElementTree as ET
from render_score import range_svg
count=points=0
for i in range(101):
 for j in (i,100):
  lo=F(i);hi=F(j);t=F((i*17)%101);e=ET.fromstring(range_svg({"lower_percent":str(lo),"upper_percent":str(hi)},str(t)))
  assert e.attrib["viewBox"]=="0 0 1000 80"
  a,b,c=[int(e.attrib[k]) for k in ("data-lower","data-upper","data-threshold")]
  assert a==50+9*i and b==50+9*j and c==50+9*t
  rect=e.findall("rect")[1];assert int(rect.attrib["x"])==a and int(rect.attrib["width"])==b-a
  circles=e.findall("circle");assert bool(circles)==(lo==hi)
  if circles:assert int(circles[0].attrib["cx"])==a and int(circles[0].attrib["r"])>0;points+=1
  assert e.find("desc") is not None;count+=1
for i in range(100):
 lo=F(i*3+1,3);hi=min(F(100),lo+F(2,7));t=F((i*11)%100)
 e=ET.fromstring(range_svg({"lower_percent":str(lo),"upper_percent":str(hi)},str(t)))
 a,b=[int(e.attrib[k]) for k in ("data-lower","data-upper")]
 assert F(a)<=50+lo*9<F(a+1) and F(b-1)<50+hi*9<=F(b)
 assert 50<=a<=b<=950
 count+=1
assert "<svg" not in range_svg({"lower_percent":None,"upper_percent":None},"70")
print(json.dumps({"original_ref":"688ef2e9f5bbe322cc853ad3d0563c53af7b9909","corrected_ref":"7d0ab7079459b781d1a8929e1aabe76b22c7094e","source_sha256":"c8c0deedfc49792cbc8d6fba3af42d3f7ea04645f3b929d90aeea76049d04980","command":"python3 -B verify-score-range.py","geometry_cases":count,"point_marker_cases":points,"prior_zero_width_marker_missing":True,"no_data_refuses_diagram":True,"scope":"SVG source geometry only, no rendered pixels, accessibility or viewport"},sort_keys=True,indent=2))

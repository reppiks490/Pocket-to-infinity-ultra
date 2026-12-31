"""Direct isolated SVG geometry checks; no renderer or external resource."""
import hashlib,json
from pathlib import Path
from xml.etree import ElementTree as ET
PIN="52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4"
assert hashlib.sha256(Path(__file__).with_name("roadmap.py").read_bytes()).hexdigest()==PIN
from roadmap import schedule,gantt
S={"s":"http://www.w3.org/2000/svg"}
out=[]
for serial in (False,True):
 p={"start":"2026-12-28","holidays":["2027-01-01"],"tasks":[{"id":f"T{i:02}","title":'<tag>é & 🐸' if i==0 else "Task","owner":"A" if serial else f"Owner {i:02}","days":30,"depends":[]} for i in range(40)]}
 plan=schedule(p);b=gantt(plan);root=ET.fromstring(b)
 # Model is a 30-day common parallel horizon or 1200-day single-label serial horizon.
 days=1200 if serial else 30;unit=max(3,(760+days-1)//days);w=404+days*unit+246
 assert int(root.get("width"))==w and root.get("viewBox").split()[2]==str(w)
 h=int(root.get("height"))
 for i in range(40):
  r=root.find(f".//s:rect[@id='bar-T{i:02}']",S);assert r is not None
  x=404+(30*i*unit if serial else 0);assert int(r.get("x"))==x and int(r.get("width"))==30*unit
  assert int(r.get("y"))>=122 and int(r.get("y"))+int(r.get("height"))<=h
 assert not root.findall(".//s:script",S) and b"&lt;tag&gt;" in b and b"<tag>" not in b
 assert b==gantt(schedule(dict(p,tasks=list(reversed(p["tasks"])))))
 assert (404+(days-1)*unit+unit)==w-246
 out.append(dict(serial=serial,days=days,bars=40,width=w,height=h,unit=unit,svg_sha256=hashlib.sha256(b).hexdigest(),reverse_exact=True))
bad=schedule(p);bad["tasks"][0]["finish"]="2026-12-28"
try:gantt(bad)
except ValueError:pass
else:raise AssertionError("inconsistent date accepted")
print(json.dumps(dict(source_sha256=PIN,cases=out,inconsistent_model_refused=True,grade="actual isolated SVG XML geometry only; no bitmap or rendered pixels"),indent=2,sort_keys=True))

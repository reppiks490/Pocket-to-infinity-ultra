import hashlib,json,platform,re
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from pathlib import Path
p=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return (p/n).read_bytes()
class Tables(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.tables=[];self.heading=[];self.capture=None;self.text="";self.current=None;self.row=None
 def handle_starttag(self,tag,attrs):
  if tag=="table":self.current={"caption":"","rows":[],"scopes":[]}
  if tag=="tr" and self.current is not None:self.row=[]
  if tag in ("caption","th","td","h1","h2"):
   self.capture=tag;self.text=""
   if tag=="th":self.current["scopes"].append(dict(attrs).get("scope"))
 def handle_data(self,d):
  if self.capture:self.text+=d
 def handle_endtag(self,tag):
  if self.capture==tag:
   if tag in ("h1","h2"):self.heading.append([tag,self.text])
   elif tag=="caption":self.current["caption"]=self.text
   else:self.row.append(self.text)
   self.capture=None
  if tag=="tr" and self.current is not None:self.current["rows"].append(self.row);self.row=None
  if tag=="table":self.tables.append(self.current);self.current=None
html=read("example.html").decode();txt=read("example.txt").decode();e=json.loads(read("example.expected.json"))
assert e["html"]==html and e["text"]==txt
assert sha(read("example.html"))==e["hashes"]["html_sha256"] and sha(read("example.txt"))==e["hashes"]["text_sha256"]
assert sha(read("dashboard.py"))==e["hashes"]["source_sha256"]
assert sha(json.dumps(e["report"],sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode())==e["hashes"]["report_sha256"]
q=Tables();q.feed(html)
headings=[["h1",e["report"]["title"]],["h2","UTC grid observations"],["h2","Declared duration and capacity"]];assert q.heading==headings
assert len(q.tables)==8
def as_text(t):return t["caption"]+"\n"+"\n".join(" | ".join(row) for row in t["rows"])+"\n"
cursor=0;matrices=[]
for t in q.tables:
 assert len(t["rows"])>=2 and all(len(row)==len(t["rows"][0]) for row in t["rows"])
 assert t["scopes"]==["col"]*len(t["rows"][0])+["row"]*(len(t["rows"])-1)
 block=as_text(t);pos=txt.index(block,cursor);cursor=pos+len(block)
 matrices.append({"caption":t["caption"],"rows":t["rows"],"matched_text_block":True})
assert as_text(q.tables[-1]) not in txt.rsplit("\n",3)[0]
ns="{http://www.w3.org/2000/svg}"
chart_exp=[[("Expected",3,3),("Union",2,3),("Common",1,3),("Uncovered",1,3)],[("Over",2,4),("At",1,4),("Under",1,4)]]
charts=[]
for svg,exp in zip(re.findall(r"<svg\b.*?</svg>",html,re.S),chart_exp,strict=True):
 root=ET.fromstring(svg);labels=[x.text for x in root.findall(ns+"text")]
 names=[];widths=[int(x.attrib["width"]) for x in root.findall(ns+"rect") if x.attrib.get("fill")=="#164d6c"]
 assert labels==[a for label,n,d in exp for a in (label,f"{n} / {d}")]
 assert widths==[295*n//d for _,n,d in exp if n]
 assert root.attrib["role"]=="img" and root.find(ns+"title") is not None and root.find(ns+"desc") is not None
 charts.append({"title":root.find(ns+"title").text,"labels":labels,"bar_widths":widths,"expected":exp})
print(json.dumps({"source_commit":"e130e65125ef5354dd0a926957f8e89e8e8628b4","source_sha256":sha(read("dashboard.py")),"artifact_sha256":{n:sha(read(n)) for n in ("example.html","example.txt","example.expected.json")},"python":platform.python_version(),"heading_order":headings,"tables":matrices,"svg_geometry":charts,"negative_control":"Truncated plaintext loses final table block; detected.","scope":"Actual independent static extraction of checked-in sample outputs, not repeat rendering or browser/accessibility certification. No source dependency executed."},indent=2))

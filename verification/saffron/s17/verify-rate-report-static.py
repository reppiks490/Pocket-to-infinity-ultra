"""Static report structure checks only; viewport/rendering explicitly not run."""
import hashlib,json,re
from html.parser import HTMLParser
from pathlib import Path
p=Path(__file__).with_name("report.html")
raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
assert digest=="755c625335fc334fa677965e65be035806f41e3038bab3d765fe70fba7397e41"
class Inspect(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[];self.viewport=[];self.line=[];self.headings=[];self.active=None;self.css=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append(tag)
        if tag=="meta" and a.get("name")=="viewport":self.viewport.append(a.get("content"))
        if "data-line" in a:self.line.append((a.get("data-page"),a["data-line"]))
        if tag in ("h1","h2","style"):self.active=tag
    def handle_endtag(self,tag):
        if tag==self.active:self.active=None
    def handle_data(self,data):
        if self.active=="style":self.css.append(data)
        elif self.active in ("h1","h2"):self.headings.append((self.active,data))
x=Inspect();x.feed(raw.decode("utf8"))
assert x.viewport==["width=device-width, initial-scale=1"]
assert x.line==[("1",str(i)) for i in range(1,21)]
assert x.headings==[("h1","Exact rate worksheet report"),("h2","Exact rate worksheet report"),("h2","Results"),("h2","Calculation rows"),("h2","Limitations")]
assert not set(x.tags)&{"script","iframe","form","link","object","embed"}
css="".join(x.css);h1=re.search(r"h1\{([^}]+)\}",css)[1]
assert "overflow-wrap:anywhere" in h1 and "white-space:pre-wrap" in h1
assert "main,section{max-width:100%;min-width:0}" in css
print(json.dumps({"grade":"static HTML structure and exact CSS only","report_sha256":digest,
 "viewport_meta":x.viewport,"headings":x.headings,"logical_line_count":len(x.line),
 "active_element_check":"none among inspected script/form/iframe/link/object/embed tags",
 "title_wrap_declared":True,"container_width_declared":True,
 "viewport_acceptance":[{"width":w,"horizontal_overflow":"NOT_RUN","actual_font_readability":"NOT_RUN","keyboard_focus":"NOT_RUN"} for w in (320,375,768)],
 "followup_protocol":"On an authorized local browser load exact static report, at 320/375/768 viewport verify document.scrollWidth <= viewport width, title wrapping, all 20 lines visible in source order, zoom/text scaling and print separately; no live deployment."},indent=2,sort_keys=True))

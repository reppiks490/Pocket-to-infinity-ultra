import json,hashlib,re,platform
from pathlib import Path
from html.parser import HTMLParser
from logical_pages_html import render
class P(HTMLParser):
    def __init__(self):super().__init__();self.css="";self.style=False;self.h1=False;self.title="";self.viewport=None;self.h1_attrs={}
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="style":self.style=True
        if t=="meta" and a.get("name")=="viewport":self.viewport=a.get("content")
        if t=="h1":self.h1=True;self.h1_attrs=a
    def handle_endtag(self,t):
        if t=="style":self.style=False
        if t=="h1":self.h1=False
    def handle_data(self,s):
        if self.style:self.css+=s
        if self.h1:self.title+=s
def wrap_selectors(css):
    return [sel.strip() for sel,style in re.findall(r"([^{}]+)\{([^{}]+)\}",css) if "overflow-wrap:anywhere" in style]
def run():
    receipt={"pages":[["Heading","Body"]],"heading_locations":[{"heading":"Heading","page":1,"line":1}],"text":"Heading\nBody","scope":"prewrapped logical lines; not physical print measurement"}
    cases=[]
    for title in ["W"*240,"Short heading"]:
        result=render({"title":title,"receipt":receipt});p=P();p.feed(result["html"])
        actual={"title_length":len(p.title),"title_preserved":p.title==title,"viewport":p.viewport,"wrap_selectors":wrap_selectors(p.css),"h1_attrs":p.h1_attrs}
        expected={"title_length":len(title),"title_preserved":True,"viewport":"width=device-width, initial-scale=1","wrap_selectors":[".line","h2"],"h1_attrs":{}}
        assert actual==expected
        cases.append({"id":"max-title" if len(title)==240 else "short-title","input":{"title":title,"receipt":receipt},"expected":expected,"actual":actual,"status":"PASS_STATIC_INSPECTION"})
    try:render({"title":"W"*241,"receipt":receipt})
    except ValueError as exc:actual=str(exc)
    else:raise AssertionError("title length cap")
    assert actual=="invalid line"
    cases.append({"id":"over-title","input":{"title":"W"*241,"receipt":receipt},"expected":"invalid line","actual":actual,"status":"EXPECTED_REFUSAL"})
    assert "h1" in wrap_selectors("h1{overflow-wrap:anywhere}") and "h1" not in cases[0]["actual"]["wrap_selectors"]
    return {"source_pin":"f35f45745c40616c65f58fff4de926ed70dfdd2a","source_sha256":hashlib.sha256(Path(__file__).with_name("logical_pages_html.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"finding":"candidate wraps logical lines and h2, but accepted 240-character unbroken h1 title has no explicit matching wrap selector or class; possible reflow gap, not measured overflow","countercontrol":"extra h1 wrap selector detected by static parser","viewport_measurements":{"320px":"NOT_RUN","375px":"NOT_RUN","768px":"NOT_RUN"},"scope":"static HTML returned by exact candidate, no browser, layout, print or accessibility certification"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))

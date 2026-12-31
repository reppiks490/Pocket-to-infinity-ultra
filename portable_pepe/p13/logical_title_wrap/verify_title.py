import json,hashlib,re
from html.parser import HTMLParser
from logical_pages_html import render
class P(HTMLParser):
    def __init__(self):
        super().__init__();self.section=None;self.title="";self.top="";self.css="";self.lines=[];self.line=False
    def handle_starttag(self,t,a):
        if t in ("title","h1","style"):self.section=t
        if "data-line" in dict(a):self.line=True;self.lines.append("")
        assert t not in ("script","iframe","link","object","embed")
        assert all(not k.startswith("on") and k not in ("href","src") for k,v in a)
    def handle_endtag(self,t):
        if t==self.section:self.section=None
        if t in ("p","h2"):self.line=False
    def handle_data(self,s):
        if self.section=="title":self.title+=s
        if self.section=="h1":self.top+=s
        if self.section=="style":self.css+=s
        if self.line:self.lines[-1]+=s
pos=neg=0
receipt={"pages":[["Heading","Body"]],"heading_locations":[{"heading":"Heading","page":1,"line":1}],"text":"Heading\nBody","scope":"prewrapped logical lines; not physical print measurement"}
for title in ("W"*240,"😀"*240,"漢字"*120,"x <tag> & literal","  Leading and trailing  "):
    x=render({"title":title,"receipt":receipt});p=P();p.feed(x["html"])
    rules={s.strip():b for s,b in re.findall(r"([^{}]+)\{([^{}]+)\}",p.css)}
    assert all("overflow-wrap:anywhere" in rules[k] for k in ("h1","h2",".line"))
    assert p.title==p.top==title and p.lines==["Heading","Body"]
    assert hashlib.sha256(x["html"].encode()).hexdigest()==x["html_sha256"]
    pos+=1
for title in ("W"*241,"\u0000", "  "):
    try:render({"title":title,"receipt":receipt})
    except ValueError:neg+=1
    else:raise AssertionError
print(json.dumps({"positive":pos,"refusals":neg,"scope":"Static title rendering and wrap declaration only, not actual layout."}))

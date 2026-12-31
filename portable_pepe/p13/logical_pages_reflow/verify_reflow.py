from html.parser import HTMLParser
import hashlib,json
from logical_pages_html import render
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.viewport=False;self.css='';self.style=False;self.line=False;self.text=[]
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="meta" and a.get("name")=="viewport":self.viewport=a.get("content")=="width=device-width, initial-scale=1"
        if t=="style":self.style=True
        if "data-line" in a:self.line=True;self.text.append("")
        assert not any(k.startswith("on") or k in ("src","href") for k,v in attrs)
        assert t not in ("script","iframe","link","object","embed")
    def handle_endtag(self,t):
        if t=="style":self.style=False
        if t in ("p","h2"):self.line=False
    def handle_data(self,s):
        if self.style:self.css+=s
        if self.line:self.text[-1]+=s
for body in ("W"*240,"中文字"*80,"😀"*240,"<tag>& original","  "):
    receipt={"pages":[["Heading",body]],"heading_locations":[{"heading":"Heading","page":1,"line":1}],"text":"Heading\n"+body,"scope":"prewrapped logical lines; not physical print measurement"}
    r=render({"title":"Original","receipt":receipt});p=Parse();p.feed(r["html"])
    assert p.viewport and p.css.count("overflow-wrap:anywhere")==2 and "break-after:page" in p.css
    assert p.text==["Heading",body] and r["html_sha256"]==hashlib.sha256(r["html"].encode()).hexdigest()
try:render({"title":"T","receipt":dict(receipt,pages=[["Heading","W"*241]],text="Heading\n"+"W"*241)})
except ValueError:pass
else:raise AssertionError
print(json.dumps({"positive":5,"refusals":1,"scope":"Static markup only, not measured viewport or print fit."}))

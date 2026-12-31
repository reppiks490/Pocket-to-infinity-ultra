"""Static-only conditional layout checks for fixed styled report."""
import sys,hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
from decimal import Decimal as D
p=Path(sys.argv[1]);raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest()
assert h=="f3624443200b4b9269d913841c6f55d34a42ed1ab081cc96962b92dcfefbdace"
s=raw.decode()
class Check(HTMLParser):
    def __init__(self):super().__init__();self.viewport=[];self.lines=[];self.active=[];self.headings=[];self.interactive=[]
    def handle_starttag(self,t,a):
        d=dict(a)
        if t=="meta" and d.get("name")=="viewport":self.viewport.append(d.get("content"))
        if "data-line" in d:self.lines.append(int(d["data-line"]))
        if t in ("h1","h2","h3"):self.headings.append(t)
        if t in ("script","iframe","object","embed","form","link") or any(k.startswith("on") for k,v in a):self.active.append(t)
        if t in ("a","button","input","select","textarea") or "tabindex" in d:self.interactive.append(t)
c=Check();c.feed(s)
assert c.viewport==["width=device-width, initial-scale=1"] and c.lines==list(range(1,14))
assert c.headings==["h1","h2","h2","h2","h2"] and not c.active and not c.interactive
style=re.search(r"<style>(.*?)</style>",s,re.S).group(1)
for token in ("box-sizing:border-box","width:100%;min-width:0","max-width:54rem","padding:clamp(0.75rem,3vw,2rem)","overflow-wrap:anywhere","font-size:1rem","line-height:1.6","@media(prefers-color-scheme:dark)","@media print"):
    assert token in style
cases=[]
for px in (320,375,768):
    for rem in (16,32):
        pad=max(D(rem)*D(".75"),min(D(px)*D(".03"),D(rem)*2))
        outer=min(D(px)-2*pad,D(rem)*54)
        inner=outer-2*pad-2
        assert inner>0
        cases.append({"nominal_width_px":px,"assumed_root_rem_px":rem,"conditional_content_width_px":str(inner),"viewport_measured":"NOT_RUN"})
print(json.dumps({"schema":"saffron-static-responsive-specimen-v1","source_ref":"98a26f256203b01e852166a6aea8c3f507d36db1","source_sha256":h,"logical_lines":13,"heading_tags":c.headings,"viewport":c.viewport,"interactive_elements":0,"conditional_cases":cases,"limitations":"Algebraic CSS box-width estimate assuming viewport equals available layout width, no scrollbars or user stylesheet. No computed layout, overflow, zoom, actual font or print measurement. No interactive elements, focus/touch not applicable to this specimen. Test 320/375/768 at normal and 200% with actual authorized browser; inspect overflow, readable titles and all 13 visible lines. No accessibility certification."},indent=2,sort_keys=True))

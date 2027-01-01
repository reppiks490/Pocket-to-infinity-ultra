"""Static source contrast and semantic structure; no browser engine."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib,json,re,math
p=Path(__file__).with_name("example.html");raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=="bdf5917bd25f43ebaeec14f30ecc4ea798fcd4eebaf71c1980fef0e69b93c184"
h=raw.decode()
def luminance(hex):
    t=[int(hex[i:i+2],16)/255 for i in (1,3,5)]
    l=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in t]
    return sum(x*w for x,w in zip(l,[.2126,.7152,.0722]))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
pairs=[("body","#142033","#eaf0f5"),("header","#ffffff","#142033"),("card body","#142033","#ffffff"),("label","#34455b","#ffffff"),("item heading/status","#124b60","#ffffff"),("print header","#142033","#ffffff")]
results=[]
for label,a,b in pairs:
    value=contrast(a,b);assert value>=4.5;results.append(dict(role=label,foreground=a,background=b,ratio=round(value,6)))
assert contrast("#aaaaaa","#ffffff")<4.5
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.headings=[];self.ids=set();self.refs=[];self.articles=0;self.dts=0;self.dds=0;self.active=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag in ("h1","h2","h3"):self.headings.append(tag)
        if "id" in d:assert d["id"] not in self.ids;self.ids.add(d["id"])
        if "aria-labelledby" in d:self.refs.append(d["aria-labelledby"])
        if tag=="article":self.articles+=1;assert "data-status" in d
        if tag=="dt":self.dts+=1
        if tag=="dd":self.dds+=1
        if tag in ("script","iframe","object","embed"):self.active.append(tag)
q=Parser();q.feed(h);assert q.headings.count("h1")==1 and q.headings.count("h2")==3 and q.headings.count("h3")==q.articles
assert set(q.refs)<=q.ids and q.dts==q.dds and not q.active
assert 'lang="en"' in h and 'name="viewport"' in h and 'overflow-wrap:anywhere' in h
assert 'minmax(min(100%,16rem),1fr)' in h and 'min-width:0' in h
assert not re.search(r'animation\s*:|transition\s*:',h)
print(json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),text_contrast=results,negative_low_contrast=round(contrast("#aaaaaa","#ffffff"),6),heading_counts={x:q.headings.count(x) for x in ("h1","h2","h3")},paired_description_terms=q.dts,labelled_sections=len(q.refs),item_cards=q.articles,active_elements=q.active,source_reflow_features=True,actual_browser="NOT_RUN",screen_reader="NOT_RUN",physical_print="NOT_RUN"),indent=2,sort_keys=True))

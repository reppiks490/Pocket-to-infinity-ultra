"""Source-only contrast, conditional layout and plain-text label acceptance."""
import hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
def lum(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c]
    return sum(x*y for x,y in zip(v,(.2126,.7152,.0722)))
def contrast(a,b):
    u,v=sorted((lum(a),lum(b)));return (v+.05)/(u+.05)
text=Path("example.html").read_text();css=re.search(r"<style>(.*?)</style>",text,re.S)[1]
colors=dict(re.findall(r"--([a-z]+):(#(?:[0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-f]))",css))
colors={k:(v if len(v)==7 else "#"+"".join(c*2 for c in v[1:])) for k,v in colors.items()}
pairs=[("ink","surface"),("ink","wash"),("muted","surface"),("muted","wash"),("accent","surface"),("accent","wash")]
ratios={a+"/"+b:round(contrast(colors[a],colors[b]),6) for a,b in pairs};assert min(ratios.values())>=4.5
assert contrast(colors["surface"],colors["surface"])==1
for marker in ("min-width:42rem","#items{min-width:56rem}","overflow:auto","minmax(min(100%,13rem),1fr)","gap:.65rem","padding:1rem","max-width:78rem","outline:3px solid var(--accent)","overflow-wrap:anywhere"):
    assert marker in css,marker
class P(HTMLParser):
    def __init__(self):super().__init__();self.regions=[];self.tags=[];self.text=[];self.tables=[]
    def handle_starttag(self,t,a):
        self.tags.append(t);d=dict(a)
        if t=="div" and d.get("role")=="region":self.regions.append((d.get("tabindex"),d.get("aria-label")))
        if t=="table":self.tables.append(d["id"])
    def handle_data(self,t):self.text.append(t)
p=P();p.feed(text);assert p.tables==["items"];assert len(p.regions)==1 and all(t=="0" and label for t,label in p.regions)
assert not {"script","iframe","form"}&set(p.tags)
from render_score import render
req=json.loads(Path("example.json").read_text());req["observations"][0]["earned"]=False
q=P();q.feed(render(req))
for label in ("Observed","Absent","Missing","Null","Blank","Invalid","Unresolved"):
    assert label in p.text+q.text,label
sizes=[]
for w in (320,375,768,1280):
    available=min(w,1248)-32;inner=available-2
    cards=min(4,max(1,int((available+10.4)//(208+10.4))))
    sizes.append({"conditional_viewport_px":w,"cards":cards,"item_table_scroll_px":max(0,896-inner)})
graphic={"fill_vs_track":contrast("#0d5c63","#c9d5df"),"dark_threshold_vs_track":contrast("#172b3c","#c9d5df"),"white_outline_vs_fill":contrast("#ffffff","#0d5c63"),"prior_dark_vs_fill":contrast("#172b3c","#0d5c63")}
assert min(graphic[k] for k in ("fill_vs_track","dark_threshold_vs_track","white_outline_vs_fill"))>=3 and graphic["prior_dark_vs_fill"]<3
assert 'stroke="#fff" stroke-width="7"' in text and 'stroke="#172b3c" stroke-width="3"' in text
assert 'role="img" aria-labelledby="range-title range-desc"' in text
print(json.dumps({"graphic":{k:round(v,6) for k,v in graphic.items()},"source_ref":"7d0ab7079459b781d1a8929e1aabe76b22c7094e","html_sha256":hashlib.sha256(Path("example.html").read_bytes()).hexdigest(),"script":"python3 -B verify-score-layout.py","token_pairs":ratios,"same_color_negative":1,"labels":7,"labeled_focusable_regions":1,"conditional_geometry":sizes,"assumption":"16px root, available width equals viewport, no scrollbar or font measurement. Source-only; actual browser, screen reader, keyboard, zoom and print NOT RUN."},indent=2,sort_keys=True))

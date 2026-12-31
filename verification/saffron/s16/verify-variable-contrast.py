"""Stored comparative report declared colors and conditional SVG scaling."""
import hashlib,json,platform,re
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET
p=Path("variable-report.json");raw=p.read_bytes();j=json.loads(raw);h=j["html"]
assert "background:#fff" in h and "font:1rem/1.6" in h and ".chart{max-width:100%;height:auto" in h and ".scroll{overflow-x:auto}" in h
def rgb(c):
    s=c.removeprefix("#")
    if len(s)==3:s="".join(x*2 for x in s)
    return [int(s[i:i+2],16)/255 for i in (0,2,4)]
def lum(c):
    v=[n/12.92 if n<=.04045 else ((n+.055)/1.055)**2.4 for n in rgb(c)]
    return sum(a*b for a,b in zip(v,(.2126,.7152,.0722)))
cases=[]
for id,a,b,t,expected in [("body-text","#102039","#fff",4.5,True),("header-text","#fff","#183c75",4.5,True),("table-border","#53667b","#fff",3,True),("data-fill","#183c75","#e5eaf1",3,True),("track-outline","#102039","#fff",3,True),("track-fill","#e5eaf1","#fff",3,False)]:
    assert a in h and b in h
    x,y=sorted([lum(a),lum(b)]);r=(y+.05)/(x+.05);got=r>=t;assert got==expected
    cases.append(dict(id=id,foreground=a,background=b,threshold=t,ratio=round(r,6),expected=expected,actual=got,status="STATIC_PASS"))
assert (1.05)/(lum("#777")+.05)<4.5
plots=[]
for x in re.findall(r"<svg\b.*?</svg>",h,re.S):
    root=ET.fromstring(x);ns="{http://www.w3.org/2000/svg}"
    assert root.attrib["role"]=="img";assert root.attrib["viewBox"].split()[2]=="560"
    ids=root.attrib["aria-labelledby"].split();assert set(ids)=={z.attrib["id"] for z in [root.find(ns+"title"),root.find(ns+"desc")]}
    labels=[t.text for t in root.findall(ns+"text")];assert labels
    plots.append(dict(viewBox=root.attrib["viewBox"],labels=labels))
assert len(plots)==2 and h.count("<caption>")==5 and h.count('class="scroll"')==2
scales=[]
for width in (320,375,768):
    svg_width=min(560,width-32);scale=Fraction(svg_width,560)
    scales.append(dict(viewport_css_px=width,assumed_rem_css_px=16,svg_width_css_px=svg_width,conditional_inherited_16px_text_css_px=str(16*scale),bar_height_css_px=str(20*scale)))
print(json.dumps(dict(source_pin="d21ec280db9dab04da048b34666b583756343eb6",source_sha256=hashlib.sha256(raw).hexdigest(),html_sha256=hashlib.sha256(h.encode()).hexdigest(),python=platform.python_version(),cases=cases,plots=plots,conditional_scales=scales,table_captions=5,scroll_wrappers=2,negative_control="#777 fails 4.5 on white; low track fill is numerically below 3 and has outline.",limits="Stored JSON HTML static inspection only; actual SVG width/font inheritance, keyboard scroll, focus, mobile, screen reader and conformance not verified."),sort_keys=True,indent=2))

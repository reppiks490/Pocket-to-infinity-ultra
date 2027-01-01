"""Declared static palette check, not rendering or accessibility certification."""
import json,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from finite_period_svg import render
def luminance(s):
    a=[int(s[i:i+2],16)/255 for i in (1,3,5)]
    a=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a]
    return sum(v*w for v,w in zip(a,(.2126,.7152,.0722)))
def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
def main():
    h=Path("example.html").read_bytes();s=Path("example.svg").read_bytes();t=h.decode();root=ET.fromstring(s)
    pairs=[("body","#172b4d","#f4f7fb",4.5),("panel text","#172b4d","#ffffff",4.5),("header","#172b4d","#e9eff8",4.5),("known text","#0d603e","#ffffff",4.5),("unavailable text","#70411b","#ffffff",4.5),("table rule","#66758a","#ffffff",3),("table rule header","#66758a","#e9eff8",3),("SVG title","#172b4d","#f4f7fb",4.5),("SVG observed index green","#172b4d","#e5f4ed",4.5),("SVG observed index blue","#172b4d","#e9eff8",4.5),("SVG missing index","#172b4d","#fff3e5",4.5),("SVG observed code green","#0d603e","#e5f4ed",4.5),("SVG inversion code blue","#172b4d","#e9eff8",4.5),("SVG missing code","#70411b","#fff3e5",4.5),("SVG outline green","#66758a","#e5f4ed",3),("SVG outline blue","#66758a","#e9eff8",3),("SVG outline missing","#66758a","#fff3e5",3),("SVG outline page","#66758a","#f4f7fb",3)]
    for p,a,b,_ in pairs[:7]:
        assert a in t and (b in t or b=="#ffffff" and "#fff" in t)
    roots=[root,ET.fromstring(render({"positions":[{"value":"0"}]*2,"periods":[1]})),ET.fromstring(render({"positions":[{},{}],"periods":[1]}))]
    states={x.attrib["data-state"] for r in roots for x in r.iter() if "data-state" in x.attrib}
    assert states=={"verified","disproven","compatible_with_observations","unobserved"}
    colors={v for r in roots for x in r.iter() for k,v in x.attrib.items() if k in ("fill","stroke")}
    pairs.extend([("SVG unobserved index","#172b4d","#ffffff",4.5),("SVG unobserved code","#172b4d","#ffffff",4.5),("SVG outline unobserved","#66758a","#ffffff",3)])
    for p,a,b,_ in pairs[7:]:assert a in colors and b in colors
    out=[]
    for key,a,b,minr in pairs:
        r=ratio(a,b);out.append(dict(name=key,foreground=a,background=b,ratio=round(r,6),threshold=minr,pass_threshold=r>=minr))
    assert all(x["pass_threshold"] for x in out) and ratio("#ffffff","#ffffff")==1 and ratio("#c6cfdb","#ffffff")<3
    return {"states":sorted(states),"pairs":out,"negative_control":"white on white fails; decorative panel outline not rated as essential","html_sha256":hashlib.sha256(h).hexdigest(),"svg_sha256":hashlib.sha256(s).hexdigest(),"scope":"Declared sRGB palette only; actual rendered layout, contrast, focus, screen-reader, mobile not verified"}
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))

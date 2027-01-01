"""Declared static palette check, not rendering or accessibility certification."""
import json,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
def luminance(s):
    a=[int(s[i:i+2],16)/255 for i in (1,3,5)]
    a=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a]
    return sum(v*w for v,w in zip(a,(.2126,.7152,.0722)))
def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
def main():
    h=Path("example.html").read_bytes();s=Path("example.svg").read_bytes();t=h.decode();root=ET.fromstring(s)
    pairs=[("body","#172b4d","#f4f7fb",4.5),("panel text","#172b4d","#ffffff",4.5),("header","#172b4d","#e9eff8",4.5),("known text","#0d603e","#ffffff",4.5),("unavailable text","#70411b","#f4f7fb",4.5),("table rule","#66758a","#ffffff",3),("table rule header","#66758a","#e9eff8",3),("SVG main","#172b4d","#ffffff",4.5),("SVG page title","#172b4d","#f4f7fb",4.5),("SVG card stroke","#66758a","#f4f7fb",3),("SVG known","#0d603e","#ffffff",4.5),("SVG partial or unavailable","#70411b","#ffffff",4.5)]
    for p,a,b,_ in pairs[:7]:
        assert a in t and (b in t or b=="#ffffff" and "#fff" in t)
    colors={v for x in root.iter() for k,v in x.attrib.items() if k in ("fill","stroke")}
    for p,a,b,_ in pairs[7:]:assert a in colors and b in colors
    out=[]
    for key,a,b,minr in pairs:
        r=ratio(a,b);out.append(dict(name=key,foreground=a,background=b,ratio=round(r,6),threshold=minr,pass_threshold=r>=minr))
    assert all(x["pass_threshold"] for x in out) and ratio("#ffffff","#ffffff")==1 and ratio("#c6cfdb","#ffffff")<3
    return {"pairs":out,"negative_control":"white on white fails; decorative panel outline not rated as essential","html_sha256":hashlib.sha256(h).hexdigest(),"svg_sha256":hashlib.sha256(s).hexdigest(),"scope":"Declared sRGB palette only; actual rendered layout, contrast, focus, screen-reader, mobile not verified"}
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))

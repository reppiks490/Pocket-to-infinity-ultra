"""Static declared palette and eight-state SVG specimens, not runtime accessibility."""
import json,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from contingency_svg import render
def luminance(s):
    a=[int(s[i:i+2],16)/255 for i in (1,3,5)]
    a=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a]
    return sum(v*w for v,w in zip(a,(.2126,.7152,.0722)))
def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
def main():
    h=Path("example.html").read_bytes();s=Path("example.svg").read_bytes();t=h.decode()
    diag={'cells':[[{'value':1},{'value':0}],[{'value':0},{'value':1}]],'places':0,'mode':'half_even'}
    equal=dict(diag,cells=[[{'value':1}]*2]*2)
    roots=[ET.fromstring(s),ET.fromstring(render(diag)),ET.fromstring(render(equal))]
    states={x.attrib['data-state'] for r in roots for x in r.iter() if 'data-state' in x.attrib};assert states=={'above','below','zero','no_reference','absent','null','blank','invalid'}
    pairs=[('body','#172b4d','#f4f7fb',4.5),('panel text','#172b4d','#ffffff',4.5),('header','#172b4d','#e9eff8',4.5),('unavailable text','#70411b','#ffffff',4.5),('table rule','#66758a','#ffffff',3),('header rule','#66758a','#e9eff8',3),('SVG title and axis','#172b4d','#f4f7fb',4.5),('SVG above','#0d603e','#e5f4ed',4.5),('SVG below','#172b4d','#e9eff8',4.5),('SVG zero','#172b4d','#ffffff',4.5),('SVG no reference','#172b4d','#ffffff',4.5),('SVG missing','#70411b','#fff3e5',4.5),('SVG outline page','#66758a','#f4f7fb',3),('SVG outline above','#66758a','#e5f4ed',3),('SVG outline below','#66758a','#e9eff8',3),('SVG outline observed','#66758a','#ffffff',3),('SVG outline missing','#66758a','#fff3e5',3)]
    colors={v for r in roots for x in r.iter() for k,v in x.attrib.items() if k in ('fill','stroke')}
    for _,a,b,_ in pairs[:6]:assert a in t and (b in t or b=='#ffffff' and '#fff' in t)
    for _,a,b,_ in pairs[6:]:assert a in colors and b in colors
    out=[dict(name=p,foreground=a,background=b,ratio=round(ratio(a,b),6),threshold=c,pass_threshold=ratio(a,b)>=c) for p,a,b,c in pairs]
    assert all(x['pass_threshold'] for x in out) and ratio('#ffffff','#ffffff')==1 and ratio('#c6cfdb','#ffffff')<3
    return dict(states=sorted(states),pairs=out,html_sha256=hashlib.sha256(h).hexdigest(),svg_sha256=hashlib.sha256(s).hexdigest(),negative_control='white on white fails; decorative panel border not essential',scope='Static declared sRGB palette and generated categorical specimens only; no rendered accessibility, focus, mobile or browser proof.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))

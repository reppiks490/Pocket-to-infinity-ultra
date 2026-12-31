"""Static calibration sample contrast and conditional scale; no rendering."""
import re,json,hashlib,platform
from pathlib import Path
from fractions import Fraction
p=Path("sample-output.html");raw=p.read_bytes();s=raw.decode()
assert "background:white" in s and 'fill="white"' in s and 'viewBox="0 0 420 810"' in s
assert "max-width:26rem" in s and "padding:0 1rem" in s and 'font-size="12"' in s
def L(h):
    h=h.lstrip("#")
    if len(h)==3:h="".join(x*2 for x in h)
    a=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return sum(v*w for v,w in zip([x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in a],(.2126,.7152,.0722)))
cases=[]
for name,color,threshold,expected in [("text","#172337",4.5,True),("marker","#164e78",3,True),("marker-border","#101820",3,True),("dashed-reference","#555",3,True),("grid","#d7dde5",3,False),("table-border","#8b96a6",3,False)]:
    assert color in s
    ratio=(1.05)/(L(color)+.05)
    actual=ratio>=threshold
    assert actual==expected,(name,ratio)
    cases.append(dict(id=name,color=color,background="#ffffff",ratio=round(ratio,6),threshold=threshold,expected=expected,actual=actual,status="STATIC_PASS",note="Grid/table border contrast criterion is a numerical comparison, not a conclusion that decorative lines must meet it."))
assert (1.05)/(L("#777")+.05)<4.5
scales=[]
for viewport in [320,375,768]:
    width=min(viewport-32,26*16)
    scale=Fraction(width,420)
    scales.append(dict(viewport_css_px=viewport,svg_width_css_px=width,label_css_px=str(12*scale),marker_diameter_css_px=str(8*scale),scope="conditional, 16px rem and no additional layout constraints"))
assert s.count('scope="col"')==10 and s.count('scope="row"')==8 and s.count("<caption>")==2
assert s.count('data-side="candidate"')==3 and s.count('data-side="baseline"')==3
print(json.dumps(dict(source_pin="300f23890226745487e84fbe8cdf1cd8a8d4e66a",source_sha256=hashlib.sha256(raw).hexdigest(),python=platform.python_version(),cases=cases,conditional_scales=scales,table_fallback=dict(captions=2,column_headers=10,row_headers=8,markers=6),negative_control="#777 fails 4.5 against white",limits="Static HTML and numerical source analysis only, not rendered, accessibility tree, focus, mobile, text-size or conformance verification."),sort_keys=True,indent=2))

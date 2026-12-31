"""Static color and conditional layout audit for exact report source."""
import hashlib,json,re,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="7a9ca124c20c5c854f75944a3acf6e222185a387b46bc9ebb43441b1b78e1eda"
css=raw.decode().split('CSS="""',1)[1].split('"""',1)[0]
def luminance(h):
    vals=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    linear=[v/12.92 if v<=0.04045 else ((v+.055)/1.055)**2.4 for v in vals]
    return sum(w*v for w,v in zip((.2126,.7152,.0722),linear))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
pairs=[]
for fg in ("#f3f7fb","#c5d4e5","#8ee8d1"):
    for bg in ("#101827","#1c2a3e"):
        assert fg in css and bg in css
        r=contrast(fg,bg);assert r>=4.5
        pairs.append({"fg":fg,"bg":bg,"ratio":round(r,6),"threshold":4.5})
assert contrast("#1c2a3e","#1c2a3e")==1
assert contrast("#8ee8d1","#1c2a3e")>=3
for token in ("box-sizing:border-box","overflow-wrap:anywhere","minmax(min(100%,12rem),1fr)","min-width:0","overflow-x:auto","table-layout:fixed","focus-visible"):
    assert token in css
# Conditional CSS arithmetic, assuming 16 px root, viewport and no extra scrollbar.
widths=[]
for vw in (320,375,768):
    pad=max(12,min(.03*vw,32));content=min(vw,68*16)-2*pad
    min_col=min(content,12*16);cols=max(1,min(4,int((content+12)/(min_col+12))))
    col=(content-12*(cols-1))/cols
    assert col>=min_col-1e-8
    widths.append({"viewport_px":vw,"main_padding_each_px":pad,"available_px":round(content,2),"conditional_card_columns":cols,"conditional_card_width_px":round(col,2),"actual_runtime":"NOT_RUN"})
print(json.dumps({"scope":"static exact CSS values; no browser rendering, viewport, focus interaction, print or certification","source_sha256":hashlib.sha256(raw).hexdigest(),"text_pairs":pairs,"same_color_control":1,"focus_outline_ratio":round(contrast("#8ee8d1","#1c2a3e"),6),"conditional_widths":widths},sort_keys=True,indent=2))

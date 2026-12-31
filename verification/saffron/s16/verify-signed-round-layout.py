"""Static report contrast and conditional widths at 16px root, not browser measurement."""
import hashlib,json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes();h=hashlib.sha256(raw).hexdigest()
assert h=="f4ef87cde22f319f2151b6b821edee986591c3a6823b005e762d29742bc6fed2"
css=raw.decode().split('CSS="""',1)[1].split('"""',1)[0]
def luminance(s):
    a=[int(s[i:i+2],16)/255 for i in (1,3,5)]
    return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),a))
def ratio(a,b):
    lo,hi=sorted([luminance(a),luminance(b)]);return (hi+.05)/(lo+.05)
pairs=[]
for fg in ("#f3f7fb","#c5d4e5","#8ee8d1","#fbd38d"):
    for bg in ("#101827","#1c2a3e"):
        assert fg in css and bg in css
        r=ratio(fg,bg);assert r>=4.5;pairs.append({"fg":fg,"bg":bg,"ratio":round(r,6)})
assert ratio("#1c2a3e","#1c2a3e")==1
assert "td.adjusted{color:#fbd38d}" in css
for token in ("box-sizing:border-box","overflow-wrap:anywhere","minmax(min(100%,12rem),1fr)","min-width:0","overflow-x:auto","table-layout:fixed","min-width:65rem","focus-visible"):
    assert token in css
widths=[]
for vw in (320,375,768,1280):
    pad=max(12,min(.03*vw,32));content=min(vw,76*16)-2*pad
    min_col=min(content,192);cols=max(1,min(4,int((content+12)/(min_col+12))))
    panel=content-34
    widths.append({"vw":vw,"card_columns":cols,"available_panel_px":round(panel,2),"table_min_px":1040,"conditional_local_scroll_px":round(max(0,1040-panel),2),"actual_viewport":"NOT_RUN"})
assert widths[0]["conditional_local_scroll_px"]>0 and widths[-1]["conditional_local_scroll_px"]==0
print(json.dumps({"scope":"static exact CSS conditional arithmetic; no actual viewport, focus, print, Save or accessibility certification","source_sha256":h,"text_pairs":pairs,"same_color_control":1,"focus_ratio":round(ratio("#8ee8d1","#1c2a3e"),6),"widths":widths},sort_keys=True,indent=2))

"""Static contrast and conditional card/table widths, not browser measurement."""
import hashlib,json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="0a54746cdd21d14a662e957f6bb0beb1a2ca712ed92b2b5bb8cefc5ebe88ba65"
css=raw.decode().split('CSS="""',1)[1].split('"""',1)[0]
def lum(h):
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return sum(k*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for k,x in zip((.2126,.7152,.0722),v))
def ratio(a,b):
    a,b=sorted((lum(a),lum(b)));return (b+.05)/(a+.05)
pairs=[]
for fg in ("#f3f7fb","#c5d4e5","#8ee8d1"):
    for bg in ("#101827","#1c2a3e"):
        assert fg in css and bg in css
        r=ratio(fg,bg);assert r>=4.5
        pairs.append({"fg":fg,"bg":bg,"ratio":round(r,6)})
assert ratio("#1c2a3e","#1c2a3e")==1
for token in ("box-sizing:border-box","overflow-wrap:anywhere","minmax(min(100%,12rem),1fr)","min-width:0","overflow-x:auto","table-layout:fixed","min-width:24rem","focus-visible"):
    assert token in css
widths=[]
for vw in (320,375,768):
    pad=max(12,min(.03*vw,32));content=min(vw,72*16)-2*pad
    min_col=min(content,192);cols=max(1,min(4,int((content+12)/(min_col+12))))
    panel=content-34 # 2×1rem padding, 2×1px borders
    table=max(panel,24*16)
    widths.append({"vw":vw,"card_columns":cols,"available_panel_px":round(panel,2),"table_min_px":384,"conditional_local_scroll_px":round(max(0,table-panel),2),"actual_viewport":"NOT_RUN"})
assert widths[0]["conditional_local_scroll_px"]>0 and widths[2]["conditional_local_scroll_px"]==0
print(json.dumps({"scope":"exact static CSS and conditional arithmetic at 16px root; actual rendering/keyboard/print/Save NOT_RUN","source_sha256":hashlib.sha256(raw).hexdigest(),"six_text_pairs":pairs,"same_color_control":1,"focus_ratio":round(ratio("#8ee8d1","#1c2a3e"),6),"widths":widths},sort_keys=True,indent=2))

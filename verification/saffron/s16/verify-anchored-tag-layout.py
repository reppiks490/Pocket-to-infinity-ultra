"""Static contrast and conditional width check for exact tag report CSS."""
import hashlib,re,json,sys,math
from pathlib import Path
PIN="547d6bcbd483d049c932a5dae5a8258dbe2b41700dcd1bb7c909986fb8685850"
def check(p):
    b=Path(p).read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
    css=re.search(r"<style>(.*?)</style>",b.decode(),re.S).group(1)
    for token in ("background:#edf2f7;color:#172537","background:#fff","background:#dbe6f0","color:#174770","color:#80500e","max-width:76rem","padding:1rem","min-width:46rem","overflow:auto","overflow-wrap:anywhere","white-space:pre-wrap","minmax(min(100%,12rem),1fr)","gap:.6rem"):
        assert token in css
    def lum(h):
        parts=[int(h[i:i+2],16)/255 for i in (1,3,5)]
        p=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in parts]
        return .2126*p[0]+.7152*p[1]+.0722*p[2]
    def ratio(a,b):
        x,y=lum(a),lum(b);return (max(x,y)+.05)/(min(x,y)+.05)
    pairs=[("body","#172537","#edf2f7"),("table and cards","#172537","#ffffff"),("table headers","#172537","#dbe6f0"),("hash code","#174770","#ffffff"),("warning","#80500e","#ffffff")]
    contrasts=[{"role":role,"fg":fg,"bg":bg,"ratio":round(ratio(fg,bg),6)} for role,fg,bg in pairs]
    assert min(x["ratio"] for x in contrasts)>=4.5 and ratio("#ffffff","#ffffff")==1
    widths=[]
    for viewport in (320,375,768,1280):
        main=min(viewport-32,76*16);section=main-32-2
        widths.append({"viewport":viewport,"main_content":main,"section_content":section,"minimum_local_scroll":max(0,46*16-section),"conditional_card_columns":min(4,max(1,math.floor((main+9.6)/(192+9.6))))})
    return {"source_sha256":PIN,"source_head":"89962148f16788163fa0d7456c8cf9e3467f3e5a","contrast_threshold":4.5,"contrasts":contrasts,"same_white_control":1,"root_assumption_px":16,"widths":widths,"scope":"Static CSS arithmetic, no actual viewport, keyboard, print, zoom, accessibility certification or assistive technology. Table intrinsic content can exceed minimum."}
if __name__=="__main__":print(json.dumps(check(sys.argv[1]),sort_keys=True,indent=2))

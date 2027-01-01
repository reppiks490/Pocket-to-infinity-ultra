"""Declared static palette check; not actual rendering or WCAG certification."""
import json,sys,hashlib
from pathlib import Path
def luminance(h):
    x=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    y=[v/12.92 if v<=0.04045 else ((v+.055)/1.055)**2.4 for v in x]
    return sum(a*b for a,b in zip(y,(.2126,.7152,.0722)))
def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)
def main():
    html,svg=[Path(p).read_text() for p in sys.argv[1:]]
    pairs=[("body","#172b4d","#f8fafc",4.5,html),("card/table text","#172b4d","#ffffff",4.5,html),("header","#ffffff","#172b4d",4.5,html),("muted","#475569","#f8fafc",4.5,html),("focus against white","#0f766e","#ffffff",3,html),("svg label","#172b4d","#ffffff",4.5,svg),("svg unavailable text","#475569","#ffffff",4.5,svg),("svg observed text","#ffffff","#0f766e",4.5,svg),("svg cell outline","#334155","#ffffff",3,svg)]
    checks=[]
    for name,a,b,threshold,source in pairs:
        assert a in source and b in source
        q=ratio(a,b);assert q>=threshold
        checks.append({"name":name,"foreground":a,"background":b,"ratio":round(q,6),"threshold":threshold,"pass":True})
    negative=ratio("#cbd5e1","#ffffff");assert negative<3
    out={"checks":checks,"minimum":min(x["ratio"] for x in checks),"negative_control_ratio":round(negative,6),"negative_control_rejected":True,"limitations":"Declared palette pairs only; no actual raster, browser viewport, font fit, screen reader or accessibility certification. Pale divider not counted as an essential standalone mark."}
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()

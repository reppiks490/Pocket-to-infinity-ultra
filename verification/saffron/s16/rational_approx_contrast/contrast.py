import json,re,hashlib
from pathlib import Path
def luma(s):
 c=[int(s[i:i+2],16)/255 for i in (1,3,5)]
 rgb=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
 return sum(x*y for x,y in zip(rgb,(.2126,.7152,.0722)))
def contrast(a,b):
 hi,lo=sorted((luma(a),luma(b)),reverse=True);return (hi+.05)/(lo+.05)
def run():
 h=Path("example.html").read_text();g=Path("example.svg").read_text()
 pairs=[("body","#17263a","#ffffff",4.5),("card","#17263a","#f2f6fa",4.5),("header","#ffffff","#17263a",4.5),("focus","#164c99","#ffffff",3),("svg-line","#506275","#ffffff",3),("svg-dot","#146044","#ffffff",3),("svg-label","#17263a","#ffffff",4.5)]
 for name,color in [("feasible","#146044"),("infeasible","#8b2938"),("absent","#4b5563"),("null","#4c467a"),("blank","#6a471c"),("invalid","#62466a")]:
  assert f".{name}{{background:{color}}}" in h and f"badge {name}" in h
  pairs.append((name,"#ffffff",color,4.5))
 assert 'stroke="#506275"' in g and 'fill="#146044"' in g
 assert 'tabindex="0"' in h and 'aria-label="Scrollable exact rational table"' in h
 out=[]
 for name,a,b,threshold in pairs:
  ratio=contrast(a,b);assert ratio>=threshold
  out.append(dict(pair=name,foreground=a,background=b,ratio=round(ratio,6),threshold=threshold))
 negatives=[contrast("#a0a0a0","#ffffff"),contrast("#d6eafb","#ffffff")];assert all(x<3 for x in negatives)
 return {"pairs":out,"negative_ratios":[round(x,6) for x in negatives],"markup_only":True,"browser_not_run":True,"html_sha256":hashlib.sha256(Path("example.html").read_bytes()).hexdigest(),"svg_sha256":hashlib.sha256(Path("example.svg").read_bytes()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))

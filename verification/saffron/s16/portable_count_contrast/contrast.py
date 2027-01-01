import json,hashlib
from pathlib import Path
def luma(s):
 c=[int(s[i:i+2],16)/255 for i in (1,3,5)]
 rgb=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
 return sum(x*y for x,y in zip(rgb,(.2126,.7152,.0722)))
def contrast(a,b):
 hi,lo=sorted((luma(a),luma(b)),reverse=True);return (hi+.05)/(lo+.05)
def run():
 h=Path("example.html").read_text();g=Path("example.svg").read_text()
 pairs=[("body","#17263a","#ffffff",4.5),("card","#17263a","#f2f6fa",4.5),("header","#ffffff","#17263a",4.5),("focus","#164c99","#ffffff",3),("svg-outer","#506275","#ffffff",3),("svg-exact","#164c99","#ffffff",3),("svg-inner","#146044","#ffffff",3),("svg-label","#17263a","#ffffff",4.5)]
 for name,color in [("bounded","#146044"),("undefined_possible_zero","#8b2938"),("incomplete","#4b5563")]:
  assert f".{name}{{background:{color}}}" in h and f"badge {name}" in h
  pairs.append((name,"#ffffff",color,4.5))
 for c in ("#506275","#164c99","#146044"):assert f'stroke="{c}"' in g
 assert 'tabindex="0"' in h and 'aria-label="Scrollable interval table"' in h and "Per-row normalized" in g
 assert "9007199254740993" in h and "Too large for safe number" in h and "Exact grid points" in h
 out=[]
 for name,a,b,t in pairs:
  ratio=contrast(a,b);assert ratio>=t;out.append(dict(pair=name,foreground=a,background=b,ratio=round(ratio,6),threshold=t))
 bad=[contrast("#a0a0a0","#ffffff"),contrast("#d6eafb","#ffffff")];assert all(x<3 for x in bad)
 return {"pairs":out,"negative_ratios":[round(x,6) for x in bad],"new_exact_label_present":True,"markup_only":True,"browser_not_run":True,"html_sha256":hashlib.sha256(Path("example.html").read_bytes()).hexdigest(),"svg_sha256":hashlib.sha256(Path("example.svg").read_bytes()).hexdigest()}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))

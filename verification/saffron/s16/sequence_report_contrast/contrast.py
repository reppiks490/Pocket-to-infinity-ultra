"""Static contrast of explicitly identified authored tokens; not visual certification."""
import hashlib,json
from pathlib import Path
PIN='5fe793f6a3d6ca82f9b40985fe171922f885f0b64293e66c53d8c4d585705e36'
def lum(h):
 v=[int(h[i:i+2],16)/255 for i in (1,3,5)]
 v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]
 return sum(a*b for a,b in zip(v,(.2126,.7152,.0722)))
def ratio(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
def main():
 raw=Path('example.html').read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN;h=raw.decode()
 pairs=[('body text','#15273c','#f1f5f9',4.5),('section text','#15273c','#ffffff',4.5),('header text','#ffffff','#165e75',4.5),('SVG text','#15273c','#ffffff',4.5),('signed coefficient fill and partial outline','#165e75','#ffffff',3),('zero baseline','#475569','#ffffff',3),('table border','#64748b','#ffffff',3),('border outside','#64748b','#f1f5f9',3),('focus outline','#165e75','#ffffff',3)]
 for s in ('background:#f1f5f9;color:#15273c','background:#fff','background:#165e75;color:#fff','stroke="#165e75"','fill="#15273c"','fill="#ffffff"','outline:3px solid #165e75','overflow-wrap:anywhere','tabindex="0"','aria-labelledby="ledger"','role="img"','stroke-dasharray="3 2"','data-kind="partial"','data-kind="unavailable"','stroke="#475569"','Solid = complete; dashed or * = partial;','viewBox="0 0 640 300"'):
  assert s in h,s
 results=[]
 for name,a,b,t in pairs:
  v=ratio(a,b);assert v>=t;results.append(dict(token=name,foreground=a,background=b,ratio=round(v,6),threshold=t))
 assert ratio('#dddddd','#ffffff')<3 and ratio('#cccccc','#ffffff')<4.5
 print(json.dumps(dict(pairs=results,negative_controls=2,scope='Static authored tokens only; browser, viewport, keyboard, pointer, visual accessibility NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()

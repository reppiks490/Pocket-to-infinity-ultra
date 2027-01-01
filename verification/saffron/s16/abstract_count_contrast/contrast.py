"""Static contrast of declared original report and component-chart colors."""
import json,hashlib,sys
from pathlib import Path
def lum(h):
 a=[int(h[i:i+2],16)/255 for i in (1,3,5)]
 a=[v/12.92 if v<=0.04045 else ((v+.055)/1.055)**2.4 for v in a]
 return sum(x*y for x,y in zip(a,(.2126,.7152,.0722)))
def ratio(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
def main():
 h,s=map(Path,sys.argv[1:]);html,svg=h.read_text(),s.read_text()
 pairs=[('report_text','#172033','#ffffff',4.5,html),('header','#ffffff','#172033',4.5,html),('focus','#075985','#ffffff',3,html),('report_border','#65758b','#ffffff',3,html),('svg_text','#172033','#ffffff',4.5,svg),('svg_independent','#075985','#ffffff',4.5,svg),('svg_partition','#9a3412','#ffffff',4.5,svg),('svg_axis','#65758b','#ffffff',3,svg)]
 results=[]
 for name,a,b,minimum,source in pairs:
  assert (a in source or a=='#ffffff' and '#fff' in source) and (b in source or b=='#ffffff' and '#fff' in source)
  v=ratio(a,b);assert v>=minimum;results.append(dict(name=name,foreground=a,background=b,ratio=round(v,6),minimum=minimum))
 assert ratio('#eeeeee','#ffffff')<3
 print(json.dumps(dict(evidence='actual isolated static color math',pairs=results,negative_control='light gray on white rejected',html_sha256=hashlib.sha256(h.read_bytes()).hexdigest(),svg_sha256=hashlib.sha256(s.read_bytes()).hexdigest(),limitations='No rendered, small-screen, screen-reader or text-overlap verification.'),sort_keys=True))
if __name__=='__main__':main()

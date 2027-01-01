"""Static contrast of explicitly identified authored tokens; not visual certification."""
import hashlib,json
from pathlib import Path
PIN='62291f41950f36c4a2dada5fd15b56e157aa630e9d105b90150af6c4dd13bf40'
def lum(h):
 v=[int(h[i:i+2],16)/255 for i in (1,3,5)]
 v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]
 return sum(a*b for a,b in zip(v,(.2126,.7152,.0722)))
def ratio(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
def main():
 raw=Path('example.html').read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN;h=raw.decode()
 pairs=[('body text','#15273c','#f1f5f9',4.5),('section text','#15273c','#ffffff',4.5),('header text','#ffffff','#165e75',4.5),('SVG text','#15273c','#ffffff',4.5),('terminating tile','#ffffff','#165e75',4.5),('repeating tile','#ffffff','#1e40af',4.5),('truncated tile','#ffffff','#5b416f',4.5),('missing tile','#ffffff','#475569',4.5),('invalid tile','#ffffff','#374151',4.5),('table border','#64748b','#ffffff',3),('border outside','#64748b','#f1f5f9',3),('focus outline','#165e75','#ffffff',3)]
 for s in ('background:#f1f5f9;color:#15273c','background:#fff','background:#165e75;color:#fff','fill="#165e75"','fill="#15273c"','fill="#ffffff"','outline:3px solid #165e75','overflow-wrap:anywhere','tabindex="0"','aria-labelledby="ledger"','role="img"','Known 3 of 5 input values','data-code="P"','viewBox="0 0 640 124"'):
  assert s in h,s
 assert hashlib.sha256(Path("geometry.py").read_bytes()).hexdigest()=="9c5f8c4153c293764a231a76bc2db9d7e1e169d244dabc7d16e323ec22bf0429"
 from geometry import svg
 allstates=svg(dict(rows=[dict(id="a",value="0"),dict(id="b",value="1/6"),dict(id="c",value="1/7"),dict(id="d"),dict(id="e",value=None),dict(id="f",value=" "),dict(id="g",value=False)],base=10,max_digits=5,places=2,mode="half_even"))
 from xml.etree import ElementTree as ET
 root=ET.fromstring(allstates);N={"s":"http://www.w3.org/2000/svg"};g=root.findall("s:g",N);assert [x.get("data-code")for x in g]==list("TRPANBI");assert [x.find("s:rect",N).get("fill")for x in g]==["#165e75","#1e40af","#5b416f","#475569","#475569","#475569","#374151"];assert all(x.find("s:text",N).get("fill")=="#ffffff"for x in g)
 results=[]
 for name,a,b,t in pairs:
  v=ratio(a,b);assert v>=t;results.append(dict(token=name,foreground=a,background=b,ratio=round(v,6),threshold=t))
 assert ratio('#dddddd','#ffffff')<3 and ratio('#cccccc','#ffffff')<4.5
 print(json.dumps(dict(pairs=results,negative_controls=2,scope='Static authored tokens only; browser, viewport, keyboard, pointer, visual accessibility NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()

"""Static criteria for own pinned HTML specimen; no rendered assertion."""
import hashlib,json
from pathlib import Path
p=Path(__file__).with_name("example.html")
raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="86a2686732a7c265ac53551578048b34cdab96bbe64bfc9f35fe3d1ae24a5420"
s=raw.decode()
tokens=["background:#eef3f7;color:#172537","background:#fff","background:#dbe6f0","color:#174770","color:#80500e","color:#145d41","color:#495c6d","max-width:76rem;margin:auto;padding:1rem","border:1px solid #b6c3d0","padding:1rem;margin-bottom:1rem","min-width:44rem;width:100%","overflow:auto","repeat(auto-fit,minmax(min(100%,12rem),1fr))","gap:.6rem","overflow-wrap:anywhere"]
assert all(t in s for t in tokens)
states=("not_supplied","missing_value","reported_null","invalid","recorded_zero","recorded_positive")
assert all("."+state in s for state in states) and all(">"+state+"</td>" in s for state in states)
assert ".recorded_positive{color:#145d41" in s and ".invalid{color:#80500e" in s
assert "not actual completion" in s and "Matched planned days" in s
def luminance(h):
 a=[int(h[i:i+2],16)/255 for i in (0,2,4)]
 return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),a))
def contrast(a,b):
 x,y=sorted((luminance(a),luminance(b)))
 return (y+.05)/(x+.05)
pairs=[("body","172537","eef3f7"),("section","172537","ffffff"),("header","172537","dbe6f0"),("digest","174770","ffffff"),("warning/null","80500e","ffffff"),("recorded","145d41","ffffff"),("not_ready unused token","495c6d","ffffff")]
roadmap=Path(__file__).with_name("roadmap.py").read_bytes()
assert hashlib.sha256(roadmap).hexdigest()=="52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4"
palette=("006C68","5646A6","245DA3","AA423C","7A5210","7D396D")
assert all(("#"+v).encode() in roadmap for v in palette)
svg_pairs=[{"color":v,"white_ratio":round(contrast(v,"ffffff"),6)} for v in palette]
assert all(x["white_ratio"]>=4.5 for x in svg_pairs)
p1=[{"case":n,"fg":f,"bg":b,"ratio":round(contrast(f,b),6),"passes_4_5":contrast(f,b)>=4.5} for n,f,b in pairs]
assert all(x["passes_4_5"] for x in p1)
assert contrast("ffffff","ffffff")==1 and contrast("000000","ffffff")==21
widths=[]
for viewport in (320,375,768,1280):
 main=min(1216,viewport-32)
 section=main-34
 cols=min(4,max(1,int((main+9.6)//(192+9.6))))
 widths.append({"viewport_px":viewport,"main_content_px":main,"section_content_px":section,"minimum_local_table_overflow_px":max(0,704-section),"card_columns":cols})
assert [x["minimum_local_table_overflow_px"] for x in widths]==[450,395,2,0]
assert [x["card_columns"] for x in widths]==[1,1,3,4]
print(json.dumps({"specimen_sha256":hashlib.sha256(raw).hexdigest(),"grade":"static CSS arithmetic only","contrast":p1,"negative_control_ratio":1,"literal_state_labels":len(states),"roadmap_svg_palette":svg_pairs,"widths_root_16px":widths,"limitations":"Actual browser, intrinsic table sizing, text scaling, keyboard, assistive technology and physical print not run."},indent=2,sort_keys=True))

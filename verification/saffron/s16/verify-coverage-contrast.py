import hashlib,json,platform
from pathlib import Path
p=Path(__file__).with_name("example.html");s=p.read_text()
def L(c):
 def f(v):
  v=int(v,16)/255
  return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
 return sum(w*f(c[i:i+2]) for i,w in zip((0,2,4),(.2126,.7152,.0722)))
def R(a,b):
 x,y=sorted((L(a),L(b)));return (y+.05)/(x+.05)
pairs=[("body-dark-on-white","102235","ffffff",4.5,True),("body-dark-on-section","102235","f5f9fc",4.5,True),("white-table-heading","ffffff","193e58",4.5,True),("filled-chart-bar-track","164d6c","dbe7ee",3,True),("track-white-alone","dbe7ee","ffffff",3,False),("track-outline-track","294963","dbe7ee",3,True),("track-outline-white","294963","ffffff",3,True),("table-outline-white","405b70","ffffff",3,True)]
rows=[]
assert "background:#fff;color:#102235" in s and "background:#f5f9fc" in s and "background:#193e58;color:white" in s and 'fill="#164d6c"' in s and 'fill="#dbe7ee" stroke="#294963"' in s
for id,a,b,limit,expected in pairs:
 v=R(a,b);actual=v>=limit;assert actual==expected
 rows.append({"id":id,"foreground":a,"background":b,"threshold":limit,"ratio":round(v,6),"expected_meets_numeric_threshold":expected,"actual":actual})
assert not rows[4]["actual"] and rows[5]["actual"] and rows[6]["actual"]
assert R("777777","ffffff")<4.5
assert "padding:clamp(1rem,3vw,2.5rem)" in s and "padding:1rem;margin:1.5rem 0;border-radius:" in s and "svg{width:100%;height:auto;max-width:46rem" in s and 'viewBox="0 0 670 ' in s
cases=[]
for viewport in (320,375,768):
 for rem in (16,32):
  main_pad=min(2.5*rem,max(rem,.03*viewport))
  content=min(76*rem,viewport-2*main_pad)-2*rem-4
  svg=min(46*rem,content)
  cases.append({"viewport":viewport,"assumed_rem":rem,"svg_content_width_upper_bound":round(svg,3),"label_16_px_upper_bound":round(svg*16/670,4),"value_15_px_upper_bound":round(svg*15/670,4)})
print(json.dumps({"source_commit":"e130e65125ef5354dd0a926957f8e89e8e8628b4","source_path":"portable_lattice/l19/comparative/example.html","source_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"python":platform.python_version(),"pairs":rows,"conditional_layout":cases,"negative_control":"Track fill against white alone numerically below 3:1, outline adjacent pairs above threshold. #777 vs white below 4.5.","scope":"Declared sRGB pairs; WCAG-style numerical criteria 4.5 normal text, 3 graphical adjacency where required. No rendered contrast or conformance finding. SVG source scaling conditional, not measured; table alternatives exist. No animation declaration observed; reduced-motion behavior not tested."},indent=2))

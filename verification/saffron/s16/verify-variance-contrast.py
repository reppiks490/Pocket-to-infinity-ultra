import hashlib,math,json,platform
from pathlib import Path
p=Path(__file__).with_name("sample.html")
s=p.read_text()
def lin(c):
    x=int(c,16)/255
    return x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
def lum(c):return sum(w*lin(c[i:i+2]) for w,i in zip((.2126,.7152,.0722),(0,2,4)))
def ratio(a,b):
    x,y=sorted([lum(a),lum(b)])
    return (y+.05)/(x+.05)
pairs=[("body-text","111111","ffffff",4.5,"color:#111;background:#fff"),("solid-bar","245b7a","ffffff",3,'fill="#245b7a"'),("negative-hatch","1b1b1b","ffffff",3,'stroke="#1b1b1b"'),("zero-marker","222222","ffffff",3,'fill="#222"'),("table-border","444444","ffffff",3,"border:1px solid #444")]
rows=[]
for name,a,b,threshold,evidence in pairs:
    assert evidence in s
    r=ratio(a,b)
    assert r>=threshold
    rows.append(dict(id=name,foreground=a,background=b,threshold=threshold,ratio=round(r,6),expected="meets numerical threshold",actual="meets numerical threshold",source=evidence))
assert ratio("ffffff","ffffff")==1 and ratio("777777","ffffff")<4.5 
# CSS source only: body external margins reduce available width by 2rem.
widths=[]
for w in (320,375,768):
    for rem in (16,32):
        actual=min(640,w-2*rem)
        widths.append({"viewport":w,"assumed_rem":rem,"svg_width_upper_bound":actual,"svg_12unit_label_px_upper_bound":actual*12/640,"svg_13unit_label_px_upper_bound":actual*13/640})
assert "svg{max-width:100%;height:auto}" in s and 'viewBox="0 0 640 196"' in s and 'font-size="12"' in s
print(json.dumps(dict(source_commit="300f23890226745487e84fbe8cdf1cd8a8d4e66a",source_path="portable_alpha_quarry/v2/aq16/sample.html",source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),python=platform.python_version(),pairs=rows,negative_control="white/white and #777 on white fail text threshold",conditional_scaling=widths,limitations="Static declared colors only; no pixel sampling, font rendering, zoom, user stylesheet, screen reader or WCAG conformance. 3:1 is numerical graphical contrast comparison, not full necessity determination. SVG text can shrink; table provides exact text alternative."),indent=2))

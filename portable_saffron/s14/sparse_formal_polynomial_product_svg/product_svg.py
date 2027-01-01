"""Passive discrete coverage diagram for formal polynomial coefficients."""
import sys
from html import escape
from polynomial_product import load
from sparse_product import sparse
def svg(d):
    r=sparse(d);n=r["coefficient_count"];h=138+n*32
    def txt(x,y,s,c="#172b4d",size=14):return f'<text x="{x}" y="{y}" fill="{c}" font-family="sans-serif" font-size="{size}">{escape(str(s))}</text>'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" role="img" aria-labelledby="title desc">','<title id="title">Formal product term coverage</title>','<desc id="desc">Discrete coefficient degrees only. Filled tracks show observed product-term fractions; partial terms do not imply a full coefficient value.</desc>',f'<rect width="760" height="{h}" fill="#ffffff"/>',txt(18,27,"Formal product term coverage",size=20),txt(18,52,f'{r["observed_terms"]} of {r["required_terms"]} product terms observed; {r["complete_coefficient_count"]} of {n} full coefficients'),txt(18,77,"Bar = known / required terms, not coefficient magnitude.",size=13),txt(18,104,"Degree"),txt(128,104,"Observed terms"),txt(546,104,"Count / state")]
    for k,row in enumerate(r["coefficients"]):
        y=116+k*32;c=row["observed_terms"];n=row["required_terms"]
        w=(400*c+n//2)//n
        out.append(txt(18,y+15,row["degree"]))
        out.append(f'<rect x="128" y="{y}" width="400" height="16" fill="#ffffff" stroke="#334155" stroke-width="1"/>')
        if c:out.append(f'<rect x="128" y="{y}" width="{w}" height="16" fill="#0f766e"/>')
        status="Full" if row["complete"] else "Partial" if c else "Unavailable"
        out.append(txt(546,y+14,f"{c}/{n} · {status}","#172b4d" if row["complete"] else "#475569"))
    out.append("</svg>")
    return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

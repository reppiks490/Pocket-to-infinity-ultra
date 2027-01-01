"""Passive categorical support diagram; equal-height rows are not distance."""
import sys
from fractions import Fraction as F
from html import escape
from curve_difference import load
from sparse_difference import sparse
def spans(r):
    if r["declared_overlap_status"]!="interval":return []
    pos=F(r["declared_overlap_start"]);end=F(r["declared_overlap_end"]);out=[]
    for s in r["known_comparison"]["segments"]:
        a,b=F(s["start"]),F(s["end"])
        if pos<a:out.append(("uncovered",str(pos),str(a)))
        out.append(("known",str(a),str(b)));pos=b
    if pos<end:out.append(("uncovered",str(pos),str(end)))
    return out
def svg(d):
    r=sparse(d);rows=spans(r);height=110+36*max(1,len(rows))
    e=lambda v:escape(str(v),quote=True)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">','<title id="title">Common-domain support</title>','<desc id="desc">Equal-height categorical rows, not a distance scale. Exact endpoints and status are labeled.</desc>',f'<rect width="960" height="{height}" fill="#ffffff"/>','<g font-family="monospace" font-size="13" fill="#172b4d">','<text x="20" y="25" font-size="22" font-weight="bold">Common-domain support</text>','<text x="20" y="48">Equal-height rows; not a distance scale. Known = both adjacent knot pairs valid.</text>',f'<text x="20" y="70">Status: {e(r["declared_overlap_status"])} | complete interval: {e(r["complete_interval"])}</text>']
    for i,(status,a,b) in enumerate(rows):
        y=83+36*i;color="#0d603e" if status=="known" else "#70411b"
        # Rational x endpoints have bounded input components; exact interpolation segment boundaries are input x.
        out += [f'<rect x="20" y="{y}" width="920" height="30" rx="4" fill="#ffffff" stroke="{color}" stroke-width="2"'+(' stroke-dasharray="5 4"' if status!="known" else '')+'/>',f'<text x="31" y="{y+19}" fill="{color}" font-weight="bold">{status.upper()}</text>',f'<text x="150" y="{y+19}">{e(a)} to {e(b)}</text>']
    if not rows:out.append('<text x="20" y="104">No positive-length common interval; inspect the exact JSON for any point comparison.</text>')
    out+=['</g>','</svg>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

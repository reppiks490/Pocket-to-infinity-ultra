"""Passive categorical cards of marginal abstract mass bounds; no numeric scale."""
import sys
from html import escape
from rebin_bounds import load
from sparse_rebin import sparse

def label(x,y,value,color="#172b4d"):
    s=str(value)
    preview=s if len(s)<=62 else f"See exact JSON ({len(s)} characters)"
    return f'<text x="{x}" y="{y}" fill="{color}"><title>{escape(s)}</title>{escape(preview)}</text>'

def svg(d):
    r=sparse(d); rows=r["target_bins"]; h=102+100*len(rows)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" role="img" aria-labelledby="title desc"><title id="title">Marginal rebin bounds</title><desc id="desc">Equal-height categorical cards, not a mass scale. Individual extrema need not coexist. Unknown mass is not imputed.</desc><rect width="760" height="{h}" fill="#ffffff"/><g font-family="monospace" font-size="16">',label(24,28,"Marginal rebin bounds — categorical cards"),label(24,53,"Not a numeric scale; individual extrema need not coexist."),label(24,78,"Unknown mass is not imputed. Exact JSON is authoritative.")]
    for i,x in enumerate(rows):
        y=92+100*i; status="Unbounded" if x["upper"] is None else "Exact" if x["exact"] is not None else "Finite range"
        c="#70411b" if status=="Unbounded" else "#0d603e" if status=="Exact" else "#172b4d"
        out.extend([f'<g><rect x="12" y="{y}" width="736" height="90" rx="8" fill="#ffffff" stroke="{c}" stroke-width="2"/>',label(24,y+21,f'Target {i}: [{x["start"]}, {x["end"]})'),label(24,y+42,f'Status: {status}',c),label(24,y+63,f'Full lower: {x["lower"]}',c),label(24,y+83,f'Full upper: {x["upper"] if x["upper"] is not None else "Unbounded"}',c),'</g>'])
    return "\n".join(out+["</g></svg>"])+"\n"
if __name__=="__main__":
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

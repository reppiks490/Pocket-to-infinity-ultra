"""Static category summary, exact lengths labeled independently of pixel widths."""
import sys
from fractions import Fraction as F
from html import escape
from category_partition import load
from sparse_category_partition import sparse
def svg(d):
    r=sparse(d);total=F(r["domain_length"]);e=lambda x:escape(str(x),quote=True)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="390" viewBox="0 0 960 390" role="img" aria-labelledby="title desc">','<title id="title">Categorical coverage by exact length</title>','<desc id="desc">Five mutually exclusive abstract categories. Width is floored to whole pixels; any positive subpixel width is explicitly labeled. Exact lengths are in the JSON and tooltips.</desc>','<rect width="960" height="390" fill="#ffffff"/>','<g font-family="monospace" font-size="13" fill="#172b4d">','<text x="20" y="25" font-size="22" font-weight="bold">Abstract categorical coverage</text>','<text x="20" y="50">Width = floor(500 × category length / domain length). Zero and subpixel are distinct.</text>']
    for i,x in enumerate(r["categories"]):
        k=x["id"];v=F(x["length"]);w=int(500*v/total);y=75+i*59
        color="#0d603e" if k=="both_match" else "#70411b" if k=="both_differ" else "#172b4d"
        label=x["length"] if len(x["length"])<=72 else f"See exact JSON ({len(x['length'])} characters)"
        suffix=" (positive, below one pixel)" if v and not w else ""
        out += [f'<g><title>{e(k)}: {e(x["length"])}</title><text x="20" y="{y+14}" fill="{color}">{e(k)}: {e(label+suffix)}</text>',f'<rect x="20" y="{y+22}" width="500" height="18" fill="#ffffff" stroke="#66758a"/>',f'<rect x="20" y="{y+22}" width="{w}" height="18" fill="{color}" data-category="{e(k)}" data-length="{e(x["length"])}"/></g>']
    out+=['<text x="20" y="381">Uncovered/unknown are not counted as agreement. Exact JSON remains authoritative.</text>','</g>','</svg>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

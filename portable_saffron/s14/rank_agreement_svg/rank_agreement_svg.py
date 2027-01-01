"""Static exact midrank scatter. Coincident ranks grouped, no fitted line."""
from fractions import Fraction as F
import sys
from html import escape
from rank_agreement import load
from sparse_rank_agreement import sparse
def text(x,y,s,c='#172b4d'):
    return f'<text x="{x}" y="{y}" fill="{c}">{escape(str(s))}</text>'
def svg(d):
    r=sparse(d);n=r['complete_pairs'];g={}
    for v in r['rows']:
        a,b=2*F(v['rank_x']),2*F(v['rank_y']);assert a.denominator==b.denominator==1
        key=(int(a),int(b));g.setdefault(key,[]).append(v['source_index'])
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="580" viewBox="0 0 640 580" role="img" aria-labelledby="title desc"><title id="title">Complete-pair midrank plot</title><desc id="desc">Equal rank axes, exact half-rank grid. Coincident rank pairs grouped. No fitting or prediction. Missing pairs excluded.</desc><rect width="640" height="580" fill="#ffffff"/><g font-family="monospace" font-size="15">',text(22,24,'Complete-pair midrank agreement'),text(22,47,f'Complete pairs: {n}/{r["declared_pairs"]}'),text(22,70,'Full coefficient: '+('See exact JSON' if r['full_sign'] is not None else 'Unavailable'),'#70411b'),text(22,93,'Subset: '+(r['agreement_display']['nearest'] if r['agreement_display'] else 'Unavailable')),text(22,116,'Each marker = one distinct paired rank; counts in titles.'),'<rect x="100" y="140" width="384" height="384" fill="#ffffff" stroke="#172b4d" stroke-width="2"/>',text(100,550,'X rank (half-rank grid)'),text(22,160,'Y rank')]
    # Fixed equal scale, size 3 px per half-rank unit, rank 1 at x=106/y=518.
    for (a,b),indices in sorted(g.items()):
        x,y=100+3*a,524-3*b
        title=f'Rank x {F(a,2)}; rank y {F(b,2)}; count {len(indices)}; source indices {indices}'
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#0d603e" stroke="#ffffff" stroke-width="0.5"><title>{escape(title)}</title></circle>')
    if not g:out.append(text(120,190,'No complete pairs','#70411b'))
    out+= [text(22,572,'No physical scale, fitted trend or inference.'),'</g></svg>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

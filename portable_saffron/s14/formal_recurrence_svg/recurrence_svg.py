"""Passive categorical term cards, no time series or numeric scale."""
import sys
from html import escape
from recurrence import load
from sparse_recurrence import sparse
def label(x,y,value,color='#172b4d'):
    s=str(value);preview=s if len(s)<=62 else f'See exact JSON ({len(s)} characters)'
    return f'<text x="{x}" y="{y}" fill="{color}"><title>{escape(s)}</title>{escape(preview)}</text>'
def svg(d):
    r=sparse(d);h=100+78*len(r['forms'])
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" role="img" aria-labelledby="title desc"><title id="title">Formal term determinacy</title><desc id="desc">Equal-height categorical cards, not a time or numeric scale. Zero projection is not an imputed observation.</desc><rect width="760" height="{h}" fill="#ffffff"/><g font-family="monospace" font-size="16">',label(24,28,'Formal term determinacy — categorical cards'),label(24,53,'No prediction, time axis or numeric scale.'),label(24,78,'Exact JSON is authoritative; unavailable is not zero.')]
    for i,f in enumerate(r['forms']):
        y=90+i*78;known=f['exact'] is not None;c='#0d603e' if known else '#70411b';unknown=sum(w!='0' for w in f['unknown_weights'])
        out.extend([f'<g><rect x="12" y="{y}" width="736" height="68" rx="8" fill="#ffffff" stroke="{c}" stroke-width="2"/>',label(24,y+21,f'Term {i}: {"Exact" if known else "Undetermined"}',c),label(24,y+41,f'Exact value: {f["exact"] if known else "Unavailable"}',c),label(24,y+61,f'Nonzero unknown seed weights: {unknown}'),'</g>'])
    return '\n'.join(out+['</g></svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

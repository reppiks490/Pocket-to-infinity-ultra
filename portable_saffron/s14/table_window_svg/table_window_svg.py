"""Passive categorical window coverage cards; no physical plot."""
import sys
from html import escape
from table_window import load
from sparse_table_window import sparse
def label(x,y,value,color='#172b4d'):
    s=str(value);preview=s if len(s)<=62 else f'See exact JSON ({len(s)} characters)'
    return f'<text x="{x}" y="{y}" fill="{color}"><title>{escape(s)}</title>{escape(preview)}</text>'
def svg(d):
    r=sparse(d);h=100+100*len(r['windows'])
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" role="img" aria-labelledby="title desc"><title id="title">Abstract table window coverage</title><desc id="desc">Equal-height categorical cards, not a numeric or spatial scale. Observed denominators and complete coverage are explicit.</desc><rect width="760" height="{h}" fill="#ffffff"/><g font-family="monospace" font-size="16">',label(24,28,'Abstract table windows — categorical cards'),label(24,53,'No physical scale; overlapping windows are independent.'),label(24,78,'Unavailable is not zero. Exact JSON is authoritative.')]
    for i,x in enumerate(r['windows']):
        y=90+i*100;status='Complete' if x['complete'] else 'No observations' if x['observed_cells']==0 else 'Partial';c='#0d603e' if x['complete'] else '#70411b'
        out.extend([f'<g><rect x="12" y="{y}" width="736" height="90" rx="8" fill="#ffffff" stroke="{c}" stroke-width="2"/>',label(24,y+21,f'Window {i}: {status}',c),label(24,y+42,f'Observed {x["observed_cells"]}/{x["cells"]} cells; coverage {x["coverage"]}'),label(24,y+63,f'Observed-only total: {x["known_total"] if x["known_total"] is not None else "Unavailable"}',c),label(24,y+83,f'Full total: {x["total"] if x["total"] is not None else "Unavailable"}',c),'</g>'])
    return '\n'.join(out+['</g></svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

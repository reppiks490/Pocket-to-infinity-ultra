"""Passive categorical evidence map of a formal polynomial; no magnitude axis."""
import sys,html
from bernstein import load
from sparse_bernstein import sparse
COLORS={'observed':('#115E59','O'),'absent':('#475569','A'),'null':('#475569','N'),'blank':('#475569','B'),'invalid':('#991B1B','I'),'known':('#115E59','K'),'unavailable':('#475569','U')}
def render(d):
    r=sparse(d)
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 390" role="img" aria-labelledby="title desc">','<title id="title">Formal coefficient and query coverage</title>','<desc id="desc">Categorical grid. O observed, A absent, N null, B blank, I invalid; K full query known, U unavailable. No magnitude or physical coordinate interpretation.</desc>','<rect width="640" height="390" fill="#F8FAFC"/>','<g font-family="sans-serif" font-size="13" fill="#172033">']
    def label(x,y,t):out.append(f'<text x="{x}" y="{y}">{html.escape(t)}</text>')
    def tile(i,state,y,width=70):
        x=16+(i%8)*77; yy=y+(i//8)*29;col,s=COLORS[state]
        out.append(f'<g><title>{i}: {state}</title><rect x="{x}" y="{yy}" width="{width}" height="24" rx="4" fill="{col}"/><text x="{x+6}" y="{yy+16}" fill="#FFFFFF">{i}: {s}</text></g>')
    label(16,20,'Formal polynomial evidence — categorical, not a trajectory')
    label(16,42,f"Observed coefficients: {r['observed_coefficients']}/{r['declared_coefficients']} | Full enclosure: "+('available' if r['complete'] else 'unavailable'))
    for i,c in enumerate(r['records']):tile(i,c['state'],52)
    label(16,126,'Queries: K = full value known; U = full value unavailable')
    for i,q in enumerate(r['queries']):tile(i,'known' if q['full_value'] is not None else 'unavailable',136)
    label(16,382,'O observed · A absent · N null · B blank · I invalid')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

"""Passive descriptive comparison of supplied category pairs; explicit null and zero."""
import sys,html
from fractions import Fraction as F
from category_pairs import load
from sparse_pairs import sparse
from pair_display import METRICS
NAMES=('Same, with replacement','Different, with replacement','Same, without replacement','Different, without replacement')
WIDTH=480
def render(d):
    r=sparse(d)
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 485" role="img" aria-labelledby="title desc">','<title id="title">Abstract category pair proportions</title>','<desc id="desc">Observed subset and full supplied counts separately. Filled widths are floored to whole units. Exact fractions and undefined labels accompany the bars; zero is not unavailable.</desc>','<rect width="640" height="485" fill="#F8FAFC"/>','<g font-family="sans-serif" font-size="13" fill="#172033">']
    def label(x,y,s):out.append(f'<text x="{x}" y="{y}">{html.escape(s)}</text>')
    label(16,20,f"Observed categories {r['observed']}/{r['declared']} — supplied abstract counts")
    for si,(scope,key) in enumerate((('Observed subset only','observed_subset'),('Full supplied counts','full_metrics'))):
        y0=42+si*220;label(16,y0,scope)
        z=r[key]
        for i,(name,k) in enumerate(zip(NAMES,METRICS)):
            y=y0+14+i*47;v=z[k] if z else None
            out.append(f'<g data-scope="{key}" data-metric="{k}"><title>{html.escape(name)}: {html.escape(str(v) if v is not None else "Unavailable")}</title>')
            label(16,y+13,name)
            out.append(f'<rect x="16" y="{y+18}" width="{WIDTH}" height="16" fill="#FFFFFF" stroke="#475569"/>')
            if v is not None:
                n=int(F(v)*WIDTH)
                if n:out.append(f'<rect x="16" y="{y+18}" width="{n}" height="16" fill="#115E59"/>')
                pct=z['percentage_display'][k]
                label(506,y+31,'0%' if F(v)==0 else 'Known' if n==0 or len(pct)>9 else pct+'%')
            else:label(506,y+31,'Unavailable')
            out.append('</g>')
    label(16,478,'Exact fractions in titles and companion report; bars floor to whole units.')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

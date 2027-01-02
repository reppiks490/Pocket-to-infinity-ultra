"""Passive aggregate dispersion comparison, abstract values and no classification."""
import sys,html
from fractions import Fraction as F
from dispersion import load
from sparse_dispersion import sparse
METRICS=('mean_absolute_deviation_about_mean','mean_absolute_deviation_about_median','median_absolute_deviation','range')
NAMES=('Mean abs. distance from mean','Mean abs. distance from median','Median abs. distance from median','Range')
WIDTH=468
def render(d):
    r=sparse(d);o=r['observed_subset'];cf=o['counterfactual_round_first'] if o else None
    scale=max((F(s[k]) for s in (o,cf) if s for k in METRICS),default=F(0))
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 485" role="img" aria-labelledby="title desc">','<title id="title">Exact descriptive dispersion comparison</title>','<desc id="desc">Observed subset only, exact and round-first counterfactual shown on a common relative scale. Width floors to whole units; true zero and unavailable separately labeled. No anomaly score.</desc>','<rect width="660" height="485" fill="#F8FAFC"/>','<g font-family="sans-serif" font-size="13" fill="#172033">']
    def label(x,y,s):out.append(f'<text x="{x}" y="{y}">{html.escape(s)}</text>')
    label(16,20,f"Observed {r['observed']}/{r['declared']} | Full supplied result: "+('available' if r['complete'] else 'unavailable'))
    for si,(name,s) in enumerate((('Observed subset — exact',o),('Observed subset — round-first counterfactual',cf))):
        y0=42+si*220;label(16,y0,name)
        for i,(nm,k) in enumerate(zip(NAMES,METRICS)):
            y=y0+14+i*47;v=s[k] if s else None
            out.append(f'<g data-series="{si}" data-metric="{k}"><title>{html.escape(nm)}: {html.escape(v if v is not None else "Unavailable")}</title>')
            label(16,y+13,nm);out.append(f'<rect x="16" y="{y+18}" width="{WIDTH}" height="16" fill="#FFFFFF" stroke="#475569"/>')
            if v is not None:
                n=int(F(v)*WIDTH/scale) if scale else 0
                if n:out.append(f'<rect x="16" y="{y+18}" width="{n}" height="16" fill="{"#115E59" if si==0 else "#334155"}"/>')
                label(494,y+31,v if len(v)<=16 and n>0 else '0' if F(v)==0 else 'Known (see title)')
            else:label(494,y+31,'Unavailable')
            out.append('</g>')
    label(16,478,'Shared relative scale; exact fractions in titles and companion report.')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

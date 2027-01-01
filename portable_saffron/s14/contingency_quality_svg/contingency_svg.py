"""Categorical grid of abstract count-cell states and complete-only residual sign."""
import sys
from fractions import Fraction as F
from html import escape
from contingency import load
from sparse_contingency import sparse
def render(d):
    r=sparse(d);width=700;height=106+40*r['rows']
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc"><title id="title">Abstract count-cell quality</title><desc id="desc">A absent, N null, B blank, I invalid, O observed without reference, plus above expected, minus below expected, Z zero residual. No inference.</desc><rect width="{width}" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Abstract count-cell quality</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">A absent · N null · B blank · I invalid · O observed/no reference</text><text x="12" y="60" font-family="sans-serif" font-size="12" fill="#172b4d">+ above expected · − below expected · Z zero residual (descriptive only)</text>']
    for j in range(r['columns']):
        out.append(f'<text x="{50+40*j}" y="85" text-anchor="middle" font-size="11" fill="#172b4d">{j}</text>')
    for i in range(r['rows']):
        out.append(f'<text x="20" y="{113+40*i}" text-anchor="middle" font-size="11" fill="#172b4d">{i}</text>')
    for c in r['cells']:
        x=31+40*c['column'];y=92+40*c['row'];s=c['state']
        if s=='observed':
            if c['residual'] is None:s='no_reference'
            else:
                z=F(c['residual']);s='above' if z>0 else 'below' if z<0 else 'zero'
        letter,color,fg={'above':('+','#e5f4ed','#0d603e'),'below':('−','#e9eff8','#172b4d'),'zero':('Z','#ffffff','#172b4d'),'no_reference':('O','#ffffff','#172b4d'),'absent':('A','#fff3e5','#70411b'),'null':('N','#fff3e5','#70411b'),'blank':('B','#fff3e5','#70411b'),'invalid':('I','#fff3e5','#70411b')}[s]
        title=escape(f'Cell {c["row"]},{c["column"]}: {s}; count {c["count"]}; expected {c["expected"]}; exact residual {c["residual"]}')
        out.append(f'<g data-state="{s}"><title>{title}</title><rect x="{x}" y="{y}" width="38" height="38" rx="4" fill="{color}" stroke="#66758a"/><text x="{x+19}" y="{y+24}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

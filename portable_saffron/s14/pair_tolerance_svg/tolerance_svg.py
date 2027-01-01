"""Categorical pair decision comparison grid, not a magnitude or time axis."""
import sys
from html import escape
from pair_tolerance import load
from sparse_tolerance import sparse
def render(d):
    r=sparse(d);height=76+50*((len(r['records'])+7)//8)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="688" height="{height}" viewBox="0 0 688 {height}" role="img" aria-labelledby="title desc"><title id="title">Exact vs displayed pair decisions</title><desc id="desc">P exact pass unchanged, F exact fail unchanged, A exact fail displayed pass, B exact pass displayed fail, U unavailable. Exact decision is authoritative.</desc><rect width="688" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Exact vs displayed pair decisions</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">P exact pass unchanged · F exact fail unchanged · U unavailable</text><text x="12" y="59" font-family="sans-serif" font-size="12" fill="#172b4d">A exact fail/display pass · B exact pass/display fail</text>']
    for i,c in enumerate(r['records']):
        x=12+84*(i%8);y=70+50*(i//8)
        s='unavailable' if c['within'] is None else c['decision_effect'] if c['decision_effect']!='unchanged' else 'pass' if c['within'] else 'fail'
        letter,color,fg={'pass':('P','#e5f4ed','#0d603e'),'fail':('F','#e9eff8','#172b4d'),'apparent_false_pass':('A','#fff3e5','#70411b'),'apparent_false_fail':('B','#fff3e5','#70411b'),'unavailable':('U','#ffffff','#172b4d')}[s]
        title=escape(f'Pair {i}: {s}; exact pass {c["within"]}; displayed pass {c["display_within"]}; exact margin {c["margin"]}')
        out.append(f'<g data-state="{s}"><title>{title}</title><rect x="{x}" y="{y}" width="80" height="44" rx="4" fill="{color}" stroke="#66758a"/><text x="{x+40}" y="{y+16}" text-anchor="middle" font-family="monospace" font-size="11" fill="#172b4d">{i}</text><text x="{x+40}" y="{y+34}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

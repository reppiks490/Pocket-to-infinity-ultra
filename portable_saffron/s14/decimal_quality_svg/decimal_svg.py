"""Categorical conversion-quality grid; no magnitude, time or measurement axis."""
import sys
from html import escape
from decimal_representation import load
from sparse_decimal import sparse
def render(d):
    r=sparse(d);height=60+50*((len(r['records'])+7)//8)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="688" height="{height}" viewBox="0 0 688 {height}" role="img" aria-labelledby="title desc"><title id="title">Decimal display quality</title><desc id="desc">E exact, R rounded, A absent, N null, B blank, I invalid. One tile per supplied position; not a magnitude axis.</desc><rect width="688" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Decimal display quality</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">E exact · R rounded · A absent · N null · B blank · I invalid</text>']
    for i,c in enumerate(r['records']):
        x=12+84*(i%8);y=54+50*(i//8);s=c['state']
        if s=='observed':s='rounded' if c['rounded'] else 'exact'
        letter,color,fg={'exact':('E','#e5f4ed','#0d603e'),'rounded':('R','#e9eff8','#172b4d'),'absent':('A','#fff3e5','#70411b'),'null':('N','#fff3e5','#70411b'),'blank':('B','#fff3e5','#70411b'),'invalid':('I','#fff3e5','#70411b')}[s]
        title=escape(f'Position {i}: {s}; display {c["display"]}; exact signed error {c["error"]}')
        out.append(f'<g data-state="{s}"><title>{title}</title><rect x="{x}" y="{y}" width="80" height="44" rx="4" fill="{color}" stroke="#66758a"/><text x="{x+40}" y="{y+16}" text-anchor="middle" font-family="monospace" font-size="11" fill="#172b4d">{i}</text><text x="{x+40}" y="{y+34}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

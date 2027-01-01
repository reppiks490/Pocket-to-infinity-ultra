"""Categorical finite test candidate grid; no magnitude or temporal axis."""
import sys
from html import escape
from finite_period import load
from sparse_finite_period import sparse
def render(d):
    r=sparse(d);height=60+50*((len(r['candidates'])+7)//8)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="688" height="{height}" viewBox="0 0 688 {height}" role="img" aria-labelledby="title desc"><title id="title">Finite candidate compatibility</title><desc id="desc">V verified complete, D disproven, C compatible with incomplete observations, U unobserved. Titles give exact direct coverage and conflicts. No prediction or time axis.</desc><rect width="688" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Finite candidate compatibility</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">V verified · D disproven · C incomplete compatible · U unobserved</text>']
    for i,c in enumerate(r['candidates']):
        x=12+84*(i%8);y=54+50*(i//8);s=c['status']
        letter,color,fg={'verified':('V','#e5f4ed','#0d603e'),'disproven':('D','#fff3e5','#70411b'),'compatible_with_observations':('C','#e9eff8','#172b4d'),'unobserved':('U','#ffffff','#172b4d')}[s]
        title=escape(f'Candidate {c["period"]}: {s}; direct observed {c["known_direct_pairs"]}/{c["declared_direct_pairs"]}; conflicts {len(c["conflicting_residues"])}; whole repeat {c["whole_repeats"]}')
        out.append(f'<g data-state="{s}"><title>{title}</title><rect x="{x}" y="{y}" width="80" height="44" rx="4" fill="{color}" stroke="#66758a"/><text x="{x+40}" y="{y+16}" text-anchor="middle" font-family="monospace" font-size="11" fill="#172b4d">{c["period"]}</text><text x="{x+40}" y="{y+34}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

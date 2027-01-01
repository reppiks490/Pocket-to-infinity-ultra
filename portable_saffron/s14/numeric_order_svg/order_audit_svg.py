"""Categorical per-position observed inversion grid, not value magnitude."""
import sys
from html import escape
from order_audit import load
from sparse_order_audit import sparse
def render(d):
    r=sparse(d);n=r['positions'];height=60+40*((n+15)//16)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="688" height="{height}" viewBox="0 0 688 {height}" role="img" aria-labelledby="title desc"><title id="title">Numeric order audit grid</title><desc id="desc">Each tile is an abstract position. C no observed earlier greater value, I one or more observed inversions, ? unknown. Exact counts and state appear in titles. Not a physical or time axis.</desc><rect width="688" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Numeric order audit grid</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">C no observed inversion · I inversion · ? unknown | exact counts in titles</text>']
    for i,rec in enumerate(r['records']):
        x=12+42*(i%16);y=54+40*(i//16);g=rec['earlier_greater']
        k='unknown' if g is None else 'inversion' if g else 'clear'
        letter,color,fg={'unknown':('?','#fff3e5','#70411b'),'inversion':('I','#e9eff8','#172b4d'),'clear':('C','#e5f4ed','#0d603e')}[k]
        title=escape(f'Position {i}; state {rec["state"]}; exact value {rec["value"]}; earlier greater {g}; earlier equal {rec["earlier_equal"]}; earlier less {rec["earlier_less"]}')
        out.append(f'<g data-class="{k}" data-greater="{g if g is not None else ""}"><title>{title}</title><rect x="{x}" y="{y}" width="38" height="34" rx="3" fill="{color}" stroke="#66758a"/><text x="{x+19}" y="{y+13}" text-anchor="middle" font-family="monospace" font-size="10" fill="#172b4d">{i}</text><text x="{x+19}" y="{y+27}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

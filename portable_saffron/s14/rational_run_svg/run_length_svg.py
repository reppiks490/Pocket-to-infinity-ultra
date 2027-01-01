"""Categorical abstract sequence grid, not numeric magnitude or time axis."""
import sys
from html import escape
from run_length import load
from sparse_run_length import sparse
def render(d):
    r=sparse(d);n=r['positions'];height=60+40*((n+15)//16)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="688" height="{height}" viewBox="0 0 688 {height}" role="img" aria-labelledby="title desc"><title id="title">Rational run coverage grid</title><desc id="desc">Each tile is one position. O observed, A absent, N null, B blank, I invalid. Runs are separately numbered in exact titles; no time or magnitude scale.</desc><rect width="688" height="{height}" fill="#f4f7fb"/><text x="12" y="24" font-family="sans-serif" font-size="18" fill="#172b4d">Rational run coverage grid</text><text x="12" y="44" font-family="sans-serif" font-size="12" fill="#172b4d">O observed · A absent · N null · B blank · I invalid | titles give exact run and value</text>']
    run_index={i:j for j,x in enumerate(r['observed_runs']) for i in range(x['start'],x['end'])}
    for i,rec in enumerate(r['records']):
        x=12+42*(i%16);y=54+40*(i//16);s=rec['state'];j=run_index.get(i);color=('#e5f4ed' if j%2==0 else '#e9eff8') if j is not None else '#fff3e5';letter=dict(observed='O',absent='A',null='N',blank='B',invalid='I')[s]
        fg='#0d603e' if j is not None else '#70411b';value=rec['value'] if rec['value'] is not None else 'unavailable';run=str(j) if j is not None else ''
        title=escape(f'Position {i}: {s}; exact value {value}; run {run or "none"}')
        out.append(f'<g data-state="{s}" data-run="{run}"><title>{title}</title><rect x="{x}" y="{y}" width="38" height="34" rx="3" fill="{color}" stroke="#66758a"/><text x="{x+19}" y="{y+13}" text-anchor="middle" font-family="monospace" font-size="10" fill="#172b4d">{i}</text><text x="{x+19}" y="{y+27}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" fill="{fg}">{letter}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

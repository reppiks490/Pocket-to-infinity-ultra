"""Categorical known/full result cards; no fabricated magnitude scale."""
import sys
from html import escape
from linear_contrast import load
from sparse_linear_contrast import sparse
def render(d):
    r=sparse(d);height=60+59*len(r['contrasts'])
    def txt(v):return escape(str(v),quote=True)
    def val(v):return 'unavailable' if v is None else v
    def short(v):return v if len(v)<=24 else v[:21]+'...'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{height}" viewBox="0 0 720 {height}" role="img" aria-labelledby="title desc"><title id="title">Signed contrast determinacy</title><desc id="desc">Categorical known and complete exact totals, not a magnitude chart. Long values are shortened visually; each card title and JSON receipt preserve exact values.</desc><rect width="720" height="{height}" fill="#f4f7fb"/><text x="20" y="27" font-family="sans-serif" font-size="20" fill="#172b4d">Signed contrast determinacy</text><text x="20" y="47" font-family="sans-serif" font-size="13" fill="#172b4d">Known subtotal and full total are different; exact values in titles and JSON.</text>']
    for i,c in enumerate(r['contrasts']):
        y=55+i*59;k=val(c['known_total']);f=val(c['total']);complete=str(c['complete']).lower();state='Determined' if c['complete'] else 'Undetermined'
        out.append(f'<g data-complete="{complete}"><title>{txt(c["id"])} | Known: {txt(k)} | Full: {txt(f)} | {state}</title><rect x="16" y="{y}" width="688" height="53" rx="6" fill="#ffffff" stroke="#66758a"/><text x="28" y="{y+19}" font-family="sans-serif" font-size="14" fill="#172b4d">{txt(short(c["id"]))} · {state}</text><text x="28" y="{y+39}" font-family="monospace" font-size="13" fill="#0d603e">Known: {txt(short(k))}</text><text x="350" y="{y+39}" font-family="monospace" font-size="13" fill="{("#0d603e" if c["complete"] else "#70411b")}">Full: {txt(short(f))}</text></g>')
    return '\n'.join(out+['</svg>'])+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

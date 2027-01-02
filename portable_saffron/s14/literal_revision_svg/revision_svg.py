"""Static exact stable-ID revision counts; union denominator explicit."""
import sys
from literal_revision import compare,parse,MAX_JSON
COLORS={'added':'#12635f','removed':'#792f24','modified':'#254c73','unchanged':'#4c6174'}
def render(d):
    r=compare(d);c=r['counts'];n=sum(c.values());a=['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="300" viewBox="0 0 680 300" role="img" aria-labelledby="title desc"><title id="title">Literal row revision counts</title><desc id="desc">Rows grouped by stable ID status; counts relative to union identity set. Shared-order rank changes are not inferred moves.</desc><rect width="680" height="300" fill="#fff"/><g font-family="sans-serif" font-size="15" fill="#152539"><text x="18" y="30" font-size="22" font-weight="bold">Literal row revision</text>']
    for i,k in enumerate(COLORS):
        t=c[k];y=50+40*i
        w=400000*t//n if n else 0
        a.append(f'<text x="18" y="{y+16}">{k}</text><rect x="150" y="{y}" width="400" height="20" fill="#e2edf5" stroke="#4c6174"/><rect x="150" y="{y}" width="{w//1000}.{w%1000:03d}" height="20" fill="{COLORS[k]}" data-status="{k}" data-count="{t}" data-total="{n}"/><text x="565" y="{y+16}">{t} / {n}</text>')
    a.append(f'<text x="18" y="229">Shared changed cells: {r["shared_changed_cells"]}</text><text x="18" y="251">Shared rank changes: {r["shared_rank_changed_rows"]} (not inferred moves)</text><text x="18" y="273">{"Union denominator undefined: both snapshots empty." if not n else "Bars use the exact union of stable row IDs."}</text></g></svg>\n')
    return ''.join(a)
if __name__=='__main__':
    try:print(render(parse(sys.stdin.read(MAX_JSON+1))),end='')
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

"""Static numeric slot states, no implied content integrity."""
from sparse_part_coverage import coverage
from budget_reconcile import parse
import sys
COLORS={'matched':'#12635f','mismatch':'#792f24','absent':'#4c6174','null':'#4c6174','blank':'#4c6174','invalid':'#792f24'}
def width(n,d):
    w=(400000*n)//d
    return f'{w//1000}.{w%1000:03d}'
def render(d):
    a=coverage(d);states=a['states'];n=a['expected_parts'];rows=a['declared_rows']
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="390" viewBox="0 0 680 390" role="img" aria-labelledby="title desc"><title id="title">Canonical numeric receipt slots</title><desc id="desc">Counts of expected receipt slots by state, and matched row count. Numeric matches do not prove text integrity.</desc><rect width="680" height="390" fill="#ffffff"/><g fill="#152539" font-family="sans-serif" font-size="15"><text x="18" y="28" font-size="22" font-weight="bold">Canonical receipt coverage</text>']
    for i,k in enumerate(('matched','mismatch','absent','null','blank','invalid')):
        y=50+42*i;t=states[k]
        out.append(f'<text x="18" y="{y+18}">{k}</text><rect x="150" y="{y}" width="400" height="22" fill="#e2edf5" stroke="#4c6174"/><rect x="150" y="{y}" width="{width(t,n)}" height="22" fill="{COLORS[k]}" data-state="{k}" data-count="{t}" data-total="{n}"/><text x="565" y="{y+18}">{t} / {n}</text>')
    out.append(f'<text x="18" y="327">Matched numeric rows: {a["matched_rows"]} / {rows}</text><text x="18" y="351">Full canonical match: {"yes" if a["full_canonical_match"] else "no"}</text><text x="18" y="375">Numeric evidence only; content integrity not established.</text></g></svg>\n')
    return ''.join(out)
if __name__=='__main__':
    try:print(render(parse(sys.stdin.read(262145))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

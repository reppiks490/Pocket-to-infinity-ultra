"""Original static part-utilization plot for <=20 contiguous parts."""
import sys,json
from row_budget import plan,load
def bar(n,d):
    # Display geometry floors to 0.001 SVG px; exact labels separate.
    w=360000*n//d
    return f'{w//1000}.{w%1000:03d}'
def render(d):
    a=plan(d)
    if a['part_count']>20:raise ValueError('plot bound 20 parts')
    h=100+75*a['part_count']
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="700" height="{h}" viewBox="0 0 700 {h}" role="img" aria-labelledby="title desc"><title id="title">Literal workbook part capacity</title><desc id="desc">Each part shows used row and UTF-16 unit capacity on equal normalized tracks. Exact values are labels. Static rendering only.</desc><rect width="700" height="{h}" fill="#ffffff"/><g font-family="sans-serif" font-size="14" fill="#152539"><text x="16" y="29" font-size="21" font-weight="bold">Part capacity, exact counts</text><text x="16" y="52">Rows (blue), UTF-16 units (teal); tracks are relative to separate limits.</text>']
    for i,p in enumerate(a['parts']):
        y=72+75*i
        for j,(name,n,d,color) in enumerate((('Rows',p['data_rows'],a['row_limit'],'#254c73'),('Units',p['literal_units'],a['unit_limit'],'#12635f'))):
            yy=y+28*j
            lines.append(f'<text x="16" y="{yy+15}">Part {i+1} {name}</text><rect x="135" y="{yy}" width="360" height="19" fill="#e2edf5" stroke="#4c6174"/><rect x="135" y="{yy}" width="{bar(n,d)}" height="19" fill="{color}" data-kind="{name}" data-count="{n}" data-limit="{d}"/><text x="508" y="{yy+15}">{n} / {d}</text>')
    lines.append('</g></svg>\n')
    return ''.join(lines)
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

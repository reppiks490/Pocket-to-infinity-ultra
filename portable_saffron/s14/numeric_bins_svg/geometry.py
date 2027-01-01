"""Static ordinal bin comparison: not numeric-axis histogram or density."""
import html,json,sys
from fractions import Fraction
from bin_csv import export,read_rows
def e(x):return html.escape(str(x),quote=True)
def px(v,scale):return (v*scale).numerator//(v*scale).denominator
def render(obj):
    rows=read_rows(export(obj));bs=[r for r in rows if r["kind"]=="bin"]
    out={r["id"]:r["count"] for r in rows if r["kind"]=="outside"}
    maximum=max(1,max(r["count"] for r in bs))
    height=104+38*len(bs)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc"><title id="title">Ordinal numeric bin comparison</title><desc id="desc">Counts and in-range paired weight shares by bin index. Exact share in each row title; display percentages are rounded down to tenths, and bar lengths down to whole pixels. Not a numeric axis or density histogram.</desc><rect width="760" height="{height}" fill="#ffffff"/><g fill="#17263a" font-family="system-ui,sans-serif" font-size="13"><text x="12" y="22" font-weight="bold">Ordinal bins — separate scales</text><text x="12" y="42">Below: {out["below"]}; above: {out["above"]} (excluded from bars)</text><text x="132" y="70">Count (0–{maximum})</text><text x="445" y="70">Paired share (0–100%)</text>']
    for i,r in enumerate(bs):
        y=84+38*i;c=r["count"];s=r["weight_share"]
        share=Fraction(s) if s is not None else None
        label=f'Bin {r["id"]}: exact {r["lower"]} to {r["upper"]}; upper closed {r["upper_closed"]}; count {c}; paired count {r["paired_count"]}; paired weight {r["weight"]}; share {s if s is not None else "Not available"}'
        parts.append(f'<g><title>{e(label)}</title><text x="12" y="{y+15}">Bin {i}</text><rect x="132" y="{y}" width="192" height="18" fill="#f2f6fa" stroke="#506275"/><rect x="132" y="{y}" width="{px(Fraction(c,maximum),192)}" height="18" fill="#146044"/><text x="338" y="{y+15}">{c}</text><rect x="445" y="{y}" width="192" height="18" fill="#f2f6fa" stroke="#506275"/>')
        if share is None:parts.append(f'<text x="649" y="{y+15}">N/A</text><path d="M445 {y+9} H637" stroke="#506275" stroke-dasharray="4 5"/>')
        elif share==0:parts.append(f'<circle cx="445" cy="{y+9}" r="4" fill="#164c99"/><text x="649" y="{y+15}">0%</text>')
        else:
            pct=px(share,1000)
            parts.append(f'<rect x="445" y="{y}" width="{px(share,192)}" height="18" fill="#164c99"/><text x="649" y="{y+15}">{"&lt;0.1%" if pct==0 else str(pct//10)+"."+str(pct%10)+"%"}</text>')
        parts.append('</g>')
    return ''.join(parts)+'</g></svg>\n'
if __name__=="__main__":
    try:
        b=sys.stdin.buffer.read(65537)
        if len(b)>65536:raise ValueError("input too large")
        sys.stdout.write(render(json.loads(b)))
    except (ValueError,UnicodeError,RecursionError) as ex:
        print("invalid input:",ex,file=sys.stderr);sys.exit(2)

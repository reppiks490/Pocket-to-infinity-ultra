"""Passive marginal rank ranges for independently supplied abstract intervals."""
import sys
from html import escape
from rank_bounds import load
from sparse_rank import sparse
def svg(data):
    r=sparse(data);n=r["observed_count"];h=154+36*len(r["rows"])
    label_span=max(len(row["id"]) for row in r["rows"])
    left=max(184,32+14*label_span);right=left+392;w=right+204
    # 1 to n, exact rational scale; no midpoint marker or joint order inference.
    def px(k):
        if n<=1:return left+196
        return left+(392*(k-1)+((n-1)//2))//(n-1)
    def text(x,y,s,color="#172b4d",size=14):
        return f'<text x="{x}" y="{y}" fill="{color}" font-family="sans-serif" font-size="{size}">{escape(str(s))}</text>'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">','<title id="title">Abstract interval rank bounds</title>','<desc id="desc">Marginal possible rank positions among observed intervals; missing rows are unavailable. No joint ordering is inferred.</desc>',f'<rect width="{w}" height="{h}" fill="#ffffff"/>',text(18,28,"Marginal competition-rank bounds",size=20),text(18,52,f'{n} observed / {r["declared_count"]} declared; full scope {"available" if r["complete"] else "unavailable"}'),text(18,76,"Each range is independent of the others; no actual or joint ordering is inferred.",size=13)]
    if n:
        out += [f'<path d="M {px(1)} 104 H {px(n)}" stroke="#334155" stroke-width="2"/>',text(px(1)-4,99,"1")]
        if n>1:out.append(text(px(n)-8,99,n))
    for i,row in enumerate(r["rows"]):
        y=132+i*36;v=row["observed_subset"]
        out.append(text(18,y+5,row["id"]))
        if v is None:
            out.append(text(left,y+5,"Unavailable: "+row["state"],"#475569"));continue
        a,b=v["rank_min"],v["rank_max"]
        if a==b:out.append(f'<circle cx="{px(a)}" cy="{y}" r="5" fill="#0f766e" stroke="#172b4d" stroke-width="1"/>')
        else:out.append(f'<path d="M {px(a)} {y} H {px(b)} M {px(a)} {y-6} V {y+6} M {px(b)} {y-6} V {y+6}" fill="none" stroke="#0f766e" stroke-width="3"/>')
        out.append(text(right+26,y+5,str(a) if a==b else f"{a}–{b}"))
    out.append("</svg>")
    return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

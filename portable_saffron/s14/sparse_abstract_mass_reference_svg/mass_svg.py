"""Passive categorical coverage matrix for synthetic abstract mass cells."""
import sys
from html import escape
from mass_reference import load
from sparse_mass import sparse
def svg(d):
    r=sparse(d);nr=len(r["rows"]);nc=len(r["columns"]);width=880;bottom=120+nr*48;h=bottom+55+max(nr,nc)*22
    def txt(x,y,s,c="#172b4d",size=14):return f'<text x="{x}" y="{y}" fill="{c}" font-family="sans-serif" font-size="{size}">{escape(str(s))}</text>'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {h}" role="img" aria-labelledby="title desc">','<title id="title">Abstract mass-cell coverage matrix</title>','<desc id="desc">Cell states only, not mass magnitude or statistical inference. Observed zero is marked separately. Axis labels are mapped below.</desc>',f'<rect width="{width}" height="{h}" fill="#ffffff"/>',txt(18,28,"Abstract mass-cell coverage",size=20),txt(18,53,f'{r["observed"]} observed / {r["declared"]} declared; reference {r["reference_status"]}'),txt(18,77,"States only: OBS observed, ZERO observed zero; other states explicitly labeled.",size=13)]
    for j in range(nc):out.append(txt(96+j*90,110,f"C{j+1}"))
    for i in range(nr):out.append(txt(18,147+i*48,f"R{i+1}"))
    states={"absent":"ABSENT","null":"NULL","blank":"BLANK","invalid":"INVALID"}
    for k,rec in enumerate(r["records"]):
        i,j=divmod(k,nc);x=70+j*90;y=120+i*48;s=rec["state"];obs=s=="observed";label=("ZERO" if rec["mass"]=="0" else "OBS") if obs else states[s]
        fill="#0f766e" if obs else "#ffffff";fg="#ffffff" if obs else "#475569"
        out.append(f'<g><title>{escape(rec["row"]+" / "+rec["column"]+": "+s)}</title><rect x="{x}" y="{y}" width="82" height="40" rx="4" fill="{fill}" stroke="#334155"/>')
        out.append(txt(x+7,y+24,label,fg,12));out.append("</g>")
    out.append(txt(18,bottom+25,"Axis labels",size=16))
    for i,k in enumerate(r["rows"]):out.append(txt(18,bottom+49+i*22,f"R{i+1}: {k}",size=11))
    for j,k in enumerate(r["columns"]):out.append(txt(440,bottom+49+j*22,f"C{j+1}: {k}",size=11))
    out.append("</svg>");return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

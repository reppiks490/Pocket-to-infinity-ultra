"""Passive symbolic dependency matrix, not an inferred polynomial plot."""
import sys
from html import escape
from polynomial_calculus import load
from sparse_calculus import sparse
from calculus_display import SCALARS
def svg(d):
    r=sparse(d);n=len(r["input_records"]);width=max(760,260+30*n)
    e=lambda v:escape(str(v),quote=True)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="300" viewBox="0 0 {width} 300" role="img" aria-labelledby="title desc">','<title id="title">Formal polynomial dependency matrix</title>','<desc id="desc">O denotes known coefficient. U denotes an influential unknown. Z denotes an unknown with zero functional weight. Exact values remain in JSON.</desc>',f'<rect width="{width}" height="300" fill="#ffffff"/>','<g font-family="monospace" font-size="12" fill="#172b4d">','<text x="20" y="24" font-size="20" font-weight="bold">Formal polynomial dependency matrix</text>','<text x="20" y="47">O = observed; U = influential unknown; Z = unknown, zero weight.</text>']
    for i in range(n):out.append(f'<text x="{247+30*i}" y="72" text-anchor="middle">{i}</text>')
    for j,k in enumerate(SCALARS):
        y=80+34*j;unknown=set(r["functionals"][k]["unknown_influential_degrees"])
        out.append(f'<text x="20" y="{y+20}">{e(k)}</text>')
        for i,x in enumerate(r["input_records"]):
            state="O" if x["state"]=="observed" else "U" if i in unknown else "Z"
            color={"O":"#0d603e","U":"#70411b","Z":"#172b4d"}[state]
            xx=233+30*i;out.append(f'<g data-functional="{e(k)}" data-degree="{i}" data-state="{state}"><title>{e(k)}, degree {i}: {state}</title><rect x="{xx}" y="{y}" width="28" height="28" rx="3" fill="#ffffff" stroke="{color}" stroke-width="2"/><text x="{xx+14}" y="{y+19}" text-anchor="middle" fill="{color}" font-weight="bold">{state}</text></g>')
    out+=['<text x="20" y="284">Z means a zero functional weight, not an imputed coefficient.</text>','</g>','</svg>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(svg(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

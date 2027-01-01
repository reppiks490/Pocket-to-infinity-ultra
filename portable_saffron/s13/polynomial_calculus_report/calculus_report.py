"""Static formal calculus determinacy report with exact values."""
import sys,json
from html import escape
from polynomial_calculus import load
from sparse_calculus import sparse
from calculus_display import SCALARS
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact formal calculus</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact formal polynomial calculus</h1><p>Abstract supplied coefficients, oriented rational bounds, no imputation. An unknown term has zero influence only if its exact functional weight vanishes.</p><section><h2>Integral</h2><dl>']
    for k,v in [("Start bound",r["bounds"][0]),("End bound",r["bounds"][1]),("Known integral subtotal",r["functionals"]["signed_integral"]["known_subtotal"]),("Full signed integral",r["signed_integral"])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="{"unavailable" if v is None else "known"}">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table("Functional determinacy",["Functional","Known subtotal","Full exact","Influential unknown degrees","Required weights"],[(k,r["functionals"][k]["known_subtotal"],r[k],str(r["functionals"][k]["unknown_influential_degrees"]),r["functionals"][k]["required_nonzero_weights"]) for k in SCALARS])
    out+=table("Original coefficients",["Degree","State","Raw (JSON)","Exact"],[(x["degree"],x["state"],json.dumps(x["raw"],ensure_ascii=True,allow_nan=False),x["coefficient"]) for x in r["input_records"]])
    out+=table("Derived coefficient arrays",["Kind","Degree","Exact","Display"],[(k,i,v,(r["coefficient_display"][k][i] or {}).get("display")) for k in ("derivative","primitive_zero_constant") for i,v in enumerate(r[k])])
    out+=table("Signed integral contributions",["Degree","Exact weight","Exact term","Display","Residual"],[(x["degree"],x["weight"],x["exact"],(x["display"] or {}).get("display"),(x["display"] or {}).get("display_minus_exact")) for x in r["integral_terms"]])
    out+=['<p>Exact JSON is authoritative. Unknown coefficients are not estimated. Static report only, not a physical or predictive analysis.</p></main></html>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

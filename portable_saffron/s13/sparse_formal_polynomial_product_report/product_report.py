"""Passive HTML abstract formal polynomial product coverage report."""
import sys,json
from html import escape
from polynomial_product import load
from sparse_product import sparse
def esc(v):return escape(str(v),quote=True)
def report(d):
    r=sparse(d)
    out=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Formal polynomial product</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f8fafc;color:#172b4d;margin:0}main{max-width:84rem;margin:auto;padding:1rem}h1{font-size:clamp(1.5rem,4vw,2.2rem)}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem}.card{background:#ffffff;border:1px solid #334155;padding:1rem;border-radius:.5rem;overflow-wrap:anywhere}.scroll{overflow-x:auto;background:#ffffff;border:1px solid #334155}.scroll:focus{outline:3px solid #0f766e}table{border-collapse:collapse;width:100%;min-width:52rem;table-layout:fixed}th,td{text-align:left;padding:.6rem;vertical-align:top;border-bottom:1px solid #cbd5e1;overflow-wrap:anywhere}thead th{background:#172b4d;color:#ffffff}.muted{color:#475569}code{white-space:pre-wrap;overflow-wrap:anywhere}caption{text-align:left;font-weight:600;padding:.6rem}</style></head><body><main>','<h1>Formal polynomial product coverage</h1>','<p>These are abstract coefficients by ascending degree. Known sums include only product terms with both factors observed. Missing coefficients are not inferred as zero; full coefficients require every contributing pair.</p>','<div class="summary">']
    for k in ("required_terms","observed_terms","coefficient_count","complete_coefficient_count","complete"):
        out.append(f'<div class="card"><strong>{esc(k.replace("_"," "))}</strong><br>{esc(r[k])}</div>')
    out+=['</div>',f'<p>Full product: {"available" if r["complete"] else "incomplete"}. Full degree: {esc(r["full_degree"]) if r["complete"] else "Unavailable"}. Display {r["places"]} places, {esc(r["mode"])}; no forced conservation.</p>','<h2>Declared coefficient inputs</h2>','<div class="scroll" tabindex="0" role="region" aria-label="Input coefficients"><table><caption>Input coverage and literal values</caption><thead><tr><th scope="col">Side</th><th scope="col">Degree</th><th scope="col">State</th><th scope="col">Raw</th><th scope="col">Exact</th></tr></thead><tbody>']
    for row in r["input_records"]:
        raw=json.dumps(row["raw"],ensure_ascii=True,sort_keys=True,allow_nan=False) if row["present"] else "Absent"
        out.append(f'<tr><td>{esc(row["side"])}</td><th scope="row">{row["degree"]}</th><td>{esc(row["state"])}</td><td><code>{esc(raw)}</code></td><td>{esc(row["exact"]) if row["exact"] is not None else "Unavailable"}</td></tr>')
    out+=['</tbody></table></div>','<h2>Output coefficient coverage</h2>','<div class="scroll" tabindex="0" role="region" aria-label="Output coefficients"><table><caption>Partial sums and available full coefficients</caption><thead><tr><th scope="col">Degree</th><th scope="col">Observed / required terms</th><th scope="col">Known sum</th><th scope="col">Full exact</th><th scope="col">Display</th><th scope="col">Display minus exact</th></tr></thead><tbody>']
    for row in r["coefficients"]:
        f=row["full"] or {};v=row["known_sum"]
        out.append(f'<tr><th scope="row">{row["degree"]}</th><td>{row["observed_terms"]} / {row["required_terms"]}</td><td>{esc(v) if v is not None else "Unavailable"}</td><td>{esc(f.get("exact","Unavailable"))}</td><td>{esc(f.get("display","Unavailable"))}</td><td>{esc(f.get("display_minus_exact","Unavailable"))}</td></tr>')
    out+=['</tbody></table></div>','<p class="muted">Formal educational algebra only. No physical signal, control, prediction or consequential interpretation. Static output; browser, mobile, Office and assistive technology not verified.</p>','</main></body></html>']
    return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

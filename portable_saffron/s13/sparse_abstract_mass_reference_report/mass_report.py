"""Passive HTML report for abstract two-axis mass reference coverage."""
import json,sys
from html import escape
from mass_reference import load
from sparse_mass import sparse
def esc(v):return escape(str(v),quote=True)
def val(v):return "Unavailable" if v is None else esc(v)
def report(d):
    r=sparse(d)
    out=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract mass reference</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f8fafc;color:#172b4d;margin:0}main{max-width:84rem;margin:auto;padding:1rem}h1{font-size:clamp(1.5rem,4vw,2.2rem)}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem}.card{background:#ffffff;border:1px solid #334155;padding:1rem;border-radius:.5rem;overflow-wrap:anywhere}.scroll{overflow-x:auto;background:#ffffff;border:1px solid #334155}.scroll:focus{outline:3px solid #0f766e}table{border-collapse:collapse;width:100%;min-width:58rem;table-layout:fixed}th,td{text-align:left;padding:.6rem;vertical-align:top;border-bottom:1px solid #cbd5e1;overflow-wrap:anywhere}thead th{background:#172b4d;color:#ffffff}.muted{color:#475569}code{white-space:pre-wrap;overflow-wrap:anywhere}caption{text-align:left;font-weight:600;padding:.6rem}</style></head><body><main>','<h1>Abstract mass reference and coverage</h1>','<p>Reference cell = row total × column total / table total, only for a complete table with positive total. This is a descriptive reference, not a statistical inference or probability. Missing items are not imputed.</p>','<div class="summary">']
    for k in ("declared","observed","unavailable","known_subtotal","full_total","reference_status","normalized_half_l1"):
        out.append(f'<div class="card"><strong>{esc(k.replace("_"," "))}</strong><br>{val(r[k])}</div>')
    out+=['</div>',f'<p>Complete table: {"Yes" if r["complete"] else "No"}. Display {r["places"]} places, {esc(r["mode"])}. Known subtotals do not certify full totals.</p>','<h2>Marginal coverage</h2>','<div class="scroll" tabindex="0" role="region" aria-label="Marginal coverage table"><table><caption>Row and column observations</caption><thead><tr><th scope="col">Axis</th><th scope="col">Label</th><th scope="col">Observed / required</th><th scope="col">Known subtotal</th><th scope="col">Full total</th></tr></thead><tbody>']
    for axis in ("row","column"):
        for x in r[axis+"_coverage"]:out.append(f'<tr><td>{axis}</td><th scope="row">{esc(x["id"])}</th><td>{x["observed"]} / {x["required"]}</td><td>{val(x["known_subtotal"])}</td><td>{val(x["full_total"])}</td></tr>')
    out+=['</tbody></table></div>','<h2>Cell values and reference differences</h2>','<div class="scroll" tabindex="0" role="region" aria-label="Mass cell table"><table><caption>Declared cells and exact available reference</caption><thead><tr><th scope="col">Row</th><th scope="col">Column</th><th scope="col">State</th><th scope="col">Mass / raw</th><th scope="col">Reference</th><th scope="col">Difference</th><th scope="col">Reference display</th><th scope="col">Difference display</th></tr></thead><tbody>']
    for x in r["records"]:
        raw=json.dumps(x["raw"],ensure_ascii=True,sort_keys=True,allow_nan=False) if x["present"] else "Absent"
        out.append(f'<tr><th scope="row">{esc(x["row"])}</th><td>{esc(x["column"])}</td><td>{esc(x["state"])}</td><td><code>{esc(raw)}</code></td><td>{val(x["reference"])}</td><td>{val(x["difference"])}</td><td>{val((x["reference_display"] or {}).get("display"))}</td><td>{val((x["difference_display"] or {}).get("display"))}</td></tr>')
    out+=['</tbody></table></div>','<p class="muted">Synthetic abstract numerical labels only; no personal profiling, statistical significance, population, causality or consequential decision claims. Static report; actual browser, mobile and assistive technology not verified.</p>','</main></body></html>']
    return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

"""Offline passive HTML for abstract marginal interval-rank coverage."""
import sys,json
from html import escape
from sparse_rank import sparse
from rank_bounds import load
def esc(v):return escape(str(v),quote=True)
def report(data):
    r=sparse(data)
    out=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract interval rank bounds</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f8fafc;color:#172b4d;margin:0}main{max-width:84rem;margin:auto;padding:1rem}h1{font-size:clamp(1.5rem,4vw,2.2rem)}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem}.card{border:1px solid #334155;background:#ffffff;padding:1rem;border-radius:.5rem;overflow-wrap:anywhere}.scroll{overflow-x:auto;background:#ffffff;border:1px solid #334155}.scroll:focus{outline:3px solid #0f766e}table{border-collapse:collapse;width:100%;min-width:62rem}th,td{text-align:left;padding:.6rem;vertical-align:top;border-bottom:1px solid #cbd5e1;overflow-wrap:anywhere}th{background:#172b4d;color:#ffffff}.muted{color:#475569}.ok{color:#0f766e}code{white-space:pre-wrap;overflow-wrap:anywhere}caption{text-align:left;font-weight:600;padding:.6rem}</style></head><body><main>','<h1>Abstract interval rank bounds</h1>','<p>Ascending competition rank is 1 plus the number of strictly lower values. Each bound is marginal; no actual or joint ordering, probability, or population percentile is inferred.</p>','<div class="summary">']
    for k in ("declared_count","observed_count","unavailable_count","complete"):
        out.append(f'<div class="card"><strong>{esc(k.replace("_"," "))}</strong><br>{esc(r[k])}</div>')
    out+=['</div>',f'<h2>Coverage and display</h2><p>Full-declared rank: {"available" if r["complete"] else "unavailable"}; observed-subset ranks refer only to valid supplied intervals. Fraction means strictly lower among other observed values; singleton undefined. Display: {esc(r["places"])} places, {esc(r["mode"])}.</p>', '<ul>']
    for k,v in r["counts"].items():out.append(f'<li>{esc(k)}: {v}</li>')
    out+=['</ul>','<h2>Marginal bounds, not a joint order</h2>','<div class="scroll" tabindex="0" role="region" aria-label="Interval rank table"><table><caption>Declared items, observed-subset bounds and full availability</caption><thead><tr><th scope="col">Label</th><th scope="col">State</th><th scope="col">Input interval / literal record</th><th scope="col">Observed rank</th><th scope="col">Possible / certain ties</th><th scope="col">Exact lower fraction</th><th scope="col">Outward display / certified nearest</th><th scope="col">Full declared</th></tr></thead><tbody>']
    for row in r["rows"]:
        v=row["observed_subset"];f=(v or {}).get("strict_lower_fraction")
        rank=f'{v["rank_min"]}–{v["rank_max"]}' if v else "Unavailable"
        ties=f'{v["possible_ties"]} / {v["certain_ties"]}' if v else "Unavailable"
        fraction=f'{f["minimum"]}–{f["maximum"]}' if f else "Undefined"
        dec=f'{f["outward_minimum"]}–{f["outward_maximum"]} / {f["certified_nearest"] or "ambiguous"}' if f else "Undefined"
        raw=json.dumps(row["raw"],ensure_ascii=True,sort_keys=True,allow_nan=False) if row["present"] else "Absent"
        out.append(f'<tr><th scope="row">{esc(row["id"])}</th><td>{esc(row["state"])}</td><td><code>{esc(raw)}</code></td><td>{esc(rank)}</td><td>{esc(ties)}</td><td>{esc(fraction)}</td><td>{esc(dec)}</td><td>{"Available" if row["full_declared"] is not None else "Unavailable"}</td></tr>')
    out+=['</tbody></table></div>','<p class="muted">Synthetic abstract values only. No people ranking, consequential decisions, investment or physical interpretation. This is a static report, not a verified mobile or Office rendering.</p>','</main></body></html>']
    return "\n".join(out)+"\n"
def main():
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

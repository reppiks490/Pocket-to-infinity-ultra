"""Passive exact marginal rebin report; bounds are not a joint placement."""
import sys,json
from html import escape
from rebin_bounds import load
from sparse_rebin import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact marginal rebin bounds</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact marginal rebin bounds</h1><p>Half-open abstract bins. No assumed uniformity or joint upper vector. Missing nonnegative mass is not imputed; upper may be unbounded.</p><section><h2>Mass totals</h2><dl>']
    for k,v in [("Known total mass",r["known_total_mass"]),("Full total mass",r["total_mass"]),("Total status",r["total_mass_status"]),("All targets exact",r["all_exact"])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="{"unavailable" if v is None or v=="unbounded_above" else "known"}">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table("Marginal target bounds",["Target","Known-only lower","Known-only upper","Full lower","Full upper","Certified display"],[(f'[{x["start"]}, {x["end"]})',x["known_lower"],x["known_upper"],x["lower"],x["upper"] if x["upper"] is not None else "Unbounded",x["display"]["certified_nearest"]) for x in r["target_bins"]])
    out+=table("Target support",["Target index","Possible sources","Forced sources","Unknown possible sources"],[(x["index"],x["possible_sources"],x["forced_sources"],x["unknown_possible_sources"]) for x in r["target_bins"]])
    out+=table("Source coverage",["Source","State","Raw mass (JSON)","Exact mass","Possible target indices"],[(f'[{x["start"]}, {x["end"]})',x["state"],json.dumps(x["raw"],ensure_ascii=True,allow_nan=False),x["mass"],x["possible_targets"]) for x in r["source_bins"]])
    out+=['<p>Full lower is an attainable marginal bound under the nonnegative unknown-mass model; zero lower is never an observed zero. No physical, time, financial or predictive interpretation. Exact JSON is authoritative.</p></main></html>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

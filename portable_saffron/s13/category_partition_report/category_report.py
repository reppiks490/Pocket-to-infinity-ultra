"""Passive abstract category coverage report."""
import sys,json
from html import escape
from category_partition import load
from sparse_category_partition import sparse,STATES
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract category coverage</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact abstract category coverage</h1><p>Half-open supplied intervals only. Unknown and uncovered never count as a shared category match. No physical or time interpretation.</p><section><h2>Summary</h2><dl>']
    for k,v in [("Domain length",r["domain_length"]),("Joint observed length",r["joint_known_length"]),("Match fraction given joint observed",r["match_fraction_given_joint"]),("Display status",r["display_status"])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="{"unavailable" if v is None or r["display_status"].startswith("refused") and k=="Display status" else "known"}">{e(v)}</dd></div>')
    out+=['</dl></section>']
    dp={x["id"]:x for x in r["display"]["categories"]} if r["display"] else {}
    out+=table("Category widths",["Category","Exact length","Conserved display","Independent rounding","Residual"],[(x["id"],x["length"],dp.get(x["id"],{}).get("display"),dp.get(x["id"],{}).get("independent_display"),dp.get(x["id"],{}).get("display_minus_exact")) for x in r["categories"]])
    out+=table("Coverage by state",["Side","State","Exact length","Count"],[(s,k,r["state_lengths"][s][k],r["state_counts"][s][k]) for s in ("left","right") for k in STATES])
    out+=['<p>Uncovered counts atomic segments; other state counts are supplied interval records.</p>']
    out+=table("Atomic intervals",["Start","End","Length","Left label/state","Right label/state","Class"],[(x["start"],x["end"],x["length"],f'{x["left"] or "—"} / {x["left_state"]}',f'{x["right"] or "—"} / {x["right_state"]}',x["category"]) for x in r["segments"]])
    out+=table("Declared records",["Side","Start","End","State","Raw label (JSON)"],[(x["side"],x["start"],x["end"],x["state"],json.dumps(x["raw_label"],ensure_ascii=True,allow_nan=False)) for x in r["input_records"]])
    out+=['<p>Exact JSON remains authoritative. Standalone static report, not installed host or accessibility certification.</p></main></html>']
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

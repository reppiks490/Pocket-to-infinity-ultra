"""Offline static report with literal material states, no purchase or active content."""
from html import escape
import json,sys
from material_batch import audit
from pack_plan import parse
CSS=""":root{color-scheme:light;--ink:#172b3c;--muted:#45576b;--surface:#fff;--wash:#eef3f7;--accent:#0d5c63;--line:#c9d5df}
*{box-sizing:border-box}body{margin:0;background:var(--wash);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{max-width:78rem;margin:auto;padding:1rem}header{background:var(--surface);border:1px solid var(--line);padding:1.4rem;border-radius:.75rem}
h1,h2{line-height:1.2;overflow-wrap:anywhere}p{color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.65rem;margin:1rem 0}
.card{background:var(--surface);padding:1rem;border:1px solid var(--line);border-radius:.65rem}.num{display:block;font-size:1.5rem;color:var(--accent);overflow-wrap:anywhere}
.scroll{max-width:100%;overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:.5rem}
table{border-collapse:collapse;width:100%;min-width:42rem}#items{min-width:52rem}caption{text-align:left;padding:.6rem;font-weight:600;color:var(--ink)}th,td{text-align:left;padding:.55rem;border-bottom:1px solid var(--line);overflow-wrap:anywhere;vertical-align:top}th{background:var(--wash);color:var(--ink)}td:last-child{max-width:26rem}tbody tr:nth-child(even){background:var(--wash)}.scroll:focus-visible{outline:3px solid var(--accent);outline-offset:2px}"""
def e(v):return escape(str(v),quote=True)
def ratio(v):return v if v is not None else "Not applicable"
def table(id,title,headers,rows):
    cells=lambda tag,values:"".join("<"+tag+(" scope=\"col\"" if tag=="th" else "")+">"+e(v)+"</"+tag+">" for v in values)
    return '<div class="scroll" tabindex="0" role="region" aria-label="'+e(title)+'"><table id="'+id+'"><caption>'+e(title)+'</caption><thead><tr>'+cells("th",headers)+'</tr></thead><tbody>'+"".join("<tr>"+cells("td",r)+"</tr>" for r in rows)+"</tbody></table></div>"
def render(request):
    a=audit(request);s=a["summary"]
    labels={"planned":"Planned","absent_stock":"Absent stock","missing_quantity":"Missing quantity","null_quantity":"Null quantity","blank_quantity":"Blank quantity","unit_mismatch":"Unit mismatch","invalid_quantity":"Invalid quantity"}
    rows=[]
    for r in a["items"]:
        stock=r.get("stock");v="Absent" if stock is None else "Missing" if "available" not in stock else "json:"+json.dumps(stock["available"],ensure_ascii=True,separators=(",",":"))
        calc=r["plan"] or {};rows.append([r["id"],r["unit"],labels[r["status"]],r["required"],stock["unit"] if stock else "",v,calc.get("packs",""),calc.get("remaining","")])
    cards=[("Planned items",f'{s["planned"]} / {s["items"]}'),("Exact coverage",ratio(s["coverage"])),("Known packs only",s["known_packs"]),("Unplanned items",s["unplanned"])]
    header=''.join('<div class="card">'+e(k)+'<strong class="num">'+e(v)+'</strong></div>' for k,v in cards)
    state="Complete planning coverage" if s["all_items_planned"] else "Incomplete plan" if s["items"] else "No declared materials"
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Material planning coverage</title><style>'+CSS+'</style></head><body><main><header><h1>Material planning coverage</h1><p><strong>'+state+'</strong> · '+e(a["batches"])+' batches. Pack counts cover planned items only. Unknown stock is not zero; distinct materials are not pooled.</p></header><section class="cards" aria-label="Coverage summary">'+header+'</section><h2>Per-material plan and gaps</h2>'+table("items","Per-material plan and gaps",["Material ID","Unit","Status","Required","Stock unit","Stock literal","Known packs","Remaining"],rows)+'<p>Stock literals are escaped JSON; unknown pack count/remaining stay blank. Exact fractions, no prices or purchases, no inferred conversion. No physical print, mobile runtime, installed Pocket or accessibility certification.</p></main></body></html>\n'
if __name__=="__main__":
    try:sys.stdout.write(render(parse(sys.stdin.read(500001))))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)

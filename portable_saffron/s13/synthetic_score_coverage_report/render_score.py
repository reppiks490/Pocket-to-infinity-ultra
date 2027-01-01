"""Offline static report with synthetic score coverage display and exact bounds."""
from html import escape
import json,sys
from score_coverage import audit
from score_round import parse
from fractions import Fraction as F
CSS=""":root{color-scheme:light;--ink:#172b3c;--muted:#45576b;--surface:#fff;--wash:#eef3f7;--accent:#0d5c63;--line:#c9d5df}
*{box-sizing:border-box}body{margin:0;background:var(--wash);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{max-width:78rem;margin:auto;padding:1rem}header{background:var(--surface);border:1px solid var(--line);padding:1.4rem;border-radius:.75rem}
h1,h2{line-height:1.2;overflow-wrap:anywhere}p{color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.65rem;margin:1rem 0}
.card{background:var(--surface);padding:1rem;border:1px solid var(--line);border-radius:.65rem}.num{display:block;font-size:1.5rem;color:var(--accent);overflow-wrap:anywhere}
.scroll{max-width:100%;overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:.5rem}
table{border-collapse:collapse;width:100%;min-width:42rem}#items{min-width:56rem}caption{text-align:left;padding:.6rem;font-weight:600;color:var(--ink)}th,td{text-align:left;padding:.55rem;border-bottom:1px solid var(--line);overflow-wrap:anywhere;vertical-align:top}th{background:var(--wash);color:var(--ink)}td:last-child{max-width:26rem}tbody tr:nth-child(even){background:var(--wash)}.range{display:block;width:100%;height:auto;background:var(--surface);border:1px solid var(--line);border-radius:.5rem}.scroll:focus-visible{outline:3px solid var(--accent);outline-offset:2px}"""
def e(v):return escape(str(v),quote=True)
def ratio(v):return v if v is not None else "Not applicable"
def table(id,title,headers,rows):
    cells=lambda tag,values:"".join("<"+tag+(" scope=\"col\"" if tag=="th" else "")+">"+e(v)+"</"+tag+">" for v in values)
    return '<div class="scroll" tabindex="0" role="region" aria-label="'+e(title)+'"><table id="'+id+'"><caption>'+e(title)+'</caption><thead><tr>'+cells("th",headers)+'</tr></thead><tbody>'+"".join("<tr>"+cells("td",r)+"</tr>" for r in rows)+"</tbody></table></div>"
def range_svg(s,t):
    if s["lower_percent"] is None:return '<p>No declared score opportunities.</p>'
    lower=F(s["lower_percent"])*9;upper=F(s["upper_percent"])*9
    lo=50+lower.numerator//lower.denominator;hi=50+(upper.numerator+upper.denominator-1)//upper.denominator
    threshold=F(t)*9;tx=50+threshold.numerator//threshold.denominator
    desc="Possible exact score range "+s["lower_percent"]+" to "+s["upper_percent"]+" percent; threshold "+t+" percent. Plot positions rounded outward; text is exact."
    marker='<circle cx="'+str(lo)+'" cy="32" r="5" fill="#0d5c63" stroke="#fff" stroke-width="1.5"/>' if lower==upper else ""
    return '<svg class="range" viewBox="0 0 1000 80" role="img" aria-labelledby="range-title range-desc" data-lower="'+str(lo)+'" data-upper="'+str(hi)+'" data-threshold="'+str(tx)+'"><title id="range-title">Possible score interval</title><desc id="range-desc">'+e(desc)+'</desc><rect x="50" y="22" width="900" height="20" rx="5" fill="#c9d5df"/><rect x="'+str(lo)+'" y="22" width="'+str(hi-lo)+'" height="20" fill="#0d5c63"/><line x1="'+str(tx)+'" x2="'+str(tx)+'" y1="12" y2="52" stroke="#fff" stroke-width="7"/><line x1="'+str(tx)+'" x2="'+str(tx)+'" y1="12" y2="52" stroke="#172b3c" stroke-width="3"/>'+marker+'<text x="50" y="65" fill="#172b3c" font-size="13">0%</text><text x="950" y="65" text-anchor="end" fill="#172b3c" font-size="13">100%</text></svg>'
def render(request):
    a=audit(request);s=a["summary"];p=a["policy"]
    labels={"observed":"Observed","absent":"Absent","missing":"Missing","null":"Null","blank":"Blank","invalid":"Invalid"}
    rows=[]
    for r in a["items"]:
        o=r.get("observation");v="Absent" if o is None else "Missing" if "earned" not in o else "json:"+json.dumps(o["earned"],ensure_ascii=True,separators=(",",":"))
        calc=r["score"] or {};rows.append([r["id"],r["weight"],r["maximum"],labels[r["status"]],v,calc.get("percent_exact",""),calc.get("display_percent",""),"Yes" if calc.get("rounding_changes_threshold") else "No" if calc else ""])
    states={"no_items":"No declared items","guaranteed_meets":"Meets threshold under every bounded completion","guaranteed_below":"Below threshold under every bounded completion","unresolved":"Unresolved"}
    cards=[("Observed items",f'{s["observed_items"]} / {s["total_items"]}'),("Observed weight fraction",ratio(s["weight_coverage"])),("Observed score exact %",ratio((s["observed_score"] or {}).get("percent_exact"))),("Full possible exact %",ratio(s["lower_percent"])+" to "+ratio(s["upper_percent"]))]
    header=''.join('<div class="card">'+e(k)+'<strong class="num">'+e(v)+'</strong></div>' for k,v in cards)
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Synthetic weighted score coverage</title><style>'+CSS+'</style></head><body><main><header><h1>Synthetic score coverage</h1><p><strong>'+e(states[s["threshold_state"]])+'</strong> · illustrative threshold '+e(p["threshold_percent"])+'%. Conditional mathematical bounds, not an official grade or a prediction.</p></header><section class="cards" aria-label="Coverage summary">'+header+'</section><h2>Possible score interval</h2>'+range_svg(s,p["threshold_percent"])+'<p>Blue-green interval and dark threshold marker use approximate outward-rounded drawing positions. Exact endpoint text above is authoritative. Unknown scores are not imputed.</p><h2>Per-item evidence</h2>'+table("items","Per-item evidence",["Item","Weight","Maximum","Status","Earned literal","Exact %","Display %","Rounding changes threshold"],rows)+'<p>Offline synthetic diagnostic. No real gradebook, actual viewport, accessibility or installed Pocket certification.</p></main></body></html>\n'
if __name__=="__main__":
    try:sys.stdout.write(render(parse(sys.stdin.read(500001))))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)

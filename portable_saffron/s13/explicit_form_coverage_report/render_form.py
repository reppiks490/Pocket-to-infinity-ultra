"""Offline static report with literal state labels, not active form controls."""
from html import escape
import json,sys
from form_coverage import audit,parse
CSS=""":root{color-scheme:light;--ink:#172b3c;--muted:#45576b;--surface:#fff;--wash:#eef3f7;--accent:#0d5c63;--line:#c9d5df}
*{box-sizing:border-box}body{margin:0;background:var(--wash);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{max-width:78rem;margin:auto;padding:1rem}header{background:var(--surface);border:1px solid var(--line);padding:1.4rem;border-radius:.75rem}
h1,h2{line-height:1.2;overflow-wrap:anywhere}p{color:var(--muted)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.65rem;margin:1rem 0}
.card{background:var(--surface);padding:1rem;border:1px solid var(--line);border-radius:.65rem}.num{display:block;font-size:1.5rem;color:var(--accent);overflow-wrap:anywhere}
.scroll{max-width:100%;overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:.5rem}
table{border-collapse:collapse;width:100%;min-width:42rem}#fields{min-width:66rem}caption{text-align:left;padding:.6rem;font-weight:600;color:var(--ink)}th,td{text-align:left;padding:.55rem;border-bottom:1px solid var(--line);overflow-wrap:anywhere;vertical-align:top}th{background:var(--wash);color:var(--ink)}td:last-child{max-width:26rem}tbody tr:nth-child(even){background:var(--wash)}.scroll:focus-visible{outline:3px solid var(--accent);outline-offset:2px}"""
def e(v):return escape(str(v),quote=True)
def ratio(v):return v if v is not None else "Not applicable"
def table(id,title,headers,rows):
    cells=lambda tag,values:"".join("<"+tag+(" scope=\"col\"" if tag=="th" else "")+">"+e(v)+"</"+tag+">" for v in values)
    return '<div class="scroll" tabindex="0" role="region" aria-label="'+e(title)+'"><table id="'+id+'"><caption>'+e(title)+'</caption><thead><tr>'+cells("th",headers)+'</tr></thead><tbody>'+"".join("<tr>"+cells("td",r)+"</tr>" for r in rows)+"</tbody></table></div>"
def render(request):
    a=audit(request);s=a["summary"]
    fields=[[k,f["type"],f["required"],f["required_valid"],ratio(f["required_fraction"]),f["optional"],f["not_applicable"],*[f["states"][z] for z in ("absent","null","blank","invalid","valid")],f["unexpected_nonblank"]] for k,f in a["fields"].items()]
    forms=[[r["id"],r["required"],r["required_valid"],ratio(r["required_fraction"])] for r in a["rows"]]
    cells=[[r["id"],c["field"],c["role"],c["state"],"json:"+json.dumps(c["value"],ensure_ascii=True,separators=(",",":")) if "value" in c else "Absent","Yes" if c["unexpected_nonblank"] else "No"] for r in a["rows"] for c in r["cells"]]
    cards=[("Valid required fields",f'{s["required_valid"]} / {s["required"]}'),("Exact required coverage",ratio(s["required_fraction"])),("Complete required forms",f'{s["complete_required_rows"]} / {s["rows_with_required"]}'),("Unexpected nonblank",s["unexpected_nonblank"])]
    header=''.join('<div class="card">'+e(k)+'<strong class="num">'+e(v)+'</strong></div>' for k,v in cards)
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Form applicability coverage</title><style>'+CSS+'</style></head><body><main><header><h1>Form applicability coverage</h1><p>Required, optional and not-applicable roles are declared, not inferred. Valid zero and false count. Unknown and invalid values are not filled in.</p></header><section class="cards" aria-label="Coverage summary">'+header+'</section><h2>Field coverage</h2>'+table("fields","Field coverage",["Field","Type","Required","Valid required","Coverage","Optional","Not applicable","Absent","Null","Blank","Invalid","Valid","Unexpected"],fields)+'<h2>Form coverage</h2>'+table("forms","Form coverage",["Form","Required","Valid required","Coverage"],forms)+'<h2>Literal field evidence</h2><p>Nonblank unexpected values are flagged; the exact JSON literal distinguishes zero, false, empty and null. Coverage is required valid / required opportunities.</p>'+table("cells","Literal field evidence",["Form","Field","Role","State","Literal value","Unexpected"],cells)+'<p>Offline diagnostic, no inferred applicability or source authenticity. No physical print, mobile runtime, installed Pocket or accessibility certification.</p></main></body></html>\n'
if __name__=="__main__":
    try:sys.stdout.write(render(parse(sys.stdin.read(2_000_001))))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)

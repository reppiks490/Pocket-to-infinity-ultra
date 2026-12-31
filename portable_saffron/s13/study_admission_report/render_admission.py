"""Static study admission diagnostic report; no raw source values."""
import hashlib,html,json,sys
from pathlib import Path
from study_admission import inspect_runs,STATES
PIN="dd6d868df9968be2e4c0155089565efda4ffca70cd400d244f597cc567c37f6b"
def render(a):
    if hashlib.sha256(Path(__file__).with_name("study_admission.py").read_bytes()).hexdigest()!=PIN:raise ValueError("admission source mismatch")
    r=inspect_runs(a);s=r["summary"]
    digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def esc(v):return html.escape("—" if v is None else str(v),quote=True)
    def table(id,title,headers,rows):
        body=[]
        for row in rows:
            body.append("<tr>"+"".join('<td'+(' class="'+v+'"' if type(v) is str and v in STATES else '')+'>'+esc(v)+'</td>' for v in row)+"</tr>")
        return '<section><h2>'+esc(title)+'</h2><div class="scroll"><table id="'+id+'"><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div></section>'
    cards=[("Union IDs",s["union_ids"]),("Eligible pairs",s["eligible_pairs"]),("Coverage",s["eligible_fraction"]),("Numeric preflight","Ready" if s["all_ready"] else "Not ready")]
    rows=[[x["id"],x["before"]["state"],x["before"]["value_sha256"],x["before"]["codepoints"],x["after"]["state"],x["after"]["value_sha256"],x["after"]["codepoints"],"Yes" if x["eligible"] else "No"] for x in r["rows"]]
    counts=[[state,s["before"][state],s["after"][state]] for state in STATES]
    return '<!doctype html>\n<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Study run admission diagnostic</title><style>body{margin:0;background:#eef3f7;color:#172537;font:16px/1.5 system-ui,sans-serif}main{max-width:76rem;margin:auto;padding:1rem}header,article,section{background:#fff;border:1px solid #b6c3d0;border-radius:.5rem;padding:1rem;margin-bottom:1rem}h1{margin:.1rem 0;font-size:1.8rem;overflow-wrap:anywhere;white-space:pre-wrap}h2{font-size:1.15rem;margin:0 0 .5rem}article h2{font-size:1rem}strong{font-size:1.25rem}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.6rem}.scroll{overflow:auto}table{border-collapse:collapse;min-width:44rem;width:100%;table-layout:auto}th,td{text-align:left;padding:.5rem;border-bottom:1px solid #ccd4dd;vertical-align:top;overflow-wrap:anywhere;white-space:pre-wrap}th{background:#dbe6f0}code{overflow-wrap:anywhere;color:#174770}.warning,.not_supplied,.reported_null,.missing_value,.empty,.whitespace,.wrong_type,.too_long,.malformed,.precision_loss,.out_of_range{color:#80500e;font-weight:bold}.valid{color:#145d41;font-weight:bold}.not_ready{color:#495c6d;font-weight:bold}</style><main><header><h1>Study run admission diagnostic</h1><p class="warning">Numeric preflight only, not native readiness. No raw source values or automatic import.</p><p>Canonical diagnostic SHA-256: <code>'+digest+'</code></p></header><div class="cards">'+''.join('<article><h2>'+esc(k)+'</h2><strong>'+esc(v)+'</strong></article>' for k,v in cards)+'</div><p>Coverage uses the union of caller-declared IDs, not the intersection. Valid zero is distinct from missing. Hashes verify supplied text bytes only and do not anonymize low-entropy values.</p>'+table("counts","States by supplied run",["State","Before","After"],counts)+table("records","Explicit ID record audit",["ID","Before state","Before SHA-256","Codepoints","After state","After SHA-256","Codepoints","Eligible"],rows)+'<p>Full diagnostic JSON and typed CSV remain authoritative. No source authenticity, scientific inference, spreadsheet application, browser viewport or installed host certified.</p></main></html>\n'
if __name__=="__main__":sys.stdout.buffer.write(render(json.load(sys.stdin)).encode("utf-8"))

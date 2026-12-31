"""Static paired quality summary; pair detail JSON is authoritative."""
import hashlib,html,json,sys
from pathlib import Path
PIN="5241e2255797d77e71837ff9759bbb92b33b24762ef420776570c07213f8514d"
CATS=("absent","null","blank","zero","boolean","integer","text")
STATES=("agreed","conflict","left_only","right_only","both_absent")
CSS="""*{box-sizing:border-box}body{margin:0;background:#101827;color:#f3f7fb;font:16px/1.6 system-ui,sans-serif}main{max-width:76rem;padding:clamp(.75rem,3vw,2rem);margin:auto;overflow-wrap:anywhere}h1,h2,p{margin:.3rem 0 1rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.muted{color:#c5d4e5}.tag{color:#8ee8d1;font-weight:700;letter-spacing:.08em}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem;margin:1rem 0}.card,.panel{background:#1c2a3e;border:1px solid #536a83;border-radius:.8rem;padding:1rem;min-width:0}.metric{display:block;color:#8ee8d1;font-size:1.35rem;font-weight:700}.table-wrap{overflow-x:auto;margin-bottom:1rem}table{width:100%;min-width:48rem;border-collapse:collapse;table-layout:fixed}caption{text-align:left;font-weight:700}th,td{text-align:left;vertical-align:top;padding:.65rem;border-bottom:1px solid #536a83;overflow-wrap:anywhere}th{color:#c5d4e5}.count{display:block}.warn{color:#fbd38d}.literal{white-space:pre-wrap}code{overflow-wrap:anywhere;color:#8ee8d1}.table-wrap:focus-visible{outline:3px solid #8ee8d1;outline-offset:3px}footer{font-size:.9rem;margin-top:1rem}"""
def render(raw):
    dep=Path(__file__).resolve().with_name("pair_quality.py")
    if hashlib.sha256(dep.read_bytes()).hexdigest()!=PIN:raise ValueError("dependency mismatch")
    from pair_quality import evaluate
    d=evaluate(raw);detail=hashlib.sha256(json.dumps(d["pair_receipts"],ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def esc(v):return html.escape(str(v),quote=True).replace("\r","&#13;")
    def field(k,v,tag="span",attrs=""):return '<'+tag+attrs+' data-field="'+esc(k)+'">'+esc("No comparison" if v is None else v)+'</'+tag+'>'
    def counts(i,f,side,keys):
        return "".join('<span class="count">'+esc(k.replace("_"," ").title())+': '+field(f"f-{i}-{side}-{k}",f[side][k],attrs=' class="warn"' if k=="conflict" and f[side][k] else "")+"</span>" for k in keys)
    rows=[]
    for i,f in enumerate(d["fields"]):
        coverage='Both present: '+field(f"f-{i}-both_present",f["both_present"])+'<br>Both nonblank and nonnull: '+field(f"f-{i}-both_nonblank_nonnull",f["both_nonblank_nonnull"])+'<br>Agreement: '+field(f"f-{i}-agreement_fraction",f["agreement_fraction"])
        rows.append('<tr>'+field(f"f-{i}-field",f["field"],"td",' class="literal"')+'<td>'+counts(i,f,"left",CATS)+'</td><td>'+counts(i,f,"right",CATS)+'</td><td>'+counts(i,f,"statuses",STATES)+'</td><td>'+coverage+'</td></tr>')
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Paired quality worksheet</title><style>'+CSS+'</style></head><body><main><p class="tag">SAFFRON · DATA QUALITY</p><h1>Paired record quality worksheet</h1><p class="muted">Compare explicitly paired records without selecting a conflict winner.</p><section class="cards" aria-label="Coverage totals"><div class="card">Supplied pairs'+field("pair_count",d["pair_count"],"strong",' class="metric"')+'</div><div class="card">Union fields'+field("field_count",d["field_count"],"strong",' class="metric"')+'</div></section><section class="panel"><h2>Field coverage and agreement</h2><p>Agreement is the exact fraction among both-present pairs, not an average of field scores. No comparison means zero denominator.</p><div class="table-wrap" role="region" tabindex="0" aria-label="Field quality table"><table><caption>Typed side counts and comparison denominators</caption><thead><tr><th scope="col">Field</th><th scope="col">Left</th><th scope="col">Right</th><th scope="col">Statuses</th><th scope="col">Coverage</th></tr></thead><tbody>'+"".join(rows)+'</tbody></table></div><p>'+field("scope",d["scope"])+'</p></section><footer><p>Input SHA-256: '+field("input_sha256",d["input_sha256"],"code")+'</p><p>Full pair detail SHA-256: '+field("pair_receipts_sha256",detail,"code")+'</p><p class="muted">Pair detail JSON remains authoritative for conflicts. Static report only; browser, printing and accessibility certification not measured.</p></footer></main></body></html>'
def main():
    try:print(render(sys.stdin.buffer.read(262145)))
    except (ValueError,TypeError,UnicodeError,OSError,RecursionError):print("Invalid paired quality report",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

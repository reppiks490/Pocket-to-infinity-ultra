"""Original static report of exact signed additive unit rounding."""
import hashlib,html,sys
from pathlib import Path
PIN="9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a"
CSS="""*{box-sizing:border-box}body{margin:0;background:#101827;color:#f3f7fb;font:16px/1.6 system-ui,sans-serif}main{max-width:76rem;padding:clamp(.75rem,3vw,2rem);margin:auto;overflow-wrap:anywhere}h1,h2,p{margin:.3rem 0 1rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.muted{color:#c5d4e5}.tag{color:#8ee8d1;font-weight:700;letter-spacing:.08em}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem;margin:1rem 0}.card,.panel{background:#1c2a3e;border:1px solid #536a83;border-radius:.8rem;padding:1rem;min-width:0}.metric{display:block;color:#8ee8d1;font-size:1.35rem;font-weight:700;overflow-wrap:anywhere}.table-wrap{overflow-x:auto;margin-bottom:1rem}table{width:100%;min-width:65rem;border-collapse:collapse;table-layout:fixed}caption{text-align:left;font-weight:700;color:#f3f7fb}th,td{text-align:left;vertical-align:top;padding:.65rem;border-bottom:1px solid #536a83;overflow-wrap:anywhere}th{color:#c5d4e5}td.adjusted{color:#fbd38d}code{overflow-wrap:anywhere;color:#8ee8d1}.table-wrap:focus-visible{outline:3px solid #8ee8d1;outline-offset:3px}footer{font-size:.9rem;margin-top:1rem}"""
def render(raw):
    p=Path(__file__).resolve().with_name("unit_round.py")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError("dependency mismatch")
    from unit_round import evaluate
    d=evaluate(raw);r=d["rounding"]
    def esc(v):return html.escape(str(v),quote=True)
    def field(k,v,tag="span",attrs=""):return f'<{tag}{attrs} data-field="{esc(k)}">{esc(v)}</{tag}>'
    cards=[]
    for k,label in (("exact_total","Exact total (fraction)"),("rounded_total","Conserved displayed total"),("independent_total_units","Independent total (scaled units)"),("rounded_total_units","Conserved total (scaled units)")):
        cards.append('<div class="card">'+label+field("summary-"+k,r[k],"strong",' class="metric"')+'</div>')
    headers=["ID","Original value","Input unit","Normalized value","Rounding input","Allocated units","Rounded value","Independent units","Adjustment units","Exact error units"]
    th="".join('<th scope="col">'+esc(h)+'</th>' for h in headers)
    rows=[]
    for i,(a,b) in enumerate(zip(d["normalized_rows"],r["rows"])):
        cells=[field(f"n-{i}-{k}",a[k],"td") for k in ("id","original_value","input_unit","normalized_value")]
        cells += [field(f"r-{i}-{k}",b[k],"td",' class="adjusted"' if k=="adjustment_units" and b[k]!=0 else "") for k in ("input","allocated_units","rounded_value","independent_units","adjustment_units","exact_error_units")]
        rows.append("<tr>"+"".join(cells)+"</tr>")
    foot=""
    for k in ("input_sha256","normalized_input_sha256"):foot+="<p>"+esc(k)+": "+field(k,d[k],"code")+"</p>"
    foot+="<p>Calculation input SHA: "+field("summary-input_sha256",r["input_sha256"],"code")+"</p>"
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Conserved rounding worksheet</title><style>'+CSS+'</style></head><body><main><p class="tag">SAFFRON · EXACT QUANTITIES</p><h1>Conserved rounding worksheet</h1><p class="muted">Dimension: '+field("dimension",d["dimension"])+' · Output unit: '+field("output_unit",d["output_unit"])+' · Decimal places: '+field("summary-scale",r["scale"])+' · Mode: '+field("summary-mode",r["mode"])+'</p><section class="cards" aria-label="Totals">'+"".join(cards)+'</section><section class="panel"><h2>Row reconciliation</h2><p>Independent rounding can drift from the rounded aggregate. Adjustments preserve the aggregate.</p><div class="table-wrap" role="region" tabindex="0" aria-label="Exact row reconciliation"><table><caption>Original and normalized quantities with allocated rounding</caption><thead><tr>'+th+'</tr></thead><tbody>'+"".join(rows)+'</tbody></table></div><p class="muted">'+field("summary-method",r["method"])+'</p><p class="muted">'+field("scope",d["scope"])+'</p></section><footer>'+foot+'<p class="muted">Inert generated HTML. Actual browser layout, print fit and accessibility certification not measured.</p></footer></main></body></html>'
def main():
    try:print(render(sys.stdin.buffer.read(65537)))
    except (ValueError,TypeError,UnicodeError,OSError,RecursionError):print("Invalid rounding report input",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())

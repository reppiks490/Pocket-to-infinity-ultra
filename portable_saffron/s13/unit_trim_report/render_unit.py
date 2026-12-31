"""Original inert offline report for exact unit-normalized weighted trim."""
from pathlib import Path
import hashlib,html,sys
PIN="c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe"
CSS="""*{box-sizing:border-box}body{margin:0;background:#101827;color:#f3f7fb;font:16px/1.6 system-ui,sans-serif}main{max-width:72rem;padding:clamp(.75rem,3vw,2rem);margin:auto;overflow-wrap:anywhere}h1,h2,p{margin:.25rem 0 1rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.muted{color:#c5d4e5}.tag{color:#8ee8d1;font-weight:700;letter-spacing:.08em}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem;margin-bottom:1rem}.card,.panel{background:#1c2a3e;border:1px solid #536a83;border-radius:.8rem;padding:1rem;min-width:0}.metric{display:block;color:#8ee8d1;font-size:1.35rem;font-weight:700;overflow-wrap:anywhere}.table-wrap{overflow-x:auto;margin-bottom:1rem}table{border-collapse:collapse;width:100%;min-width:24rem;table-layout:fixed}caption{text-align:left;font-weight:700;color:#f3f7fb}th,td{text-align:left;padding:.65rem;border-bottom:1px solid #536a83;overflow-wrap:anywhere}th{color:#c5d4e5}code{overflow-wrap:anywhere;color:#8ee8d1}.table-wrap:focus-visible{outline:3px solid #8ee8d1;outline-offset:3px}footer{font-size:.9rem;margin-top:1rem}"""
def render(raw):
    dep=Path(__file__).resolve().with_name("unit_trim.py")
    if hashlib.sha256(dep.read_bytes()).hexdigest()!=PIN:raise ValueError("unit worksheet dependency mismatch")
    from unit_trim import evaluate
    d=evaluate(raw);w=d["worksheet"]
    def esc(v):return html.escape(str(v),quote=True)
    def field(k,v,tag="span",extra=""):return f'<{tag}{extra} data-field="{esc(k)}">{esc(v)}</{tag}>'
    cards="".join('<div class="card">'+label+field(k,w[k],"strong",' class="metric"')+"</div>" for k,label in [("mean","Original mean"),("median","Weighted median"),("trimmed_mean","Trimmed mean"),("winsorized_mean","Winsorized mean")])
    def table(label,headers,keys,rows,prefix):
        h="".join('<th scope="col">'+esc(k)+"</th>" for k in headers)
        cells="".join("<tr>"+"".join(field(f"{prefix}-{i}-{k}",r[k],"td") for k in keys)+"</tr>" for i,r in enumerate(rows))
        return '<div class="table-wrap" role="region" tabindex="0" aria-label="'+esc(label)+'"><table><caption>'+esc(label)+'</caption><thead><tr>'+h+'</tr></thead><tbody>'+cells+'</tbody></table></div>'
    obs=table("Original and normalized observations",["Original value","Original unit","Normalized value","Weight"],["input_value","input_unit","normalized_value","weight"],d["normalized_observations"],"obs")
    bins=table("Normalized value distribution",["Value","Weight","Retained weight"],["value","weight","retained_weight"],w["bins"],"bin")
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mixed-unit weighted worksheet</title><style>'+CSS+'</style></head><body><main><p class="tag">SAFFRON · MIXED-UNIT DATA</p><h1>Mixed-unit weighted worksheet</h1><p class="muted">Dimension: '+field("dimension",d["dimension"])+' · All summary values in '+field("output_unit",d["output_unit"])+'.</p><section class="cards" aria-label="Summary">'+cards+'</section><section class="panel"><h2>Exact normalization and retained mass</h2><p>Total weight '+field("total_weight",w["total_weight"])+' · Retained '+field("retained_weight",w["retained_weight"])+' · Trim per tail '+field("trim_each_tail",w["trim_each_tail"])+'</p>'+obs+bins+'<p class="muted">'+esc(d["limitations"])+' '+esc(w["convention"])+'</p></section><footer><p>Original input SHA-256: '+field("input_sha256",d["input_sha256"],"code")+'</p><p>Normalized input SHA-256: '+field("normalized_input_sha256",d["normalized_input_sha256"],"code")+'</p><p class="muted">Inert generated report, exact supplied values; browser layout, print fit and accessibility certification not independently measured.</p></footer></main></body></html>'
def main():
    try:r=render(sys.stdin.buffer.read(65537))
    except (ValueError,OSError,UnicodeError,RecursionError) as e:print("Invalid input:",e,file=sys.stderr);return 2
    print(r);return 0
if __name__=="__main__":raise SystemExit(main())

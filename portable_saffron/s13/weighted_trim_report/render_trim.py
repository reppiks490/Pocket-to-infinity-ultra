"""Static presentation of the exact weighted-trim worksheet; no executable HTML."""
from pathlib import Path
import hashlib,html,sys
PIN="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
CSS="""*{box-sizing:border-box}body{margin:0;background:#101827;color:#f3f7fb;font:16px/1.6 system-ui,sans-serif}main{max-width:68rem;padding:clamp(.75rem,3vw,2rem);margin:auto;overflow-wrap:anywhere}h1,h2,p{margin:.25rem 0 1rem}h1{font-size:clamp(1.65rem,4vw,2.7rem);line-height:1.2}.muted{color:#c5d4e5}.tag{color:#8ee8d1;font-weight:700;letter-spacing:.08em}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem}.card,.panel{background:#1c2a3e;border:1px solid #536a83;border-radius:.8rem;padding:1rem;min-width:0}.metric{display:block;color:#8ee8d1;font-size:1.4rem;font-weight:700;overflow-wrap:anywhere}.table-wrap{overflow-x:auto;margin-block:1rem}table{border-collapse:collapse;width:100%;min-width:18rem;table-layout:fixed}caption{text-align:left;font-weight:700;color:#f3f7fb}th,td{text-align:left;padding:.65rem;border-bottom:1px solid #536a83;overflow-wrap:anywhere}th{color:#c5d4e5}code{overflow-wrap:anywhere;color:#8ee8d1}footer{margin-top:1rem;font-size:.9rem}.table-wrap:focus-visible{outline:3px solid #8ee8d1;outline-offset:3px}"""
def render(raw):
    f=Path(__file__).resolve().with_name("weighted_trim.py")
    if hashlib.sha256(f.read_bytes()).hexdigest()!=PIN:raise ValueError("pinned worksheet dependency mismatch")
    from weighted_trim import evaluate
    d=evaluate(raw)
    def esc(x):return html.escape(str(x),quote=True)
    def value(k):return f'<span data-field="{esc(k)}">{esc(d[k])}</span>'
    cards="".join(f'<div class="card"><div>{label}</div><strong class="metric" data-field="{k}">{esc(d[k])}</strong></div>' for k,label in [("mean","Original mean"),("median","Weighted median"),("trimmed_mean","Trimmed mean"),("winsorized_mean","Winsorized mean")])
    rows="".join('<tr>'+''.join(f'<td data-field="bin-{i}-{k}">{esc(row[k])}</td>' for k in ("value","weight","retained_weight"))+'</tr>' for i,row in enumerate(d["bins"]))
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Weighted outlier worksheet</title><style>'+CSS+'</style></head><body><main><p class="tag">SAFFRON · EXACT DATA WORKSHEET</p><h1>Weighted outlier worksheet</h1><p class="muted">Compare ordinary measurements before and after explicitly selected tail trimming. This is descriptive arithmetic, not an automatic outlier decision.</p><section aria-label="Summary" class="cards">'+cards+'</section><section class="panel"><h2>Frequency mass</h2><p>Total weight: '+value("total_weight")+' · Retained: '+value("retained_weight")+' · Trim per tail: '+value("trim_each_tail")+' · Zero weight rows: '+value("zero_weight_rows")+'</p><div class="table-wrap" role="region" aria-label="Weighted values" tabindex="0"><table><caption>Original and retained weight by exact value</caption><thead><tr><th scope="col">Value</th><th scope="col">Original weight</th><th scope="col">Retained weight</th></tr></thead><tbody>'+rows+'</tbody></table></div><p class="muted">'+esc(d["convention"])+'</p></section><footer><p>Source input SHA-256: <code data-field="input_sha256">'+esc(d["input_sha256"])+'</code></p><p class="muted">Generated offline from supplied JSON. Exact rational text; source truth, printed fit and browser/device accessibility are not independently verified.</p></footer></main></body></html>'
def main():
    try:html_doc=render(sys.stdin.buffer.read(65537))
    except (ValueError,OSError,UnicodeError,RecursionError) as e:print("Invalid input:",e,file=sys.stderr);return 2
    print(html_doc);return 0
if __name__=="__main__":raise SystemExit(main())

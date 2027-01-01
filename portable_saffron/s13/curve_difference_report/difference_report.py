"""Passive accessible-by-design abstract comparison report; not rendered proof."""
import sys,json
from html import escape
from curve_difference import load
from sparse_difference import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def report(d):
    r=sparse(d);c=r["known_comparison"]
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Common curve comparison</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #8794a6}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact common-curve comparison</h1><p>Supplied abstract coordinates only. Adjacent valid knot pairs; no gap bridging, extrapolation, time or physical interpretation.</p><section><h2>Coverage and area</h2><dl>']
    metrics=[("Overlap",r["declared_overlap_status"]),("Declared common length",r["declared_common_length"]),("Known common length",r["known_compared_length"]),("Uncovered length",r["uncovered_common_length"]),("Complete interval",r["complete_interval"]),("Known signed area",c["signed_area"]),("Known absolute area",c["absolute_area"]),("Known mean absolute difference",c["mean_absolute_difference"]),("Full signed area",r["full_signed_area"]),("Full absolute area",r["full_absolute_area"]),("Full mean absolute difference",r["full_mean_absolute_difference"])]
    for k,v in metrics:out.append(f'<div><dt>{e(k)}</dt><dd class="{"unavailable" if v is None else "known"}">{e(v)}</dd></div>')
    out.append('</dl>')
    if r["point"] is not None:out.append(f'<p>Point only: x = {e(r["point"]["x"])}, left minus right = {e(r["point"]["difference"])}. No interval area.</p>')
    out.append('</section><section><h2>Known comparison intervals</h2><p>Missing intervals are not represented here. Exact fractions are authoritative.</p><table><caption>Supported interval values</caption><thead><tr><th scope="col">Start</th><th scope="col">End</th><th scope="col">Left minus right at start</th><th scope="col">At end</th><th scope="col">Signed area</th><th scope="col">Absolute area</th></tr></thead><tbody>')
    for s in c["segments"]:out.append('<tr>'+''.join(f'<td>{e(s[k])}</td>' for k in ("start","end","difference_start","difference_end","signed_area","absolute_area"))+'</tr>')
    out.append('</tbody></table></section><section><h2>Declared knots</h2><table><caption>Input presence and values</caption><thead><tr><th scope="col">Side</th><th scope="col">x</th><th scope="col">State</th><th scope="col">Raw y (JSON)</th><th scope="col">Exact y</th></tr></thead><tbody>')
    for s in r["input_records"]:out.append('<tr>'+''.join(f'<td>{e(v)}</td>' for v in (s["side"],s["x"],s["state"],json.dumps(s["raw_y"],ensure_ascii=True,allow_nan=False),s["y"]))+'</tr>')
    out.append('</tbody></table></section><p>Standalone static report. Use JSON and CSV for exact data exchange. Not a physical or predictive analysis.</p></main></html>')
    return "\n".join(out)+"\n"
if __name__=="__main__":
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

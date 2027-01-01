"""Passive HTML of exact rounded-label compatibility evidence."""
import html,json,sys
from label_csv import export,read_rows,FIELDS
def esc(v):
    return html.escape("Not available" if v is None else str(v),quote=True)
def table(title,heads,rows):
    return '<section><h2>'+esc(title)+'</h2><div class="scroll" tabindex="0" role="region" aria-label="'+esc(title)+'"><table><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div></section>'
def render(obj):
    rows=read_rows(export(obj)); s={r["id"]:r["detail"] for r in rows if r["kind"]=="summary"}
    records=[r for r in rows if r["kind"]=="record"]
    if s["observed_status"]=="empty":warning="Observed labels conflict. Limiting bounds below diagnose an empty set, not a valid interval."
    elif not s["complete"]:warning="Some labels are unavailable. The observed compatible set does not establish complete compatibility."
    else:warning="All labels are observed. Compatibility is conditional on the same-abstract-original assumption."
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rounded-label compatibility evidence</title><style>


*{box-sizing:border-box}body{margin:0;background:#fff;color:#17263a;font:1rem/1.55 system-ui,sans-serif}main{max-width:76rem;margin:auto;padding:clamp(.75rem,3vw,2rem)}h1,h2{line-height:1.2}p{max-width:68ch}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(12rem,100%),1fr));gap:.75rem}.card{background:#f2f6fa;border:1px solid #506275;border-radius:.5rem;padding:.75rem;overflow-wrap:anywhere}.card strong{display:block;font-size:1.25rem}.warning{border-left:4px solid #8b2938;color:#8b2938;padding:.5rem 1rem}.scroll{overflow:auto;border:1px solid #506275;border-radius:.25rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:.6rem;border-bottom:1px solid #506275;vertical-align:top;overflow-wrap:anywhere;min-width:6rem;max-width:22rem}th{background:#f2f6fa}.scroll:focus-visible{outline:3px solid #164c99;outline-offset:3px}section{margin-block:1.5rem}</style></head><body><main><h1>Rounded-label compatibility evidence</h1><p>Exact mathematical sets of values compatible with declared decimal rounding rules. A singleton is a mathematical set, not proof of an actual original. Missing reports are not zero. No probability, physical measurement or financial interpretation.</p><div class="summary">"""+''.join('<div class="card">'+esc(label)+'<strong>'+esc(s[key])+'</strong></div>' for label,key in [("Declared reports","declared"),("Observed reports","observed"),("Unavailable reports","unavailable"),("Observed set status","observed_status"),("Complete set status","complete_status")])+ '</div><p class="warning">'+esc(warning)+'</p><p>Open endpoints exclude the boundary; closed endpoints include it. Per-report binding flags identify the labels that limit the observed intersection.</p>'+table("Exact limiting bounds and coverage",["Field","Value"],list(s.items()))+table("Original reports and exact preimages",list(FIELDS[1:-1]),[[r[k] for k in FIELDS[1:-1]] for r in records])+'<p>Source: supplied abstract rounded-label records. All conclusions depend on the stated assumption.</p></main></body></html>\n'
if __name__=="__main__":
    try:
        data=sys.stdin.buffer.read(65537)
        if len(data)>65536:raise ValueError("input too large")
        sys.stdout.write(render(json.loads(data)))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("invalid input:",e,file=sys.stderr);sys.exit(2)

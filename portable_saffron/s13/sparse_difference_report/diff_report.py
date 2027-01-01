"""Passive HTML of abstract discrete difference coverage; no extrapolation."""
import html,json,sys
from diff_csv import export,read_rows
def esc(v):
    return html.escape("Not available" if v is None else str(v),quote=True)
def table(title,heads,rows):
    return '<section><h2>'+esc(title)+'</h2><div class="scroll" tabindex="0" role="region" aria-label="'+esc(title)+'"><table><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div></section>'
def render(obj):
    rows=read_rows(export(obj)); s={r["id"]:r["detail"] for r in rows if r["kind"]=="summary"}
    levels=[r for r in rows if r["kind"]=="level"];cells=[r for r in rows if r["kind"]=="cell"]
    warning="Rounding source values first changes some displayed difference results." if any(r["different_display"] is True for r in cells) else "No difference between the two rounding paths in the available windows."
    main="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Abstract forward-difference coverage</title><style>


*{box-sizing:border-box}body{margin:0;background:#fff;color:#17263a;font:1rem/1.55 system-ui,sans-serif}main{max-width:76rem;margin:auto;padding:clamp(.75rem,3vw,2rem)}h1,h2{line-height:1.2}p{max-width:68ch}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(12rem,100%),1fr));gap:.75rem}.card{background:#f2f6fa;border:1px solid #506275;border-radius:.5rem;padding:.75rem;overflow-wrap:anywhere}.card strong{display:block;font-size:1.25rem}.warning{border-left:4px solid #8b2938;color:#8b2938;padding:.5rem 1rem}.scroll{overflow:auto;border:1px solid #506275;border-radius:.25rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:.6rem;border-bottom:1px solid #506275;vertical-align:top;overflow-wrap:anywhere;min-width:6rem;max-width:22rem}th{background:#f2f6fa}.scroll:focus-visible{outline:3px solid #164c99;outline-offset:3px}section{margin-block:1.5rem}</style></head><body><main><h1>Abstract forward-difference coverage</h1><p>Exact rational forward differences only for contiguous observed windows. Not available is not zero. No missing position is skipped, bridged or imputed. No time, derivative, extrapolation or physical interpretation.</p><div class="summary">"""+''.join('<div class="card">'+esc(label)+'<strong>'+esc(s[key])+'</strong></div>' for label,key in [("Declared sources","declared"),("Observed sources","observed"),("Declared windows","total_cells"),("Known windows","known_cells"),("Maximum order","max_order"),("Decimal places","places"),("Rounding mode","mode")])+ '</div><p class="warning">'+esc(warning)+'</p><p>Exact results are authoritative. Round-input-first and round-exact are separate paths; error bound applies to early minus exact.</p>'+table("Source state totals",["State","Count"],[(k.removeprefix("source_"),v) for k,v in s.items() if k.startswith("source_")])+table("Coverage by order",["Order","Declared","Known","Unavailable","Early error bound","Different display count"],[[r[k] for k in ("order","declared","known","unavailable","early_error_bound","different_display_count")] for r in levels])
    for lv in levels:
        j=lv["order"];rs=[r for r in cells if r["order"]==j]
        keys=("start","end","start_id","end_id","exact","rounded_exact","rounded_inputs_first","early_minus_exact","different_display")
        if j==0:keys+=("source_state","raw_json")
        main+=table("Order "+str(j)+" windows",list(keys),[[r[k] for k in keys] for r in rs])
    return main+'<p>Source: supplied ordinary abstract numeric records. Original IDs and positions preserved.</p></main></body></html>\n'
if __name__=="__main__":
    try:
        data=sys.stdin.buffer.read(65537)
        if len(data)>65536:raise ValueError("input too large")
        sys.stdout.write(render(json.loads(data)))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("invalid input:",e,file=sys.stderr);sys.exit(2)

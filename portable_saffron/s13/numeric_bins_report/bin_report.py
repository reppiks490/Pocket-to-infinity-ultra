"""Passive HTML of exact numeric bin ledger; labels never assign observations."""
import html,json,sys
from bin_csv import export,read_rows
def esc(v):
    return html.escape("Not available" if v is None else str(v),quote=True)
def table(title,heads,rows):
    return '<section><h2>'+esc(title)+'</h2><div class="scroll" tabindex="0" role="region" aria-label="'+esc(title)+'"><table><thead><tr>'+''.join('<th scope="col">'+esc(h)+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div></section>'
def render(obj):
    rows=read_rows(export(obj)); s={r["id"]:r["detail"] for r in rows if r["kind"]=="summary"}
    bins=[r for r in rows if r["kind"] in ("bin","outside")]
    records=[r for r in rows if r["kind"]=="record"]
    warning="Rounded endpoint labels collide; only the exact endpoints determine membership." if s["grid_display_collisions"] else "Exact endpoints determine membership; rounded labels are display-only."
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Exact numeric bin coverage</title><style>
*{box-sizing:border-box}body{margin:0;background:#fff;color:#17263a;font:1rem/1.55 system-ui,sans-serif}main{max-width:76rem;margin:auto;padding:clamp(.75rem,3vw,2rem)}h1,h2{line-height:1.2}p{max-width:68ch}.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(12rem,100%),1fr));gap:.75rem}.card{background:#f2f6fa;border:1px solid #506275;border-radius:.5rem;padding:.75rem;overflow-wrap:anywhere}.card strong{display:block;font-size:1.25rem}.warning{border-left:4px solid #8b2938;color:#8b2938;padding:.5rem 1rem}.scroll{overflow:auto;border:1px solid #506275;border-radius:.25rem}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:.6rem;border-bottom:1px solid #506275;vertical-align:top;overflow-wrap:anywhere;min-width:6rem;max-width:22rem}th{background:#f2f6fa}.scroll:focus-visible{outline:3px solid #164c99;outline-offset:3px}section{margin-block:1.5rem}</style></head><body><main><h1>Exact numeric bin coverage</h1><p>Observed values, paired weights and original records are kept separate. Not available is not zero. Weight share uses paired in-range weight only; a zero total has no share. Outside values are retained, not clipped.</p><div class="summary">"""+''.join('<div class="card">'+esc(label)+'<strong>'+esc(s[key])+'</strong></div>' for label,key in [("Declared records","declared"),("Observed values","values_observed"),("Paired observations","paired_observed"),("In-range observations","in_range_count"),("In-range paired mass","in_range_weight"),("All paired mass","paired_weight")])+ '</div><p class="warning">'+esc(warning)+'</p><p>'+esc(s["boundary"])+'</p>'+table("Bins and outside coverage",["Bin / outside","Exact lower","Exact upper","Upper closed","Display lower","Display upper","Count","Paired count","Paired weight","In-range weight share"],[(r["id"],r["lower"],r["upper"],r["upper_closed"],r["display_lower"],r["display_upper"],r["count"],r["paired_count"],r["weight"],r["weight_share"]) for r in bins])+table("Original record coverage",["ID","Value state","Weight state","Raw value JSON","Raw weight JSON","Exact value","Exact weight","Assignment","Paired"],[(r["id"],r["value_state"],r["weight_state"],r["value_raw_json"],r["weight_raw_json"],r["value"],r["weight"],r["assignment"],r["detail"]) for r in records])+'<p>Source: supplied synthetic or ordinary abstract numeric records. No population, physical-unit or prediction interpretation is supplied.</p></main></body></html>\n'
if __name__=="__main__":
    try:
        data=sys.stdin.buffer.read(65537)
        if len(data)>65536:raise ValueError("input too large")
        sys.stdout.write(render(json.loads(data)))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("invalid input:",e,file=sys.stderr);sys.exit(2)

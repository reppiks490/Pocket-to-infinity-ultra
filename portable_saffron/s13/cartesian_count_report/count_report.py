"""Static exact count ledger, no script, external assets or prediction."""
import csv,io,json,sys,hashlib,html
from pathlib import Path
PINS={'count_csv.py':'f150b1e630529b9689193f8d4c81c0f0138e32731fe154ae9a96ce6445ef5b23','geometry.py':'09a5dad7fcac3af95606dd56807db7956230084fecb4d26d2663afc3182bd5e8'}
def render(d):
 for p,h in PINS.items():
  if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
 from count_csv import export
 from geometry import preview
 raw=export(d);rows=list(csv.reader(io.StringIO(raw,newline=''),strict=True));esc=html.escape
 top='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact count ledger</title><style>body{margin:0;background:#f1f5f9;color:#15273c;font:1rem/1.55 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;padding:1rem;margin:1rem 0;border:1px solid #64748b;border-radius:.6rem}svg{width:100%;height:auto;display:block}h1,h2{line-height:1.25}.scroll{overflow:auto;max-width:100%;border:1px solid #64748b}.scroll:focus{outline:3px solid #165e75;outline-offset:2px}table{border-collapse:collapse;width:100%}th,td{padding:.5rem;text-align:left;border:1px solid #64748b;white-space:pre-wrap;overflow-wrap:anywhere;min-width:5rem}th{background:#165e75;color:#fff}caption{text-align:left;font-weight:bold;padding:.5rem}p{overflow-wrap:anywhere}</style><main><h1>Exact Cartesian count ledger</h1><p>Declared abstract count tables only. No prediction, inferred missing counts or real-world independence.</p><section><h2>Ordinal preview</h2>'''
 parts=[top,preview(d),'<p>Equal ordinal spacing; first 64 bins at most. Scale uses the largest displayed count; positive bars have a minimum one-pixel height. Full exact ledger below.</p></section><section><h2 id="ledger">All literal ledger rows</h2><p>Scope complete or known subset; absent, null, blank, invalid and observed zero stay distinct. Raw fields use json: prefix. Scroll table to see all columns.</p><div class="scroll" role="region" aria-labelledby="ledger" tabindex="0"><table><caption>All source and result rows</caption><thead><tr>',''.join('<th scope="col">'+esc(v)+'</th>' for v in rows[0]),'</tr></thead><tbody>']
 for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>')
 parts.append('</tbody></table></div></section></main></html>\n');return ''.join(parts)
if __name__=='__main__':
 try:
  from count_composition import unique,need
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

"""Passive row revision report using exact literal JSON text display."""
import json,sys
from html import escape
from literal_revision import compare,parse,MAX_JSON
from sparse_revision import compare_sparse
from revision_csv import records,FIELDS
def val(x):
    if x is None:return '<span class="na">Unavailable / not applicable</span>'
    return '<code>'+escape(json.dumps(x,ensure_ascii=True,separators=(',',':')))+ '</code>'
def render(d):
    data=records(d);rows=[dict(zip(FIELDS,r)) for r in data]
    if d['kind']=='complete':
        r=compare(d['data']);c=r['counts'];summary=f'Added {c["added"]}; removed {c["removed"]}; modified {c["modified"]}; unchanged {c["unchanged"]}. {r["shared_changed_cells"]} shared changed cells; {r["shared_rank_changed_rows"]} shared-rank changes (not causal moves).'
    else:
        r=compare_sparse(d['data']);c=r['shared_cell_counts'];summary=f'{c["comparable"]} comparable / {r["shared_declared_cells"]} declared shared cells; {c["changed"]} observed changes; {c["unavailable"]} unavailable. Complete comparison: {"available" if r["full_comparison"] is not None else "unavailable"}.'
    heads=('kind','id','status','before_index','after_index','rank_changed','column_name','before_state','after_state','before','after')
    body=''.join('<tr><th scope="row">'+val(x['id'])+'</th>'+''.join('<td>'+val(x[k])+'</td>' for k in heads if k!='id')+'</tr>' for x in rows)
    th='<th scope="col">ID</th>'+''.join('<th scope="col">'+escape(k.replace('_',' ').title())+'</th>' for k in heads if k!='id')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Literal row revision</title><style>body{font:1rem/1.5 system-ui,sans-serif;color:#152539;background:#f4f7fa;margin:0}main{max-width:80rem;margin:auto;padding:1rem;box-sizing:border-box}h1{line-height:1.2;overflow-wrap:anywhere}.summary{background:#e2edf5;border-left:5px solid #254c73;padding:1rem}.scroll{max-width:100%;overflow:auto;background:#fff;border:1px solid #4c6174}table{border-collapse:collapse;width:100%;text-align:left}thead{background:#e2edf5}caption{text-align:left;font-weight:700;padding:.5rem}th,td{padding:.4rem;border-bottom:1px solid #4c6174;vertical-align:top}code{overflow-wrap:anywhere;white-space:pre-wrap}.na{color:#405569}</style><main><h1>Literal row revision</h1><p class="summary">'+summary+'</p><p>Exact JSON text is shown: an empty string is <code>""</code>, and Unicode escapes preserve distinct original sequences. Missing or non-applicable values are labelled, not replaced with empty. No formula execution or application-level evidence.</p><div class="scroll" role="region" aria-label="Revision details" tabindex="0"><table><caption>Literal row and cell evidence</caption><thead><tr>'+th+'</tr></thead><tbody>'+body+'</tbody></table></div></main></html>\n'
if __name__=='__main__':
    try:print(render(parse(sys.stdin.read(MAX_JSON+1))),end='')
    except (ValueError,TypeError,RecursionError,UnicodeError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

"""Passive report from explicit reconciliation inputs."""
import sys,json
from html import escape
from reconcile_csv import records,FIELDS
from budget_reconcile import parse
def fmt(x):return 'Unavailable' if x is None else 'Yes' if x is True else 'No' if x is False else escape(str(x))
def render(d):
    rows=[dict(zip(FIELDS,r)) for r in records(d)]
    s=rows[0];kind=d['kind']
    columns=('part','start','end_exclusive','state','computed_units','claimed_units','delta','relative_exact','relative_display','issues') if kind=='delta' else ('part','start','end_exclusive','state','expected_rows','claimed_rows','computed_units','claimed_units','issues')
    body=''.join('<tr><th scope="row">'+fmt(r['part'])+'</th>'+''.join('<td>'+fmt(r[k])+'</td>' for k in columns[1:])+'</tr>' for r in rows[1:])
    heads=''.join('<th scope="col">'+escape(k.replace('_',' ').title())+'</th>' for k in columns)
    summary=f'Canonical match: {fmt(s["canonical"])}. Covered reported rows: {fmt(s["covered_rows"])}.' 
    if kind=='delta':summary+=f' Known receipt net difference: {fmt(s["delta"])}. A zero net does not prove each part matches.'
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Literal receipt reconciliation</title><style>body{font:1rem/1.55 system-ui,sans-serif;background:#f4f7fa;color:#152539;margin:0}main{max-width:70rem;padding:1rem;box-sizing:border-box;margin:auto}h1{line-height:1.2;overflow-wrap:anywhere}.notice{border-left:5px solid #792f24;background:#fff4ee;padding:1rem}.scroll{overflow:auto;max-width:100%;background:white;border:1px solid #4c6174}table{border-collapse:collapse;width:100%;text-align:left}th,td{padding:.4rem .6rem;border-bottom:1px solid #4c6174}thead{background:#e2edf5}caption{text-align:left;font-weight:700;padding:.5rem}td{overflow-wrap:anywhere}</style><main><h1>Literal receipt reconciliation</h1><p class="notice">'+summary+'</p><p>Numeric receipt checks only: missing and unavailable are never converted to zero. Actual workbook content and Office behavior are not established by this table.</p><div class="scroll" role="region" aria-label="Receipt detail" tabindex="0"><table><caption>Exact declared and observed receipt detail</caption><thead><tr>'+heads+'</tr></thead><tbody>'+body+'</tbody></table></div></main></html>\n'
if __name__=='__main__':
    try:print(render(parse(sys.stdin.read(262145))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

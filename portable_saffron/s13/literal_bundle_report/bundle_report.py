"""Passive HTML report for fixed literal workbook replay receipt schema."""
import json,sys,re
from html import escape
FIELDS={'bytes','columns','data_rows','parts','sha256','source_csv_sha256','units','value_positions_including_repeated_headers'}
def render(d):
    if type(d) is not dict or set(d)!={'cases','scope'} or type(d['cases']) is not dict or not 1<=len(d['cases'])<=16:raise ValueError('schema')
    blocks=[]
    for name,v in sorted(d['cases'].items()):
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,31}',name) or type(v) is not dict or set(v)!=FIELDS:raise ValueError('case schema')
        p,u=v['parts'],v['units']
        nums=[v[k] for k in ('bytes','columns','data_rows','value_positions_including_repeated_headers')]
        if any(type(x) is not int or x<1 for x in nums) or not 1<=v['columns']<=32 or not 1<=v['data_rows']<=512 or type(p) is not list or type(u) is not list or not 1<=len(p)==len(u)<=512:raise ValueError('bounds')
        if any(type(x) is not int or not 1<=x<=127 for x in p) or any(type(x) is not int or not 0<=x<=250000 for x in u) or sum(p)!=v['data_rows'] or (sum(p)+len(p))*v['columns']!=v['value_positions_including_repeated_headers']:raise ValueError('reconciliation')
        if any(type(v[k]) is not str or not re.fullmatch('[0-9a-f]{64}',v[k]) for k in ('sha256','source_csv_sha256')):raise ValueError('digest')
        rows=''.join(f'<tr><th scope="row">{i}</th><td>{a}</td><td>{127-a}</td><td>{b}</td><td>{250000-b}</td></tr>' for i,(a,b) in enumerate(zip(p,u),1))
        blocks.append(f'<section><h2>{escape(name.replace("_"," "))}</h2><p>{v["data_rows"]} data rows × {v["columns"]} columns, {len(p)} parts, {v["bytes"]} archive bytes. {v["value_positions_including_repeated_headers"]} literal values including repeated headers.</p><div class="scroll" role="region" tabindex="0" aria-label="Part budgets"><table><caption>Ordered parts and remaining capacity</caption><thead><tr><th scope="col">Part</th><th scope="col">Rows</th><th scope="col">Row slack</th><th scope="col">UTF-16 units</th><th scope="col">Unit slack</th></tr></thead><tbody>{rows}</tbody></table></div><p>Source CSV SHA-256 <code>{v["source_csv_sha256"]}</code></p><p>Workbook bundle SHA-256 <code>{v["sha256"]}</code></p></section>')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Literal workbook bundle verification</title><style>body{background:#f4f7fa;color:#152539;font:1rem/1.55 system-ui,sans-serif;margin:0}main{max-width:64rem;margin:auto;padding:1rem;box-sizing:border-box}section{background:#fff;border:1px solid #4c6174;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.2;overflow-wrap:anywhere}.scroll{max-width:100%;overflow:auto}table{border-collapse:collapse;width:100%;text-align:right}caption{text-align:left;font-weight:700}th,td{padding:.45rem;border-bottom:1px solid #4c6174}thead{background:#e2edf5}code{overflow-wrap:anywhere}p{overflow-wrap:anywhere} .notice{border-left:.35rem solid #254c73;padding-left:1rem}</style><main><h1>Literal workbook bundle verification</h1><p class="notice">Local ZIP/XML evidence only. Native Office, browser and installed Pocket are not verified. UTF-16 counts include repeated headers. No formula execution.</p>'+''.join(blocks)+'</main></html>\n'
if __name__=='__main__':
    try:
        s=sys.stdin.read(65537)
        if len(s)>65536:raise ValueError('size')
        print(render(json.loads(s)),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

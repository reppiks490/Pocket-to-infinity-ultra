"""Passive, scope-labeled exact category pair report."""
import html,json,sys
from dispersion import load
from sparse_dispersion import sparse
from dispersion_display import METRICS
def fmt(v):
    return html.escape('Unavailable' if v is None else json.dumps(v,ensure_ascii=False) if type(v) in (list,dict,bool) else str(v))
def table(title,fields,rows):
    return '<table><caption>'+fmt(title)+'</caption><thead><tr>'+''.join('<th scope="col">'+fmt(k)+'</th>' for k in fields)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+fmt(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
def render(d):
    r=sparse(d);o=r['observed_subset'];f=r['full_metrics']
    summary=[(k,r[k]) for k in ('declared','observed','coverage','complete','places','mode')]+list(r['counts'].items())
    def v(a,k,g=None):return (a if g is None else a[g])[k] if a else None
    metrics=[(k,v(o,k),v(f,k)) for k in METRICS]
    display=[(k,v(o,k,'display'),v(f,k,'display')) for k in METRICS]
    cf=[(k,v(o,k,'counterfactual_round_first'),v(o,k,'counterfactual_delta'),v(f,k,'counterfactual_round_first'),v(f,k,'counterfactual_delta')) for k in METRICS]
    byid={x['original_index']:x for x in o['rows']} if o else {}
    cs=[(x['index'],x['state'],json.dumps(x['raw'],ensure_ascii=False),x['value'],byid.get(x['index'],{}).get('absolute_from_mean'),byid.get(x['index'],{}).get('absolute_from_median')) for x in r['records']]
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Absolute dispersion evidence</title><style>*{box-sizing:border-box}body{margin:0;padding:1rem;background:#F8FAFC;color:#172033;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto}table{border-collapse:collapse;width:100%;table-layout:fixed;margin:1rem 0;background:#FFFFFF;color:#172033}caption{text-align:left;font-weight:bold;color:#115E59}th,td{text-align:left;vertical-align:top;border:1px solid #475569;padding:.4rem;overflow-wrap:anywhere;white-space:pre-wrap}th{background:#115E59;color:#FFFFFF}@media(max-width:40rem){table{font-size:.875rem}th,td{padding:.2rem}h1{font-size:1.4rem}}</style></head><body><main><h1>Exact absolute dispersion evidence</h1><p>'+fmt(r['scope'])+'</p>'+table('Coverage and states',['Field','Value'],summary)+table('Exact dispersion metrics',['Metric','Observed subset','Full supplied observations'],metrics)+table('Independent rounded display',['Metric','Observed subset','Full supplied observations'],display)+table('Round-first counterfactual and exact delta',['Metric','Observed round-first','Observed delta','Full round-first','Full delta'],cf)+table('Original observations — subset distances',['Index','State','Raw literal','Exact value','Distance from mean','Distance from median'],cs)+'</main></body></html>\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

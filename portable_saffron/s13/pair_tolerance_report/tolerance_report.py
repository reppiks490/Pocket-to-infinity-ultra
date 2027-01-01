"""Passive exact pair tolerance report for supplied ordinary values."""
import sys,json
from html import escape
from pair_tolerance import load
from sparse_tolerance import sparse
def render(d):
    r=sparse(d)
    def cell(v):
        if v is None:return '<span class="unavailable">Unavailable</span>'
        return escape(str(v))
    def table(caption,headers,rows):
        return '<section><h2>'+escape(caption)+'</h2><table><caption>'+escape(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+escape(x)+'</th>' for x in headers)+'</tr></thead><tbody>\n'+'\n'.join('<tr>'+''.join('<td>'+cell(v)+'</td>' for v in x)+'</tr>' for x in rows)+'\n</tbody></table></section>'
    head='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact reference-pair tolerance</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.unavailable{color:#70411b}.known{color:#0d603e}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact reference-pair tolerance</h1><p>Authoritative exact decisions are shown separately from the counterfactual rounded-display comparison. Supplied tolerances remain unchanged. Missing pairs stay unavailable.</p>'
    summary=[(k,r[k]) for k in ('pairs','absolute','relative','places','mode','observed_pairs','coverage','complete','observed_passed','observed_failed','observed_pass_fraction','observed_max_abs_error','observed_display_passed','apparent_false_pass','apparent_false_fail','full_passed','full_failed','full_display_passed','full_max_abs_error')]
    t=[head,table('Coverage and exact decisions',['Field','Value'],summary),table('Observation states',['Field','State','Count'],[(f,k,v) for f in ('reference','candidate') for k,v in r[f+'_counts'].items()])]
    t.append(table('Authoritative exact comparison',['Index','Reference','Candidate','Exact limit','Exact margin','Exact pass'],[(x['index'],x['reference'],x['candidate'],x['limit'],x['margin'],x['within']) for x in r['records']]))
    t.append(table('Counterfactual displayed comparison',['Index','Displayed reference','Displayed candidate','Display limit','Display pass','Decision effect'],[(x['index'],x['display_reference'],x['display_candidate'],x['display_limit'],x['display_within'],x['decision_effect']) for x in r['records']]))
    t.append(table('Literal inputs and states',['Index','Reference present','Reference raw JSON','Reference state','Candidate present','Candidate raw JSON','Candidate state'],[(x['index'],x['ref_present'],json.dumps(x['ref_raw'],ensure_ascii=True,sort_keys=True),x['ref_state'],x['can_present'],json.dumps(x['can_raw'],ensure_ascii=True,sort_keys=True),x['can_state']) for x in r['records']]))
    t.append('<p>'+escape(r['scope'])+'</p></main></html>')
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

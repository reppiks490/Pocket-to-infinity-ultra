"""Sparse count table coverage and complete-only reference/display reconciliation."""
import sys,json
from fractions import Fraction as F
from contingency import load,shape,count
from contingency_display import evaluate
STATES=('absent','null','blank','invalid','observed')
FIELDS=('expected','residual','contribution','display_expected','display_error','display_tie')
def state(c):
    if type(c) is not dict or set(c)-{'value'}:raise ValueError('cell schema')
    if 'value' not in c:return 'absent'
    v=c['value']
    if v is None:return 'null'
    if isinstance(v,str) and not v.strip():return 'blank'
    try:count(v)
    except ValueError:return 'invalid'
    return 'observed'
def margin(idx,values,display_total,display_error):
    obs=[v for v in values if v is not None];n=len(values);k=len(obs)
    return dict(index=idx,declared_cells=n,observed_cells=k,coverage=str(F(k,n)),observed_total=sum(obs),full_total=sum(obs) if k==n else None,display_total=display_total,display_error=display_error)
def sparse(d):
    if type(d) is not dict or set(d)!={'cells','places','mode'} or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    m=d['cells'];n,k=shape(m);counts=dict.fromkeys(STATES,0);a=[];out=[]
    for i,row in enumerate(m):
        vals=[]
        for j,c in enumerate(row):
            s=state(c);counts[s]+=1;v=c.get('value') if s=='observed' else None;vals.append(v)
            out.append(dict(row=i,column=j,present='value' in c,raw=c.get('value'),state=s,count=v,**dict.fromkeys(FIELDS)))
        a.append(vals)
    obs=counts['observed'];complete=obs==n*k;total=sum(v for row in a for v in row if v is not None)
    e=evaluate({'counts':a,'places':d['places'],'mode':d['mode']}) if complete else None
    if e:
        for c,ref in zip(out,e['cells'],strict=True):
            c.update({field:ref[field] for field in FIELDS})
    rm=[margin(i,row,e['display_row_totals'][i] if e else None,e['display_row_errors'][i] if e else None) for i,row in enumerate(a)]
    cm=[margin(j,col,e['display_column_totals'][j] if e else None,e['display_column_errors'][j] if e else None) for j,col in enumerate(zip(*a))]
    return dict(rows=n,columns=k,declared_cells=n*k,observed_cells=obs,coverage=str(F(obs,n*k)),complete=complete,counts=counts,observed_total=total,full_total=total if complete else None,places=d['places'],mode=d['mode'],zero_expected_cells=e['zero_expected_cells'] if e else None,descriptive_chi_square=e['descriptive_chi_square'] if e else None,display_total=e['display_total'] if e else None,display_total_error=e['display_total_error'] if e else None,row_margins=rm,column_margins=cm,cells=out,scope='Abstract supplied nonnegative integer count cells. Separate missingness states, observed sums and complete row/column margins. The product-of-margins reference and displayed comparison require complete whole table and positive total; no imputation, inference, p-values, personal ranking, physical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

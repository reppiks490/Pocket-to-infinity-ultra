"""Exact change proportions with named denominators and display-only rounding."""
from fractions import Fraction
import sys,json
from literal_revision import compare,parse,MAX_JSON
def ratio(n,d,p,m):
    if not d:return dict(numerator=n,denominator=d,exact_fraction=None,percent=None,display=None,rounded_zero=None,actual_zero=None)
    f=Fraction(n,d);v=f*100;scale=10**p;q,r=divmod(v.numerator*scale,v.denominator)
    if 2*r>v.denominator or (2*r==v.denominator and (m=='half-up' or q%2)):q+=1
    return dict(numerator=n,denominator=d,exact_fraction=str(f),percent=str(v),display=f'{q//scale}.{q%scale:0{p}d}' if p else str(q),rounded_zero=q==0,actual_zero=n==0)
def report(d):
    if type(d) is not dict or set(d)!={'comparison','places','mode'}:raise ValueError('schema')
    p,m=d['places'],d['mode']
    if type(p) is not int or not 0<=p<=40 or m not in ('half-even','half-up'):raise ValueError('display')
    a=compare(d['comparison']);c=a['counts'];n=len(a['before_order']);t=len(a['after_order']);s=c['modified']+c['unchanged'];w=len(a['header'])
    values={'retained_original_rows':(s,n),'added_target_rows':(c['added'],t),'removed_original_rows':(c['removed'],n),'shared_identity_union':(s,n+t-s),'modified_shared_rows':(c['modified'],s),'changed_shared_cells':(a['shared_changed_cells'],s*w),'shared_rank_changed_rows':(a['shared_rank_changed_rows'],s)}
    return dict(revision=a,places=p,mode=m,ratios={k:ratio(x,y,p,m) for k,(x,y) in values.items()},scope='Exact denominators by identity or shared literal cells, not equivalent measures. Undefined on zero denominator. Rounded display is never an edit or equivalence decision.')
if __name__=='__main__':
    try:print(json.dumps(report(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

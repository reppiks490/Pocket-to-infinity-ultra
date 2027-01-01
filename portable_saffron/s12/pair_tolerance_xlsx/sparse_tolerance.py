"""Sparse supplied pair tolerance quality; no imputation or incomplete classification."""
import sys,json
from fractions import Fraction
from pair_tolerance import load,parse,tolerances
from tolerance_display import evaluate
STATES=('absent','null','blank','invalid','observed')
FIELDS=('reference','candidate','signed_error','abs_error','relative_error','absolute_limit','relative_limit','limit','margin','within','absolute_pass','relative_pass','governing','display_reference','display_candidate','display_limit','display_abs_error','display_margin','display_within','decision_effect')
def state(row,key):
    if key not in row:return 'absent'
    v=row[key]
    if v is None:return 'null'
    if isinstance(v,str) and not v.strip():return 'blank'
    try:parse(v)
    except ValueError:return 'invalid'
    return 'observed'
def sparse(d):
    if type(d) is not dict or set(d)!={'pairs','absolute','relative','places','mode'} or type(d['pairs']) is not list or not 1<=len(d['pairs'])<=128 or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    a,r=tolerances(d);rc=dict.fromkeys(STATES,0);cc=dict.fromkeys(STATES,0);out=[];known=[]
    for i,p in enumerate(d['pairs']):
        if type(p) is not dict or set(p)-{'reference','candidate'}:raise ValueError('pair schema')
        rs,cs=state(p,'reference'),state(p,'candidate');rc[rs]+=1;cc[cs]+=1;x=dict.fromkeys(FIELDS)
        if rs==cs=='observed':
            x=evaluate(dict(d,pairs=[p]))['records'][0];x.pop('index');known.append(x)
        out.append(dict(index=i,ref_present='reference' in p,ref_raw=p.get('reference'),ref_state=rs,can_present='candidate' in p,can_raw=p.get('candidate'),can_state=cs,**x))
    n=len(out);obs=len(known);complete=obs==n;passed=sum(x['within'] for x in known);dp=sum(x['display_within'] for x in known);fp=sum(x['decision_effect']=='apparent_false_pass' for x in known);ff=sum(x['decision_effect']=='apparent_false_fail' for x in known);m=str(max(Fraction(x['abs_error']) for x in known)) if known else None
    return dict(pairs=n,absolute=str(a),relative=str(r),places=d['places'],mode=d['mode'],reference_counts=rc,candidate_counts=cc,observed_pairs=obs,coverage=str(Fraction(obs,n)),complete=complete,observed_passed=passed,observed_failed=obs-passed,observed_pass_fraction=str(Fraction(passed,obs)) if obs else None,observed_max_abs_error=m,observed_display_passed=dp,apparent_false_pass=fp,apparent_false_fail=ff,full_passed=passed if complete else None,full_failed=obs-passed if complete else None,full_display_passed=dp if complete else None,full_max_abs_error=m if complete else None,records=out,scope='Exact supplied abstract pair decisions only where both fields observed; counterfactual display comparison does not change exact decision. No imputation, full totals unavailable when incomplete. No inferred tolerance, safety-critical, physical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

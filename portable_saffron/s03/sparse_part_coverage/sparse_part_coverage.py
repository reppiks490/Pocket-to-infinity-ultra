"""Explicit canonical part slot observations; never impute missing receipts."""
import json,sys
from fractions import Fraction
from row_budget import plan
from budget_reconcile import parse,project,reconcile,FIELDS
def coverage(d):
    if type(d) is not dict or set(d)!={'budget','slots'}:raise ValueError('schema')
    a=plan(d['budget']);slots=d['slots'];expected=[project(p) for p in a['parts']]
    if type(slots) is not list or len(slots)!=len(expected):raise ValueError('canonical slots required')
    states={k:0 for k in ('absent','null','blank','invalid','matched','mismatch')}
    details=[];matching_rows=matching_units=0;seen=[]
    for p,s in zip(expected,slots):
        if type(s) is not dict or not set(s)<={'receipt'}:raise ValueError('slot schema')
        v=s.get('receipt');differences=None
        if 'receipt' not in s:state='absent'
        elif v is None:state='null'
        elif type(v) is str and not v.strip():state='blank'
        elif type(v) is not dict or set(v)!=FIELDS or any(type(x) is not int or not 0<=x<=100000000 for x in v.values()):state='invalid'
        else:
            differences=sorted(k for k in FIELDS if p[k]!=v[k])
            state='mismatch' if differences else 'matched';seen.append(v)
        states[state]+=1
        if state=='matched':matching_rows+=p['data_rows'];matching_units+=p['literal_units']
        details.append(dict(part=p['part'],start=p['start'],end_exclusive=p['end_exclusive'],expected_rows=p['data_rows'],expected_units=p['literal_units'],state=state,different_fields=differences,observed=v if state in ('matched','mismatch') else None))
    complete=states['matched']==len(expected)
    return dict(expected_parts=len(expected),declared_rows=a['declared_rows'],states=states,details=details,matched_rows=matching_rows,matched_literal_units=matching_units,matched_row_fraction=str(Fraction(matching_rows,a['declared_rows'])),full_canonical_match=complete,full_reconciliation=reconcile(dict(budget=d['budget'],observed_parts=seen)) if complete else None,scope='Canonical ordered slots only. Matched rows are numeric receipt matches, not actual content. Missing, invalid or mismatched slots do not count. No imputation or full qualification.')
if __name__=='__main__':
    try:print(json.dumps(coverage(parse(sys.stdin.read(262145))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

"""Counterfactual rounded representation versus authoritative exact tolerance decisions."""
import json,sys
from fractions import Fraction
from pair_tolerance import evaluate as exact,compare,load,parse
from decimal_display import rounded
def evaluate(d):
    if type(d) is not dict or set(d)!={'pairs','absolute','relative','places','mode'} or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    e=exact({k:d[k] for k in ('pairs','absolute','relative')});out=[];a,r=parse(d['absolute']),parse(d['relative'])
    for x,p in zip(e['records'],d['pairs']):
        ref=rounded(parse(p['reference']),d['places'],d['mode']);can=rounded(parse(p['candidate']),d['places'],d['mode'])
        y=compare(Fraction(ref['display_exact']),Fraction(can['display_exact']),a,r)
        s='unchanged' if x['within']==y['within'] else 'apparent_false_pass' if y['within'] else 'apparent_false_fail'
        out.append(dict(x,display_reference=ref['display'],display_candidate=can['display'],display_limit=y['limit'],display_abs_error=y['abs_error'],display_margin=y['margin'],display_within=y['within'],decision_effect=s))
    same=sum(x['decision_effect']=='unchanged' for x in out)
    return dict(count=e['count'],absolute=e['absolute'],relative=e['relative'],places=d['places'],mode=d['mode'],exact_passed=e['passed'],exact_failed=e['failed'],display_passed=sum(x['display_within'] for x in out),unchanged_decisions=same,apparent_false_pass=sum(x['decision_effect']=='apparent_false_pass' for x in out),apparent_false_fail=sum(x['decision_effect']=='apparent_false_fail' for x in out),records=out,scope='Exact pair decisions authoritative. Counterfactual comparison using independently rounded reference/candidate text and unchanged exact tolerances illustrates representation effects only. Not a tolerance recommendation or inferred precision; no safety-critical, physical or financial use.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)

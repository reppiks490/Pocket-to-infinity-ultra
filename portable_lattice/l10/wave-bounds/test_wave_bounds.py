from fractions import Fraction
import itertools
import json
import pathlib
import random
import subprocess
import sys
import unittest
from unittest.mock import patch
from portable_lattice.l10.bounds import eligibility_bounds
from wave_bounds import audit

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def r(id,e,inv,s):
    return dict(id=id,eligibility=e,invited=inv,response_status=s,**({'exclusion_reason':'x'} if s=='excluded' else {}))
def q(a,b,roster=('a','b','c')):
    return dict(roster_ids=list(roster),waves=[dict(wave_id='first',records=a),dict(wave_id='second',records=b)])
def frac(d):return Fraction(d['numerator'],d['denominator'])
METRICS=eligibility_bounds.METRICS

class Tests(unittest.TestCase):
    def test_missing_roster_not_imputed(self):
        p=q([r('a','eligible',True,'complete')],[r('a','eligible',True,'none')])
        result=audit(**p)
        self.assertEqual(result['waves'][0]['unreported_roster_ids'],['b','c'])
        self.assertEqual(result['waves'][0]['bounds']['total_records'],1)
        m=result['adjacent_differences'][0]['metrics']['eligible_complete']
        self.assertEqual(m['classification'],'guaranteed_less')
        self.assertEqual(frac(m['minimum_delta']),-1)
        self.assertFalse(result['adjacent_differences'][0]['both_roster_fully_reported'])

    def test_zero_denominator(self):
        p=q([r('a','unknown',True,'complete')],[r('a','eligible',True,'complete')])
        d=audit(**p)['adjacent_differences'][0]['metrics']['eligible_complete']
        self.assertEqual(d['classification'],'exact_equal')
        self.assertTrue(d['undefined_assignment_possible'])
        self.assertTrue(d['conditional_on_both_positive_denominators'])
        p=q([],[r('a','eligible',True,'complete')])
        d=audit(**p)['adjacent_differences'][0]['metrics']['eligible_complete']
        self.assertEqual(d['classification'],'unavailable')
        self.assertIsNone(d['minimum_delta'])

    def test_touch_and_overlap(self):
        p=q([r('a','eligible',True,'none'),r('b','unknown',True,'complete')],
            [r('a','eligible',True,'complete'),r('b','eligible',True,'none')])
        d=audit(**p)['adjacent_differences'][0]['metrics']['eligible_complete']
        self.assertEqual(d['classification'],'overlap_or_touch')
        self.assertEqual(frac(d['minimum_delta']),0)
        self.assertEqual(frac(d['maximum_delta']),Fraction(1,2))

    def test_brute_independent_assignments(self):
        rng=random.Random(20261231)
        def values(rows,inv,statuses):
            unknown=[x for x in rows if x['eligibility']=='unknown']
            possibilities=[];undef=False
            for flags in itertools.product((False,True),repeat=len(unknown)):
                eligible=[x for x in rows if x['eligibility']=='eligible']+[x for x,f in zip(unknown,flags) if f]
                denom=[x for x in eligible if not inv or x['invited']]
                if denom:possibilities.append(Fraction(sum(x['invited'] and x['response_status'] in statuses for x in denom),len(denom)))
                else:undef=True
            return possibilities,undef
        for i in range(100):
            roster=[str(k) for k in range(5)];waves=[]
            for _ in range(2):
                rows=[]
                for id in roster:
                    if rng.randrange(3)==0:continue
                    inv=rng.choice((True,False));status=rng.choice(('none','partial','complete','excluded')) if inv else 'none'
                    rows.append(r(id,rng.choice(('eligible','ineligible','unknown')),inv,status))
                waves.append(rows)
            result=audit(**q(*waves,roster=roster))['adjacent_differences'][0]['metrics']
            for name,(inv,statuses) in METRICS.items():
                a,au=values(waves[0],inv,statuses);b,bu=values(waves[1],inv,statuses)
                m=result[name];self.assertEqual(m['undefined_assignment_possible'],au or bu)
                if a and b:
                    delta=[y-x for x in a for y in b]
                    self.assertEqual(frac(m['minimum_delta']),min(delta));self.assertEqual(frac(m['maximum_delta']),max(delta))
                else:self.assertIsNone(m['minimum_delta'])

    def test_pinned_calls_and_order(self):
        p=q([r('a','eligible',True,'complete')],[r('b','eligible',True,'none')])
        with patch.object(eligibility_bounds,'bounds',wraps=eligibility_bounds.bounds) as call:
            out=audit(**p)
        self.assertEqual(call.call_count,2)
        p['roster_ids'].reverse()
        self.assertEqual(audit(**p),out)
        p['waves'].reverse()
        self.assertEqual(audit(**p)['adjacent_differences'][0]['metrics']['eligible_complete']['classification'],'guaranteed_greater')

    def test_witness_and_maximum(self):
        p=q([r('a','eligible',True,'none')],[r('a','eligible',True,'complete')])
        d=audit(**p)['adjacent_differences'][0]['metrics']['eligible_complete']
        self.assertEqual(d['classification'],'guaranteed_greater')
        for name,endpoint in [('minimum_witness','minimum_delta'),('maximum_witness','maximum_delta')]:
            w=d[name]
            self.assertEqual(frac(w['after']['fraction'])-frac(w['before']['fraction']),frac(d[endpoint]))
        roster=[str(i) for i in range(5000)]
        rows=[r(id,'eligible',False,'none') for id in roster]
        result=audit(**q(rows,rows,roster))
        self.assertTrue(result['waves'][0]['roster_fully_reported'])
        self.assertEqual(result['waves'][1]['reported_roster_count'],5000)
        self.assertEqual(result['adjacent_differences'][0]['metrics']['eligible_complete']['classification'],'exact_equal')

    def test_invalid(self):
        for p in (q([r('outside','eligible',True,'none')],[]),q([r('a','eligible',True,'none')]*2,[]),
                  q([],[],roster=('a','a')),q([r('a','eligible',False,'complete')],[]),
                  dict(roster_ids=['a'],waves=[dict(wave_id='x',records=[])]*2),
                  dict(roster_ids=[],waves=[])):
            with self.assertRaises(ValueError):audit(**p)

    def cli(self,b):return subprocess.run([sys.executable,'-B',str(HERE/'wave_bounds.py')],cwd=ROOT,input=b,capture_output=True)
    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))
    def test_bad_cli(self):
        for b in (b'{}',b'{"waves":[],"waves":[]}',b'{"x":1}',b'\xff',b' '*1048577):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()

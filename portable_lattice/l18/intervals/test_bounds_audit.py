from fractions import Fraction
import itertools
import json
import pathlib
import random
import subprocess
import sys
import unittest
from unittest.mock import patch
from portable_lattice.l18 import reconcile
from portable_lattice.l18.intervals.bounds_audit import audit
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def row(s,lo,hi,rev='r',unit='mm',measurement='x'):
    return dict(measurement_id=measurement,window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:01:00Z',
                unit=unit,source_id=s,revision_id=rev,lower=lo,upper=hi)
class Tests(unittest.TestCase):
    def test_common_and_witnesses(self):
        x=audit([row('A','0','2'),row('B','1','3'),row('C','1.00','2.0')])['groups'][0]
        self.assertTrue(x['qualified'])
        self.assertEqual(x['intersection'],{'lower':'1','upper':'2'})
        self.assertEqual(x['max_lower_sources'],['B','C'])
        self.assertEqual(x['min_upper_sources'],['A','C'])
        self.assertEqual(x['pair_counts'],dict(total=3,overlap=3,touching=0,disjoint=0))

    def test_disjoint_and_touching(self):
        x=audit([row('A','0','1'),row('B','1','2'),row('C','3','4')])['groups'][0]
        self.assertIsNone(x['intersection'])
        self.assertEqual(x['gap'],'2')
        self.assertEqual(x['pair_counts'],dict(total=3,overlap=0,touching=1,disjoint=2))
        x=audit([row('A','0','1'),row('B','1','2')])['groups'][0]
        self.assertEqual(x['intersection'],dict(lower='1',upper='1'))
        self.assertEqual(x['gap'],'0')

    def test_duplicate_semantics_and_ambiguity(self):
        r=audit([row('A','0.10','1.0'),row('A','0.1','1'),row('B','0','2')])
        self.assertTrue(r['groups'][0]['qualified'])
        self.assertEqual(r['counts']['duplicate_extra_rows'],1)
        r=audit([row('A','0.1','1'),row('A','0.10','1.0','r2'),row('B','0','2')])
        self.assertFalse(r['groups'][0]['qualified'])
        self.assertEqual(r['groups'][0]['ambiguous_sources'],['A'])
        self.assertIsNone(r['groups'][0]['pair_counts'])

    def test_conflicts_across_context(self):
        x=audit([row('A','0','1'),row('A','0','1',unit='cm'),row('B','0','2'),row('C','0','2',unit='cm')])
        self.assertTrue(all(not g['qualified'] for g in x['groups']))
        self.assertEqual(len(x['conflicting_revisions']),1)

    def test_conflict_lower_upper(self):
        x=audit([row('A','0','2'),row('A','1','2'),row('B','0','3')])
        self.assertFalse(x['groups'][0]['qualified'])
        self.assertEqual(len(x['conflicting_revisions']),1)

    def test_oracle(self):
        rng=random.Random(20261231)
        for _ in range(100):
            vals=[]
            for i in range(rng.randrange(2,12)):
                a=rng.randrange(-20,20);b=rng.randrange(a,21)
                vals.append((Fraction(a,10),Fraction(b,10)))
            rows=[row(str(i),str(float(a)),str(float(b))) for i,(a,b) in enumerate(vals)]
            result=audit(rows)['groups'][0]
            counts=dict(total=0,overlap=0,touching=0,disjoint=0)
            for (a,b),(c,d) in itertools.combinations(vals,2):
                l=max(a,c);h=min(b,d);counts['total']+=1
                counts['overlap' if l<h else 'touching' if l==h else 'disjoint']+=1
            self.assertEqual(result['pair_counts'],counts)
            lo=max(v[0] for v in vals);hi=min(v[1] for v in vals)
            self.assertEqual(Fraction(result['gap']),max(Fraction(0),lo-hi))

    def test_permutation_and_big(self):
        n='9'*32+'.'+'9'*32
        rows=[row('A','-'+n,'-'+n),row('B',n,n)]
        r=audit(rows)
        self.assertEqual(Fraction(r['groups'][0]['gap']),2*Fraction(n))
        self.assertEqual(audit(list(reversed(rows))),r)

    def test_actual_endpoint_audits(self):
        rows=[row('A','0','2'),row('B','1','3')]
        original=reconcile.audit
        with patch.object(reconcile,'audit',wraps=original) as call:
            result=audit(rows)
        self.assertEqual(call.call_count,2)
        self.assertTrue(all(c.args[0]['tolerance']=='0' for c in call.call_args_list))
        self.assertEqual(result['groups'][0]['max_lower'],'1')
        self.assertEqual(result['groups'][0]['min_upper'],'2')

    def test_maximum_pair_count(self):
        r=audit([row(str(i),'0','1') for i in range(2000)])
        self.assertEqual(r['groups'][0]['pair_counts'],dict(total=1999000,overlap=1999000,touching=0,disjoint=0))

    def test_invalid(self):
        for rows in ([row('A','2','1')],[row('A',1,'2')],[row('A','NaN','2')],[row('A','1e0','2')],
                     [row('A','0','2')]*2001,[dict(row('A','0','2'),extra=1)],
                     [dict(row('A','0','2'),window_end='2026-01-01T00:00:00Z')]):
            with self.assertRaises(ValueError):audit(rows)

    def cli(self,b):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l18.intervals.bounds_audit'],cwd=ROOT,input=b,capture_output=True)
    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))
    def test_bad_cli(self):
        for b in (b'{}',b'{"claims":[],"claims":[]}',b'{"claims":[{"lower":1}]}',b'\xff',b' '*2097153):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()

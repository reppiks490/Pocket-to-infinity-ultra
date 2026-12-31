import itertools
import json
import pathlib
import random
import subprocess
import sys
import unittest
from bitemporal import retrieve

JAN = '2026-01-01T00:00:00Z'
FEB = '2026-02-01T00:00:00Z'
MAR = '2026-03-01T00:00:00Z'
APR = '2026-04-01T00:00:00Z'
ROOT = pathlib.Path(__file__).resolve().parent


def rev(key='a', ident='r1', effective=JAN, recorded=JAN, value=1):
    return {'entity_id':key,'revision_id':ident,'effective_at':effective,
            'recorded_at':recorded,'payload':{'value':value}}


class RetrievalTests(unittest.TestCase):
    def test_axes_and_counts(self):
        rows = [rev(),rev(ident='r2',recorded=FEB),rev(ident='r3',effective=FEB,recorded=MAR),
                rev(ident='r4',effective=APR,recorded=FEB),rev(ident='r5',effective=APR,recorded=APR),
                rev('b','r6')]
        result = retrieve(rows,FEB,FEB)
        self.assertEqual(result['selected'],[rows[1],rows[5]])
        self.assertEqual(result['counts'],dict(input=6,selected=2,rejected=0,excluded=3,
            excluded_effective=1,excluded_recorded=1,excluded_both=1,superseded=1))

    def test_effective_priority_and_recorded_tiebreak(self):
        rows=[rev(recorded=MAR),rev(ident='r2',effective=FEB),rev(ident='r3',effective=FEB,recorded=FEB)]
        self.assertEqual(retrieve(rows,FEB,MAR)['selected'],[rows[2]])

    def test_strict_permutation_invariance(self):
        rows=[rev(),rev('b','r2'),rev(ident='r3',recorded=FEB),rev(ident='r4',effective=MAR)]
        baseline=retrieve(rows,FEB,FEB)
        for p in itertools.permutations(rows):
            self.assertEqual(retrieve(list(p),FEB,FEB),baseline)

    def test_exhaustive_cutoffs_against_independent_oracle(self):
        rng=random.Random(20261231)
        times=[JAN,FEB,MAR,APR]
        table=[]
        for i,(entity,eff,seen) in enumerate(itertools.product(('a','b','c'),times,times)):
            if rng.randrange(3):
                table.append(rev(entity,'sample-'+str(i),eff,seen,i))
        for cutoff,knowledge in itertools.product(times,repeat=2):
            rng.shuffle(table)
            actual=retrieve(table,cutoff,knowledge)
            expected=[]
            for entity in ('a','b','c'):
                candidates=[r for r in table if r['entity_id']==entity
                            and r['effective_at']<=cutoff and r['recorded_at']<=knowledge]
                for effective in reversed(times):
                    revisions=[r for r in candidates if r['effective_at']==effective]
                    if revisions:
                        expected.append(sorted(revisions,key=lambda r:r['recorded_at'])[-1])
                        break
            self.assertEqual(actual['selected'],expected)
            c=actual['counts']
            self.assertEqual(c['input'],c['selected']+c['superseded']+c['excluded'])
            self.assertEqual(c['excluded'],c['excluded_effective']+c['excluded_recorded']+c['excluded_both'])

    def test_later_knowledge_cannot_change_historical_selection(self):
        rows=[rev(),rev('b','r2',effective=FEB,recorded=FEB)]
        late=[rev(ident='correction',recorded=MAR,value=90),rev('c','new',effective=JAN,recorded=APR)]
        baseline=retrieve(rows,FEB,FEB)
        self.assertEqual(retrieve(rows+late,FEB,FEB)['selected'],baseline['selected'])
        self.assertNotEqual(retrieve(rows+late,FEB,APR)['selected'],baseline['selected'])

    def test_empty_before_first(self):
        self.assertEqual(retrieve([rev(effective=FEB)],JAN,JAN)['selected'],[])
        self.assertEqual(retrieve([],JAN,JAN)['counts']['input'],0)

    def test_duplicate_and_ambiguous(self):
        for rows in ([rev(),rev()], [rev(),rev('b','r1')], [rev(),rev(ident='r2',value=2)],
                     [rev(),rev(ident='r2')], [rev(effective=APR),rev(ident='r2',effective=APR)]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                retrieve(rows,FEB,FEB)

    def test_payload_scalar_and_copy(self):
        row=rev(value=True)
        row['payload'].update(s='synthetic', none=None, integer=2, ratio=.125)
        r=retrieve([row],JAN,JAN)
        self.assertEqual(r['selected'][0],row)
        r['selected'][0]['payload']['value']=False
        self.assertIs(row['payload']['value'],True)
        for bad in ([],{},float('nan'),float('inf'),2**53,'\ud800','x'*4097):
            with self.subTest(value=repr(bad)),self.assertRaises(ValueError):
                retrieve([rev(value=bad)],JAN,JAN)

    def test_unexpected_shape_and_bounds(self):
        for bad in (None, (), [0], [dict(rev(),extra='x')], [rev(key=' ')],
                    [rev(ident='x'*257)], [dict(rev(),payload={str(i):i for i in range(65)})],
                    [rev()]*10001):
            with self.subTest(bad=type(bad).__name__),self.assertRaises(ValueError):
                retrieve(bad,FEB,FEB)

    def test_strict_timestamp(self):
        for bad in ('2026-01-01t00:00:00z','2026-01-01T00:00:00+00:00',
                    '2026-01-01T00:00:00.000Z','2026-02-30T00:00:00Z',
                    '2026-01-01T00:00:60Z','2026-01-01T24:00:00Z','0000-01-01T00:00:00Z',0):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                retrieve([],bad,FEB)
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                retrieve([rev(recorded=bad)],FEB,FEB)


class CliTests(unittest.TestCase):
    def cli(self, data):
        return subprocess.run([sys.executable,str(ROOT/'bitemporal.py')],input=data,capture_output=True,check=False)

    def test_cli_with_exact_example_bytes(self):
        p=self.cli((ROOT/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr),(0,b''))
        self.assertEqual(p.stdout,(ROOT/'example.expected.json').read_bytes())

    def test_cli_rejects_malformed(self):
        for bad in (b'',b'[]',b'{"known_at":0,"known_at":1}', b'{"value":NaN}',
                    b'{"value":1e400}',b'\xff',b'['*1001,b' '*4194305,
                    json.dumps(dict(revisions=[],effective_at=JAN,known_at=JAN,extra=0)).encode(),
                    json.dumps(dict(revisions=[rev(),rev(ident='r2',value=2)],effective_at=JAN,known_at=JAN)).encode(),
                    ('{"revisions":[{"entity_id":"private-marker","entity_id":"replacement","revision_id":"r1"}],'
                     '"known_at":"'+JAN+'","effective_at":"'+JAN+'"}').encode()):
            with self.subTest(data=bad[:40]):
                p=self.cli(bad)
                self.assertEqual((p.returncode,p.stdout),(2,b''))
                self.assertNotIn(b'private-marker',p.stderr)
                self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')


if __name__=='__main__':
    unittest.main()

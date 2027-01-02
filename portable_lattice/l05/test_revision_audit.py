import itertools
import hashlib
import json
import pathlib
import random
import subprocess
import sys
import unittest
from revision_audit import audit

HERE=pathlib.Path(__file__).resolve().parent
A,B,C=[hashlib.sha256(c.encode()).hexdigest() for c in 'ABC']

def e(seq, digest=A, ident=None, entity='sample'):
    return dict(entity_id=entity, sequence=seq, revision_id=ident or 'r'+str(seq), payload_sha256=digest)

class AuditTests(unittest.TestCase):
    def test_duplicates_repeats_and_reversion(self):
        rows=[e(1),e(1),e(2),e(3,B),e(4),e(5)]
        r=audit(rows)
        self.assertEqual(r['counts']['identical_duplicates'],1)
        x=r['entities'][0]
        self.assertEqual(x['missing_ranges'],[])
        self.assertEqual(x['repeated_digest_sequences'],[2,5])
        self.assertEqual(x['reversions'],[dict(sequence=4,prior_sequence=2,payload_sha256=A)])
        self.assertEqual(x['conflicted_sequences'],[])

    def test_gap_does_not_bridge(self):
        rows=[e(1),e(2,B),e(4),e(5),e(7,B),e(8,C),e(9,B)]
        x=audit(rows)['entities'][0]
        self.assertEqual(x['missing_ranges'],[[3,3],[6,6]])
        self.assertEqual(x['repeated_digest_sequences'],[5])
        self.assertEqual(x['reversions'],[dict(sequence=9,prior_sequence=7,payload_sha256=B)])

    def test_conflict_does_not_bridge(self):
        rows=[e(1),e(2,B),e(2,C,'different'),e(3),e(4)]
        x=audit(rows)['entities'][0]
        self.assertEqual(x['conflicted_sequences'],[2])
        self.assertEqual(x['repeated_digest_sequences'],[4])
        self.assertEqual(x['reversions'],[])
        self.assertEqual(x['missing_ranges'],[])

    def test_revision_id_conflict_global(self):
        rows=[e(1),e(1,B,'r1','other'),e(2,B),e(3)]
        r=audit(rows)
        self.assertEqual(r['revision_id_conflicts'][0]['revision_id'],'r1')
        self.assertEqual([x['conflicted_sequences'] for x in r['entities']],[[1],[1]])
        self.assertEqual(r['entities'][1]['reversions'],[])

    def test_permutations(self):
        rows=[e(1),e(2,B),e(2,B),e(3),e(3,C,'x')]
        expected=audit(rows)
        for p in itertools.permutations(rows):
            self.assertEqual(audit(list(p)),expected)

    def test_boundaries_compact(self):
        n=2**53-1
        r=audit([e(n)], [dict(entity_id='sample',start=1,end=n),dict(entity_id='empty',start=5,end=6)])
        self.assertEqual(r['entities'][0]['missing_ranges'],[[5,6]])
        self.assertEqual(r['entities'][1]['missing_ranges'],[[1,n-1]])
        self.assertEqual(audit([])['entities'],[])

    def test_randomized_gap_oracle(self):
        rng=random.Random(20261231)
        for _ in range(100):
            selected=[n for n in range(1,31) if rng.randrange(3)]
            rows=[e(n) for n in selected]
            rng.shuffle(rows)
            x=audit(rows,[dict(entity_id='sample',start=1,end=30)])['entities'][0]
            expanded=[n for a,b in x['missing_ranges'] for n in range(a,b+1)]
            self.assertEqual(expanded,[n for n in range(1,31) if n not in selected])
            self.assertEqual(x['repeated_digest_sequences'],[n for n in selected if n-1 in selected])

    def test_maximum_rows(self):
        rows=[e(n,A) for n in range(1,10001)]
        r=audit(rows)
        self.assertEqual(r['counts']['input'],10000)
        self.assertEqual(r['counts']['repeated_digest'],9999)
        self.assertEqual(r['entities'][0]['missing_ranges'],[])

    def test_malformed_inputs(self):
        w=dict(entity_id='sample',start=1,end=2)
        for rows,windows in [([e(0)],None),([e(True)],None),([e(2**53)],None),([e(1,'A'*64)],None),
                             ([e(1,ident=' ')],None),([dict(e(1),extra=1)],None),([e(3)],[w]),
                             ([e(1)],[]),([],[w,w]),([],[dict(w,start=3)]),([e(1)]*10001,None)]:
            with self.subTest(rows=len(rows),windows=windows),self.assertRaises(ValueError):
                audit(rows,windows)

class CliTests(unittest.TestCase):
    def run_cli(self,b):
        return subprocess.run([sys.executable,str(HERE/'revision_audit.py')],input=b,capture_output=True)

    def test_example_exact(self):
        p=self.run_cli((HERE/'example.json').read_bytes())
        self.assertEqual(p.returncode,0)
        self.assertEqual(p.stderr,b'')
        self.assertEqual(p.stdout,(HERE/'example.expected.json').read_bytes())

    def test_invalid_cli(self):
        for b in (b'',b'[]',b'{"events":[],"events":[]}',b'{"events":[],"x":0}',
                  b'{"events":[],"windows":null}',b'[ '*2000,b' '*4194305,b'\xff'):
            p=self.run_cli(b)
            self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')

if __name__=='__main__':
    unittest.main()

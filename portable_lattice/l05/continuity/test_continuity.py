import hashlib
import itertools
import json
import pathlib
import random
import subprocess
import sys
import unittest
from portable_lattice.l05.continuity.continuity import audit
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
A,B=[hashlib.sha256(x.encode()).hexdigest() for x in 'AB']

def event(seq,rid=None,digest=A,entity='sample'):
    return dict(entity_id=entity,sequence=seq,revision_id=rid or 'r'+str(seq),payload_sha256=digest)
def window(start,end,entity='sample'):return dict(entity_id=entity,start=start,end=end)
def example():return json.loads((HERE/'example.json').read_bytes())

class Tests(unittest.TestCase):
    def test_categories(self):
        r=audit(**example())
        self.assertEqual(r['counts']['retained'],1)
        self.assertEqual(r['counts']['missing_in_overlap'],1)
        self.assertEqual(r['counts']['outside_later_window'],1)
        self.assertEqual(r['counts']['prior_gap_newly_observed'],1)
        self.assertEqual(r['counts']['newer_extension'],1)
        self.assertEqual(r['counts']['earlier_extension'],0)
        self.assertEqual(r['counts']['newly_declared_entity'],1)
        self.assertEqual(r['counts']['new_variant_at_prior_coordinate'],1)
        self.assertEqual(len(r['coordinate_conflicts']),1)
        self.assertEqual(len(r['revision_identity_conflicts']),1)
        self.assertEqual(len(r['duplicate_copy_changes']),1)

    def test_window_scope(self):
        a=[event(5),event(6),event(1,'old',entity='closed')]
        b=[event(4),event(5),event(7)]
        r=audit(a,b,[window(5,6),window(1,1,'closed')],[window(4,7)])
        self.assertEqual(r['counts']['earlier_extension'],1)
        self.assertEqual(r['counts']['newer_extension'],1)
        self.assertEqual(r['counts']['outside_later_window'],1)
        self.assertEqual(r['counts']['missing_in_overlap'],1)

    def test_global_revision_conflict(self):
        r=audit([event(1,'r')],[event(1,'r',entity='other')],[window(1,1)],[window(1,1,'other')])
        self.assertEqual(len(r['revision_identity_conflicts']),1)
        self.assertEqual(r['coordinate_conflicts'],[])

    def test_permutation_and_receipt(self):
        q=example();r=audit(**q)
        rng=random.Random(20261231)
        for _ in range(30):
            for n in q:rng.shuffle(q[n])
            self.assertEqual(audit(**q),r)

    def test_boundary_compact(self):
        n=2**53-1
        r=audit([event(1)],[event(n,'last')],[window(1,n)],[window(n,n)])
        self.assertEqual(r['counts']['outside_later_window'],1)
        self.assertEqual(r['counts']['prior_gap_newly_observed'],1)
        self.assertEqual(r['before_audit']['entities'][0]['missing_ranges'],[[2,n]])

    def test_duplicate_receipts(self):
        r=audit([event(1)]*3,[event(1)]*2,[window(1,1)],[window(1,1)])
        self.assertEqual(r['counts']['retained'],1)
        self.assertEqual(r['counts']['missing_in_overlap'],0)
        self.assertEqual(r['duplicate_copy_changes'][0]['before_extra_copies'],2)
        self.assertEqual(r['duplicate_copy_changes'][0]['after_extra_copies'],1)

    def test_stage_hashes_and_conservation(self):
        r=audit(**example())
        for stage,k in [('before','before_audit'),('after','after_audit')]:
            raw=json.dumps(r[k],sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
            self.assertEqual(r['stage_hashes'][stage]['output_sha256'],hashlib.sha256(raw).hexdigest())
        c=r['counts']
        self.assertEqual(c['before_distinct'],c['retained']+c['missing_in_overlap']+c['outside_later_window'])
        self.assertEqual(c['after_distinct'],c['retained']+sum(c[k] for k in ('prior_gap_newly_observed','newer_extension','earlier_extension','newly_declared_entity','new_variant_at_prior_coordinate')))

    def test_max_rows(self):
        rows=[event(i) for i in range(1,10001)]
        r=audit(rows,rows,[window(1,10000)],[window(1,10000)])
        self.assertEqual(r['counts']['retained'],10000)
        self.assertEqual(r['counts']['missing_in_overlap'],0)

    def test_invalid(self):
        for a,b,w1,w2 in (([event(2)],[],[window(1,1)],[]),([],[],None,[]),
                           ([],[],[window(3,2)],[]),([event(True)],[],[window(1,1)],[]),
                           ([event(1)]*10001,[],[window(1,1)],[])):
            with self.assertRaises(ValueError):audit(a,b,w1,w2)

    def cli(self,b):
        return subprocess.run([sys.executable,'-B','-m','portable_lattice.l05.continuity.continuity'],cwd=ROOT,input=b,capture_output=True)

    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))

    def test_bad_cli(self):
        for b in (b'{}',b'{"before":[],"before":[]}',b'{"x":NaN}',b'\xff',b' '*4194305):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')

if __name__=='__main__':unittest.main()

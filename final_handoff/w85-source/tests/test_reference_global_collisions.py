import random,unittest
import reference_provenance as ref
from test_reference_provenance import row
class Collisions(unittest.TestCase):
    def compare(self,a,b):
        return ref.compare(a,b,'a'*40,'b'*40)['joint_label_crosswalk']['destination_claim_topology']
    def test_locally_agree_globally_conflict(self):
        a=[row('a','https://x.invalid/a',evidence='1'*64),row('b','https://x.invalid/b',evidence='2'*64)]
        b=[dict(a[1],id='a')]
        z=self.compare(a,b)
        self.assertEqual((z['consistent_claim_rows'],z['collision_target_groups'],z['rows_in_collision_groups']),(2,1,2))
        self.assertEqual(z['collision_support_counts'],{'one':1,'two':1,'three':0})
        self.assertFalse(z['automatic_mapping_authorized'])
    def test_three_distinct_rows_one_target(self):
        a=[row('a','https://x.invalid/a'),row('b','https://x.invalid/b'),row('c','https://x.invalid/c',evidence='3'*64)]
        b=[row('a','https://x.invalid/b',evidence='3'*64)]
        z=self.compare(a,b)
        self.assertEqual((z['max_claimants'],z['rows_in_collision_groups'],z['distinct_targets']),(3,3,1))
        self.assertEqual(z['collision_support_counts'],{'one':3,'two':0,'three':0})
    def test_conflicted_rows_excluded_explicitly(self):
        a=[row('a','https://x.invalid/a',evidence='1'*64),row('b','https://x.invalid/b',evidence='2'*64)]
        b=[dict(a[0],evidence_sha256='2'*64),dict(a[1],evidence_sha256='1'*64)]
        z=self.compare(a,b);self.assertEqual(z['consistent_claim_rows'],0);self.assertEqual(z['excluded_conflicting_rows'],2)
    def test_independent_pair_enumeration(self):
        rng=random.Random(83014)
        def generate():
            return [row(chr(97+i),'https://x.invalid/'+str(rng.randrange(6)),evidence=None if rng.randrange(3)==0 else str(rng.randrange(6))*64) for i in rng.sample(range(7),rng.randrange(8))]
        for _ in range(500):
            a,b=generate(),generate()
            votes=[]
            for x in a:
                targets=[]
                for key in ('id','url','evidence_sha256'):
                    value=x[key]
                    if value is None:continue
                    prior=[u for u in a if u[key]==value];new=[u for u in b if u[key]==value]
                    if len(prior)==len(new)==1:targets.append(new[0]['id'])
                votes.append(targets)
            stable=[(v[0],len(v)) for v in votes if v and len(set(v))==1]
            multiplicities={t:sum(s==t for s,n in stable) for t,n in stable}
            z=self.compare(a,b)
            self.assertEqual(z['consistent_claim_rows'],len(stable))
            self.assertEqual(z['distinct_targets'],len(multiplicities))
            self.assertEqual(z['collision_target_groups'],sum(n>1 for n in multiplicities.values()))
            self.assertEqual(z['rows_in_collision_groups'],sum(n for n in multiplicities.values() if n>1))
            self.assertEqual(z['excluded_conflicting_rows'],sum(len(set(v))>1 for v in votes))
            self.assertEqual(z['collision_support_counts'],{label:sum(n==k and multiplicities[t]>1 for t,n in stable) for k,label in enumerate(('one','two','three'),1)})
            self.assertEqual(z,self.compare(a[::-1],b[::-1]))

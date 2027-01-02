"""Observed numeric slot occupancy is not a migration/overwrite instruction."""
import random,unittest
from collections import Counter
import registry_version_audit as m
import registry_compatibility as c
import test_registry_version_audit as f
class SlotOccupancy(unittest.TestCase):
    setUp=f.VersionAudit.setUp
    make=f.VersionAudit.make
    def test_four_slot_classes(self):
        a=self.make('a',[(1,'local','a'),(2,'local','b'),(3,'local','c'),(4,'local','d'),(5,'local','old'),(6,'local','former')])
        b=self.make('b',[(11,'local','a'),(5,'local','b'),(12,'local','c'),(6,'local','d'),(3,'local','new'),(4,'local','newer')])
        r=m.compare(a,b)['identity_move_slot_occupancy']
        self.assertEqual(set(r['partition'].values()),{1})
        self.assertEqual(r['move_observations'],4);self.assertFalse(r['migration_order_inferred'])
    def test_history_ambiguity_not_occupancy_evidence(self):
        a=self.make('a',[(1,'local','a'),(2,'local','b')])
        b=self.make('b',[(3,'local','a'),(4,'local','a'),(5,'local','b')])
        d=self.make('c',[(1,'local','a'),(2,'local','b')])
        r=m.compare_history([a,b,d])['adjacent_identity_move_slot_occupancy']
        self.assertEqual([x['move_observations'] for x in r],[1,1])
        self.assertEqual(r[0]['partition']['source_vacated_destination_new'],1)
    def test_random_snapshots_independent_oracle(self):
        rng=random.Random(5101)
        for sample in range(80):
            stages=[]
            for _ in range(2):
                ids=rng.sample(range(16),rng.randrange(1,15));stages.append([(idx,'local',str(rng.randrange(9))) for idx in ids])
            a,b=stages;oldids={idx for idx,_,_ in a};newids={idx for idx,_,_ in b}
            expected=Counter()
            for label in set(n for _,_,n in a)&set(n for _,_,n in b):
                x=[idx for idx,_,n in a if n==label];y=[idx for idx,_,n in b if n==label]
                if len(x)==len(y)==1 and x!=y:
                    expected[('source_occupied' if x[0] in newids else 'source_vacated')+('_destination_preexisting' if y[0] in oldids else '_destination_new')]+=1
            p=self.make(f'{sample}-a',a);q=self.make(f'{sample}-b',b)
            r=m.compare(p,q)['identity_move_slot_occupancy'];self.assertEqual(Counter(r['partition']),expected)
            self.assertEqual(r,m.compare_history([p,q])['adjacent_identity_move_slot_occupancy'][0])
    def test_compatibility_preserves_no_authority(self):
        a=self.make('a',[(1,'local','a')]);b=self.make('b',[(2,'local','a')])
        r=c.compare_compatibility([a,b]);self.assertEqual(r['observed_adjacent_identity_move_slot_occupancy'][0]['move_observations'],1)
        self.assertFalse(r['execution_authorized'])

"""Distinguish unique stored-name cardinality from observed target continuity."""
from collections import Counter
import random,unittest
import registry_compatibility as c
import test_registry_history_audit as f
class UniqueNameTarget(unittest.TestCase):
    setUp=f.HistoryAudit.setUp
    make=f.HistoryAudit.make
    check=f.HistoryAudit.check
    def assess(self,stages,prefix):
        files=[self.make(f'{prefix}-{i}',rows) for i,rows in enumerate(stages)]
        r=self.check(files)['observed_name_resolution_history']
        for a,b,actual in zip(stages,stages[1:],r['adjacent_transitions']):
            names={n for _,_,n in a+b};expected=Counter()
            for name in names:
                left=[(i,k) for i,k,n in a if n==name];right=[(i,k) for i,k,n in b if n==name]
                if len(left)==len(right)==1:
                    expected[('same_id' if left[0][0]==right[0][0] else 'changed_id')+'_'+('same_kind' if left[0][1]==right[0][1] else 'changed_kind')]+=1
            x=actual['unique_name_target_partition'];self.assertEqual(x,{k:expected[k] for k in ('same_id_same_kind','same_id_changed_kind','changed_id_same_kind','changed_id_changed_kind')})
            self.assertEqual(sum(x.values()),actual['matrix']['unique']['unique'])
        self.assertEqual(c.compare_compatibility(files)['observed_name_resolution_history'],r)
        self.assertFalse(r['automatic_remap_authorized'])
    def test_every_unique_target_class(self):
        self.assess([[(1,'local','a'),(2,'local','b'),(3,'local','c'),(4,'local','d'),(7,'local','e'),(8,'remote','e')],[(1,'local','a'),(2,'remote','b'),(5,'local','c'),(6,'remote','d'),(7,'local','e')]],'classes')
    def test_random_independent_oracle(self):
        rng=random.Random(5914)
        for i in range(45):
            s=[[(j,rng.choice(('local','remote','reference')),str(rng.randrange(7)))for j in range(12) if rng.randrange(2)]for _ in range(rng.randrange(2,6))]
            self.assess(s,str(i))
    def test_observed_cardinality_is_not_execution(self):
        self.assess([[(1,'local','2'),(2,'local','literal')],[(3,'reference','2'),(2,'local','literal')]],'numeric')

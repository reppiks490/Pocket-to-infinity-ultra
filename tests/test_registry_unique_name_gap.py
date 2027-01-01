"""Unique names can reappear after ambiguity/absence with distinct endpoints."""
from collections import Counter
import random,unittest
import registry_compatibility as c
import test_registry_history_audit as f
class UniqueNameGap(unittest.TestCase):
    setUp=f.HistoryAudit.setUp
    make=f.HistoryAudit.make
    check=f.HistoryAudit.check
    def assess(self,stages,prefix):
        files=[self.make(f'{prefix}-{i}',rows) for i,rows in enumerate(stages)]
        r=self.check(files)['observed_name_resolution_history']
        expected=Counter()
        for name in {n for rows in stages for _,_,n in rows}:
            observed=[[(i,k) for i,k,n in rows if n==name]for rows in stages]
            unique=[i for i,v in enumerate(observed)if len(v)==1]
            for a,b in zip(unique,unique[1:]):
                if b==a+1:continue
                absence=any(not v for v in observed[a+1:b]);ambiguous=any(len(v)>1 for v in observed[a+1:b])
                gap='mixed' if absence and ambiguous else 'absence_only' if absence else 'ambiguity_only'
                left,right=observed[a][0],observed[b][0]
                target=('same_id' if left[0]==right[0] else 'changed_id')+'_'+('same_kind' if left[1]==right[1] else 'changed_kind')
                expected[gap,target]+=1
        v=r['nonadjacent_unique_name_observations'];self.assertEqual(v['gap_observations'],sum(expected.values()))
        self.assertEqual(v['partition'],{g:{k:expected[g,k]for k in ('same_id_same_kind','same_id_changed_kind','changed_id_same_kind','changed_id_changed_kind')}for g in ('absence_only','ambiguity_only','mixed')})
        self.assertFalse(v['intervening_bindings_inferred']);self.assertEqual(c.compare_compatibility(files)['observed_name_resolution_history'],r)
        return v
    def test_three_gap_classes_and_endpoint_changes(self):
        stages=[[(1,'local','a'),(2,'local','b'),(3,'local','c')],[(2,'local','b'),(4,'remote','b'),(3,'local','c'),(5,'local','c')],[(2,'local','b')],[(1,'local','a'),(6,'remote','b'),(7,'remote','c')]]
        v=self.assess(stages,'explicit');self.assertEqual(v['partition']['absence_only']['same_id_same_kind'],1);self.assertEqual(v['partition']['ambiguity_only']['same_id_same_kind'],1);self.assertEqual(v['partition']['mixed']['changed_id_changed_kind'],1)
    def test_random_independent_row_oracle(self):
        rng=random.Random(6114)
        for i in range(45):
            stages=[[(j,rng.choice(('local','remote','ref')),str(rng.randrange(7)))for j in range(12)if rng.randrange(2)]for _ in range(rng.randrange(2,9))]
            self.assess(stages,str(i))
    def test_adjacent_not_counted_as_gap(self):
        self.assertEqual(self.assess([[(1,'local','a')],[(2,'local','a')]],'adjacent')['gap_observations'],0)

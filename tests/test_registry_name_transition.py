"""Name-only ambiguity transitions are separate from stable numeric identities."""
from collections import Counter
import random,unittest
import registry_version_audit as m
import registry_compatibility as c
import test_registry_history_audit as f
STATES=('absent','unique','ambiguous_same_kind','ambiguous_cross_kind')
class NameTransition(unittest.TestCase):
    setUp=f.HistoryAudit.setUp
    make=f.HistoryAudit.make
    check=f.HistoryAudit.check
    def oracle(self,rows,name):
        kinds=[k for _,k,n in rows if n==name]
        return 'absent' if not kinds else 'unique' if len(kinds)==1 else 'ambiguous_same_kind' if len(set(kinds))==1 else 'ambiguous_cross_kind'
    def assess(self,stages,prefix):
        paths=[self.make(f'{prefix}-{i}',rows)for i,rows in enumerate(stages)];r=self.check(paths);obs=r['observed_name_resolution_history'];self.assertFalse(obs['automatic_remap_authorized'])
        for i,(a,b)in enumerate(zip(stages,stages[1:])):
            names={n for _,_,n in a+b};counts=Counter((self.oracle(a,n),self.oracle(b,n))for n in names)
            expected={x:{y:counts[x,y]for y in STATES}for x in STATES};actual=obs['adjacent_transitions'][i]
            self.assertEqual(actual['matrix'],expected);self.assertEqual(actual['distinct_names_in_either_stage'],len(names));self.assertEqual(sum(sum(row.values())for row in actual['matrix'].values()),len(names))
        return paths,r
    def test_cross_kind_collision_can_appear_with_stable_stored_bindings(self):
        paths,r=self.assess([[(1,'local','same')],[(1,'local','same'),(2,'remote','same')],[(1,'local','same'),(2,'remote','same'),(3,'reference','same')]],'a')
        self.assertEqual(r['status'],'OBSERVED_BINDINGS_CONTINUOUS')
        self.assertEqual(r['observed_name_resolution_history']['adjacent_transitions'][0]['matrix']['unique']['ambiguous_cross_kind'],1)
        q=c.compare_compatibility(paths);self.assertEqual(q['observed_name_resolution_history'],r['observed_name_resolution_history']);self.assertFalse(q['execution_authorized'])
    def test_same_kind_and_cross_kind_resolved_or_disappeared(self):
        _,r=self.assess([[(1,'local','a'),(2,'local','a'),(3,'remote','b'),(4,'local','b')],[(1,'local','a'),(2,'remote','a'),(5,'local','c')],[(1,'local','a'),(5,'local','c'),(6,'local','c')]],'b')
        a,b=r['observed_name_resolution_history']['adjacent_transitions'];self.assertEqual(a['matrix']['ambiguous_same_kind']['ambiguous_cross_kind'],1);self.assertEqual(a['matrix']['ambiguous_cross_kind']['absent'],1);self.assertEqual(b['matrix']['ambiguous_cross_kind']['unique'],1)
    def test_independent_seeded_transition_oracle(self):
        rng=random.Random(5401)
        for sample in range(45):
            stages=[[(i,rng.choice(('local','remote','reference')),str(rng.randrange(5)))for i in range(12)if rng.randrange(2)]for _ in range(rng.randrange(2,9))]
            self.assess(stages,f'r{sample}')

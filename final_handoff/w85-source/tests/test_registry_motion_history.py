"""Temporal movement evidence distinguishes reversals, chained moves and gaps."""
import random,unittest
from collections import Counter
import registry_version_audit as m
import registry_compatibility as c
import test_registry_version_audit as f
class MotionHistory(unittest.TestCase):
    setUp=f.VersionAudit.setUp
    make=f.VersionAudit.make
    def test_reversals_and_chained_moves(self):
        a=self.make('a',[(1,'local','a'),(2,'local','b')])
        b=self.make('b',[(2,'local','a'),(3,'local','b')])
        d=self.make('d',[(1,'local','a'),(4,'local','b')])
        r=m.compare_history([a,b,d])['adjacent_identity_motion']
        self.assertEqual((r['identities_with_repeated_moves'],r['max_moves_per_identity'],r['consecutive_move_pairs'],r['immediate_reversal_pairs'],r['nonreturn_move_pairs']),(2,2,2,1,1))
    def test_stationary_and_ambiguous_stages_break_consecutive_pairs(self):
        rows=[[(1,'local','a')],[(2,'local','a')],[(2,'local','a')],[(3,'local','a')],[(3,'local','a'),(4,'local','a')],[(1,'local','a')]]
        paths=[self.make(str(i),r) for i,r in enumerate(rows)]
        r=m.compare_history(paths)['adjacent_identity_motion']
        self.assertEqual(r['identities_with_repeated_moves'],1)
        self.assertEqual(r['max_moves_per_identity'],2);self.assertEqual(r['consecutive_move_pairs'],0)
    def test_independent_history_oracle(self):
        rng=random.Random(5001)
        for sample in range(48):
            labels=list('abcdef');stages=[]
            for j in range(rng.randint(3,8)):
                ids=rng.sample(range(16),12);rows=[]
                for k,label in enumerate(labels):
                    n=rng.choice([0,1,1,1,2])
                    rows.extend((ids[2*k+i],'local',label) for i in range(n))
                stages.append(rows)
            paths=[self.make(f'{sample}-{i}',r) for i,r in enumerate(stages)]
            counts=Counter();pairs=returns=0
            for label in labels:
                observations=[[idx for idx,_,name in stage if name==label] for stage in stages]
                moves=[len(a)==len(b)==1 and a[0]!=b[0] for a,b in zip(observations,observations[1:])]
                counts[label]=sum(moves)
                for i,(a,b) in enumerate(zip(moves,moves[1:])):
                    if a and b:pairs+=1;returns+=observations[i][0]==observations[i+2][0]
            r=m.compare_history(paths)['adjacent_identity_motion']
            self.assertEqual((r['identities_with_repeated_moves'],r['max_moves_per_identity'],r['consecutive_move_pairs'],r['immediate_reversal_pairs'],r['nonreturn_move_pairs']),(sum(n>1 for n in counts.values()),max(counts.values()),pairs,returns,pairs-returns))
    def test_compatibility_propagates_aggregate_only(self):
        paths=[self.make(str(i),[(idx,'local','a')]) for i,idx in enumerate([1,2,1])]
        r=c.compare_compatibility(paths)
        self.assertEqual(r['observed_adjacent_identity_motion']['immediate_reversal_pairs'],1)
        self.assertFalse(r['execution_authorized'])

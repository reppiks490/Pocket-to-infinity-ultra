import unittest,random
import registry_version_audit as m
class RecoveredNameAmbiguity(unittest.TestCase):
    def test_lifecycle_oracle(self):
        fn=getattr(m,'name_ambiguity_lifecycle',None);self.assertIsNotNone(fn)
        rng=random.Random(79)
        for _ in range(45):
            count=rng.randrange(2,9)
            history={str(i):[rng.randrange(4) for _ in range(count)] for i in range(50)}
            same={k:sum(1<<i for i,x in enumerate(v) if x==2)for k,v in history.items()}
            cross={k:sum(1<<i for i,x in enumerate(v) if x==3)for k,v in history.items()}
            terminal={k:('unique' if v[-1]==1 else 'ambiguous_same_kind' if v[-1]==2 else 'ambiguous_cross_kind',None)for k,v in history.items() if v[-1]}
            seen={k:v for k,v in history.items() if any(x>=2 for x in v)}
            result=fn(same,cross,terminal,count)
            self.assertEqual(result['distinct_ever_ambiguous'],len(seen))
            self.assertEqual(result['same_kind_name_stage_observations'],sum(v.count(2) for v in seen.values()))
            self.assertEqual(result['cross_kind_name_stage_observations'],sum(v.count(3) for v in seen.values()))
            episodes=lambda v:sum(x>=2 and (i==0 or v[i-1]<2) for i,x in enumerate(v))
            self.assertEqual(result['observed_ambiguity_episodes'],sum(episodes(v)for v in seen.values()))
            self.assertEqual(result['terminal_partition'],{'ambiguous':sum(v[-1]>=2 for v in seen.values()),'unique':sum(v[-1]==1 for v in seen.values()),'absent':sum(v[-1]==0 for v in seen.values())})

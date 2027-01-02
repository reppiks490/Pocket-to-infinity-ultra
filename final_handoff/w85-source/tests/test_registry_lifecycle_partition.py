"""Exact disjoint observed numeric-slot lifecycle accounting; synthetic only."""
from collections import Counter
import random,unittest
import registry_version_audit as m
import registry_compatibility as c
import test_registry_history_audit as f
class LifecyclePartition(unittest.TestCase):
    setUp=f.HistoryAudit.setUp
    make=f.HistoryAudit.make
    check=f.HistoryAudit.check
    def oracle(self,stages):
        seen={i for stage in stages for i in stage};counts=Counter();changes=Counter()
        for idx in seen:
            positions=[j for j,stage in enumerate(stages)if idx in stage]
            if len(positions)!=positions[-1]-positions[0]+1:key='gapped'
            elif positions[0]==0 and positions[-1]==len(stages)-1:key='all_stages'
            elif positions[0]==0:key='retired'
            elif positions[-1]==len(stages)-1:key='introduced_retained'
            else:key='transient'
            counts[key]+=1;changes[key]+=len({stages[j][idx]for j in positions})>1
        return counts,changes
    def assess(self,stages,prefix):
        paths=[self.make(f'{prefix}-{i}',[(idx,'local',name)for idx,name in stage.items()])for i,stage in enumerate(stages)]
        r=self.check(paths);x=r['observed_slot_lifecycle'];counts,changed=self.oracle(stages)
        self.assertEqual(Counter(x['partition']),counts);self.assertEqual(Counter(x['changed_identity_partition']),changed)
        self.assertEqual(x['distinct_observed_ids'],sum(counts.values()));self.assertEqual(x['observed_record_occurrences'],sum(map(len,stages)))
        self.assertEqual(x['partition']['gapped'],r['counts']['reappeared_ids']);self.assertFalse(x['chronology_authenticated']);self.assertFalse(x['automatic_remap_authorized'])
        return paths,r
    def test_every_nonempty_eight_stage_presence_pattern(self):
        stages=[{mask:f'id{mask}'for mask in range(1,256)if mask&(1<<i)}for i in range(8)]
        _,r=self.assess(stages,'all');x=r['observed_slot_lifecycle']
        self.assertEqual(x['partition'],{'all_stages':1,'retired':7,'introduced_retained':7,'transient':21,'gapped':219});self.assertEqual(x['observed_record_occurrences'],1024)
    def test_random_name_changes_and_empty_stages(self):
        rng=random.Random(5301)
        for case in range(40):
            stages=[{idx:f'id{idx}-{rng.randrange(3)}'for idx in range(12)if rng.randrange(2)}for _ in range(rng.randrange(2,9))]
            self.assess(stages,f'r{case}')
    def test_compatibility_preserves_lifecycle_and_no_authority(self):
        paths,r=self.assess([{1:'stable',2:'old'},{1:'stable',3:'transient'},{1:'stable',2:'new',4:'new-id'}],'compat')
        q=c.compare_compatibility(paths);self.assertEqual(q['observed_slot_lifecycle'],r['observed_slot_lifecycle']);self.assertFalse(q['execution_authorized'])

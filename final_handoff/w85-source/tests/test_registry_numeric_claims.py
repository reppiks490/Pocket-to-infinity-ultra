import random,unittest,tempfile,sqlite3
from pathlib import Path
from contextlib import closing
from registry_version_audit import numeric_selector_topology,compare_history
class NumericClaims(unittest.TestCase):
    def test_many_spellings_one_numeric_slot(self):
        r={1:('local','002'),2:('remote','2'),3:('local','0002'),4:('local','٣'),5:('local','99')}
        z=numeric_selector_topology(r)
        self.assertEqual(z['accepted_decimal_source_rows'],4);self.assertEqual(z['rejected_decimal_source_rows'],1)
        self.assertEqual(z['target_groups'],2);self.assertEqual(z['multiple_source_target_groups'],1)
        self.assertEqual(z['source_rows_in_multiple_claim_groups'],3);self.assertEqual(z['mixed_kind_multiple_claim_groups'],1)
        self.assertEqual(z['same_slot_claim_rows'],1);self.assertEqual(z['other_slot_same_kind_rows'],0)
        self.assertEqual(z['other_slot_different_kind_rows'],2);self.assertEqual(z['missing_target_claim_rows'],1)
        self.assertFalse(z['target_execution_verified'])
    def test_missing_numeric_target_group(self):
        z=numeric_selector_topology({1:('local','42'),2:('local','042')})
        self.assertEqual(z['missing_target_groups'],1);self.assertEqual(z['multiple_source_missing_target_groups'],1)
        self.assertEqual(z['missing_target_claim_rows'],2);self.assertEqual(z['max_distinct_spellings'],2)
    def test_independent_oracle(self):
        rng=random.Random(84001)
        for _ in range(500):
            rows={i:(rng.choice(['local','remote','reference']),rng.choice(['other','١','0'*19,str(rng.randrange(12)),str(rng.randrange(12)).zfill(3)])) for i in rng.sample(range(10),rng.randrange(11))}
            accepted=[(i,k,n,int(n)) for i,(k,n) in rows.items() if n.isascii() and n.isdecimal() and len(n)<=18]
            groups={t:[(i,k,n) for i,k,n,v in accepted if v==t] for _,_,_,t in accepted}
            z=numeric_selector_topology(rows)
            self.assertEqual(z['accepted_decimal_source_rows'],len(accepted))
            self.assertEqual(z['multiple_source_target_groups'],sum(len(v)>1 for v in groups.values()))
            self.assertEqual(z['source_rows_in_multiple_claim_groups'],sum(len(v) for v in groups.values() if len(v)>1))
            self.assertEqual(z['mixed_kind_multiple_claim_groups'],sum(len({k for i,k,n in v})>1 for v in groups.values()))
            self.assertEqual(z['max_distinct_spellings'],max((len({n for i,k,n in v}) for v in groups.values()),default=0))
            self.assertEqual(z['missing_target_claim_rows'],sum(t not in rows for i,k,n,t in accepted))
            self.assertEqual(z['other_slot_different_kind_rows'],sum(t!=i and t in rows and rows[t][0]!=k for i,k,n,t in accepted))
    def test_history_preserves_per_stage_topology(self):
        stages=[[(1,'local','002'),(2,'remote','2')],[(1,'local','002'),(2,'local','other'),(3,'remote','0002')]]
        with tempfile.TemporaryDirectory() as tmp:
            paths=[]
            for j,rows in enumerate(stages):
                p=Path(tmp)/str(j);paths.append(p)
                with closing(sqlite3.connect(p)) as db,db:
                    db.execute('CREATE TABLE records(idx,kind,name)');db.executemany('INSERT INTO records VALUES(?,?,?)',rows)
            r=compare_history(paths)['observed_decimal_selector_history']['claim_topology_stages']
            self.assertEqual([x['other_slot_different_kind_rows'] for x in r],[1,1])
            self.assertEqual([x['same_slot_claim_rows'] for x in r],[1,0])

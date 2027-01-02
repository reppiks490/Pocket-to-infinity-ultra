import random,itertools,unittest,tempfile,pathlib,sqlite3
from contextlib import closing
import registry_version_audit as m

class NameConflictTopology(unittest.TestCase):
    def test_nested_same_and_cross_kind_collision(self):
        grouped={('local','x'):[1,2],('remote','x'):[3],('remote','y'):[4],('local','z'):[5,6]}
        r=m.name_conflict_topology(grouped)
        self.assertEqual(r['partition'],{'unique':1,'same_kind_only':1,'cross_kind_only':0,'mixed':1})
        self.assertEqual(r['same_kind_pairs'],2)
        self.assertEqual(r['cross_kind_pairs'],2)
        self.assertEqual(r['ambiguous_row_occurrences'],5)
    def test_pair_enumeration_oracle(self):
        rng=random.Random(8102)
        for _ in range(500):
            rows=[(i,rng.choice(['local','remote','reference']),rng.choice(['A','a','é','x']))for i in range(rng.randrange(35))]
            grouped={}
            for i,k,n in rows:grouped.setdefault((k,n),[]).append(i)
            r=m.name_conflict_topology(grouped)
            same=cross=0
            for (_,k,n),(_,j,q) in itertools.combinations(rows,2):
                if n==q:
                    if k==j:same+=1
                    else:cross+=1
            self.assertEqual((r['same_kind_pairs'],r['cross_kind_pairs']),(same,cross))
            self.assertEqual(sum(r['partition'].values()),len({n for _,_,n in rows}))
            self.assertEqual(r['ambiguous_row_occurrences'],sum(sum(n==q for _,_,q in rows)>1 for _,_,n in rows))
    def test_real_synthetic_history_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=pathlib.Path(tmp)
            stages=[[(1,'local','x'),(2,'remote','x')],[(1,'local','x'),(2,'remote','x'),(3,'local','x')],[(1,'local','x')]]
            paths=[]
            for i,rows in enumerate(stages):
                p=folder/f's{i}.sqlite';paths.append(p)
                with closing(sqlite3.connect(p)) as db,db:
                    db.execute('CREATE TABLE records(idx,kind,name)')
                    db.executemany('INSERT INTO records VALUES(?,?,?)',rows)
            r=m.compare_history(paths)
            t=r['observed_name_resolution_history']['conflict_topology']
            self.assertEqual([x['partition']['mixed'] for x in t['stages']],[0,1,0])
            self.assertFalse(t['route_authority_verified'])
            self.assertEqual(t['adjacent_transitions'][0]['matrix']['cross_kind_only']['mixed'],1)
            self.assertEqual(t['adjacent_transitions'][1]['matrix']['mixed']['unique'],1)
            self.assertNotIn("'x'",str(t))

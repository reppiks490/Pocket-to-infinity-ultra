"""Numeric-looking stored names can refer to another slot without name drift."""
import pathlib,sqlite3,tempfile,unittest,random
from contextlib import closing
import registry_version_audit as h
import registry_compatibility as c

class SelectorTargetHistory(unittest.TestCase):
    def run_history(self,stages):
        with tempfile.TemporaryDirectory() as tmp:
            files=[]
            for i,rows in enumerate(stages):
                p=pathlib.Path(tmp)/str(i);files.append(p)
                with closing(sqlite3.connect(p)) as db,db:
                    db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name); CREATE TABLE ref_install(idx);")
                    values=[(k,"local",v) for k,v in rows.items()]
                    db.executemany("INSERT INTO records VALUES(?,?,?)",values)
                    db.executemany("INSERT INTO invoke_registry VALUES(?,?,?)",values)
            before=[p.read_bytes() for p in files];x=h.compare_history(files);y=c.compare_compatibility(files)
            self.assertEqual([p.read_bytes() for p in files],before)
            self.assertFalse(x["cross_snapshot_invocation_authorized"])
            self.assertEqual(y["observed_decimal_selector_history"],x["observed_decimal_selector_history"])
            return x["observed_decimal_selector_history"]
    def test_new_other_target_and_reassignment_without_source_name_change(self):
        result=self.run_history([{1:"2"},{1:"2",2:"a"},{1:"2",2:"b"}])
        a,b=result["adjacent_transitions"]
        self.assertEqual(a["matrix"]["numeric_other_missing"]["numeric_other_existing"],1)
        self.assertEqual(b["matrix"]["numeric_other_existing"]["numeric_other_existing"],1)
        self.assertEqual(b["stable_name_other_target_identity_changes"],1)
        self.assertFalse(result["target_execution_verified"])
    def test_literal_absent_refused_same_and_other_are_distinct(self):
        result=self.run_history([{1:"1",2:"١",3:"001",4:"text"},{1:"text",2:"2",4:"5",5:"5"}])
        m=result["adjacent_transitions"][0]["matrix"]
        for a,b in (("numeric_same_id","literal"),("decimal_rejected","numeric_same_id"),("numeric_other_existing","absent"),("literal","numeric_other_existing"),("absent","numeric_same_id")):
            self.assertEqual(m[a][b],1)
    def test_seeded_direct_row_oracle(self):
        rng=random.Random(5714);labels=["text","1","002","5","١","1234567890123456789"]
        for _ in range(45):
            a={i:rng.choice(labels) for i in range(1,7) if rng.randrange(3)}
            b={i:rng.choice(labels) for i in range(1,7) if rng.randrange(3)}
            r=self.run_history([a,b])["adjacent_transitions"][0]
            def classify(rows,idx):
                if idx not in rows:return "absent"
                name=rows[idx]
                if name=="text":return "literal"
                if name in ("١","1234567890123456789"):return "decimal_rejected"
                target=int(name)
                return "numeric_same_id" if target==idx else "numeric_other_existing" if target in rows else "numeric_other_missing"
            m={}
            ids={i for i in a.keys()|b.keys() if (i in a and a[i]!="text") or (i in b and b[i]!="text")}
            for i in ids:
                key=classify(a,i),classify(b,i);m[key]=m.get(key,0)+1
            self.assertEqual(r["distinct_source_ids"],len(ids))
            actual={(u,v):n for u,row in r["matrix"].items()for v,n in row.items()if n}
            self.assertEqual(actual,m)
            expected=sum(i in a and i in b and a[i]==b[i] and classify(a,i)==classify(b,i)=="numeric_other_existing" and a[int(a[i])]!=b[int(b[i])] for i in ids)
            self.assertEqual(r["stable_name_other_target_identity_changes"],expected)

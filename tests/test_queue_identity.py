import pathlib,sqlite3,tempfile,sys,unittest
from contextlib import closing
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import readiness
class QueueIdentity(unittest.TestCase):
    def test_slug_match_and_mismatch_separate(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); (root/"index").mkdir()
            p=root/"index/catalog.sqlite"
            _,items=readiness.queue()
            a,b=items[:2]
            with closing(sqlite3.connect(p)) as db, db:
                db.execute("CREATE TABLE invoke_registry(idx INTEGER,name TEXT,invoke_status TEXT,installed_path TEXT)")
                db.executemany("INSERT INTO invoke_registry VALUES(?,?,?,?)",[(a["sample_idx"],a["artifact"],"invocable_now",None),(b["sample_idx"],"unrelated-fixture","invocable_now",None)])
            before=p.read_bytes();x=readiness.audit(root)
            self.assertEqual(x["sample_counts"],{"declared_active":2,"missing":18})
            self.assertEqual(x["sample_slug_match_counts"],{"matched":1,"mismatched":1,"unknown":18})
            self.assertEqual(x["activated"],0);self.assertEqual(p.read_bytes(),before)
    def test_absent_catalog_unknown_identity(self):
        with tempfile.TemporaryDirectory() as d:
            x=readiness.audit(pathlib.Path(d))
            self.assertEqual(x["sample_slug_match_counts"],{"unknown":20})
if __name__=="__main__": unittest.main()

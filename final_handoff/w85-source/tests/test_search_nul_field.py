"""NUL-truncated SQLite LIKE strings cannot establish retrieval evidence."""
from contextlib import closing
import pathlib,sqlite3,tempfile,types,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class NulSearchField(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind,name,description,origin,url,status); CREATE TABLE ref_install(idx,class,installed_status); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker);")
            c.executemany("INSERT INTO records VALUES(?,?,?,?,?,'','ready')",[
                (1,"local","needle\x00suffix","other","other"),
                (2,"local","other","needle\x00suffix","other"),
                (3,"local","other","other","needle\x00suffix"),
                (4,"remote","needle","other","other"),
                (5,"local","other","needle","other"),
                (6,"local","other","other","needle"),
                (7,"local","other","needle\x00suffix","needle"),
            ])
    def search(self,q,limit=20):
        with patch.object(pocket,"DB",self.db):
            return pocket.registry_search(types.SimpleNamespace(query=q,kind=None,limit=limit))
    def test_nul_truncated_fields_do_not_consume_hits(self):
        self.assertEqual([x["idx"] for x in self.search("needle")],[4,5,6,7])
    def test_exact_positive_not_displaced(self):
        self.assertEqual([x["idx"] for x in self.search("needle",1)],[4])
    def test_unrelated_nul_metadata_does_not_hide_real_hit(self):
        row=next(x for x in self.search("needle") if x["idx"]==7)
        self.assertEqual(row["origin"],"needle")
        self.assertIsNone(row["description"])
        self.assertEqual(row["nul_metadata_fields"],["description"])
if __name__=="__main__":unittest.main()

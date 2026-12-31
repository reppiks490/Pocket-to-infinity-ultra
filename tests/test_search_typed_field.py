"""Search evidence must come from TEXT cells, not SQLite coercion."""
from contextlib import closing
import pathlib,sqlite3,tempfile,types,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class TypedSearchField(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("""
            CREATE TABLE records(idx,kind,name,description,origin,url,status);
            CREATE TABLE ref_install(idx,class,installed_status);
            CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker);
            INSERT INTO records VALUES
              (1,'local','numeric desc',123,'source','','ready'),
              (2,'local','numeric origin','other',123,'','ready'),
              (3,'local',123,'other','source','','ready'),
              (4,'local','text desc','123','source','','ready'),
              (5,'local','text origin','other','123','','ready'),
              (6,'local','real name','unused',12.5,'','ready'),
              (7,'remote','numeric field with valid hit',123,'text only','','ready'),
              (8,'local','text 12.5','other','source','','ready');
            INSERT INTO invoke_registry VALUES
              (1,'local','numeric desc','active','synthetic',''),
              (2,'local','numeric origin','active','synthetic','');
            """)
    def search(self,q,limit=20):
        with patch.object(pocket,"DB",self.db):
            return pocket.registry_search(types.SimpleNamespace(query=q,kind=None,limit=limit))
    def test_nontext_cells_never_supply_search_hits(self):
        for query,limit,expected in (("123",20,[4,5]),("123",1,[4]),("12.5",20,[8])):
            with self.subTest(query=query,limit=limit):
                self.assertEqual([x["idx"] for x in self.search(query,limit=limit)],expected)
    def test_valid_text_match_with_unrelated_bad_metadata_is_preserved(self):
        row=self.search("text only")[0]
        self.assertEqual(row["idx"],7)
        self.assertIsNone(row["description"])
        self.assertIn("description",row["nontext_metadata_fields"])
        self.assertEqual(self.search("source",limit=1)[0]["idx"],1)
    def test_literal_numeric_text_name_still_ranks_first(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(9,'remote','123','other','source','','ready')")
        self.assertEqual(self.search("123",limit=1)[0]["idx"],9)
if __name__=="__main__":unittest.main()

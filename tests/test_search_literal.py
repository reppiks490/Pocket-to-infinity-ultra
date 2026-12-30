import pathlib, sqlite3, tempfile, types, unittest, sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class LiteralSearch(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=pathlib.Path(tmp.name)/"catalog # test.sqlite"
        conn=sqlite3.connect(self.db)
        try:
            conn.executescript("""CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT,description TEXT,origin TEXT,url TEXT,status TEXT);
            CREATE TABLE ref_install(idx INTEGER,class TEXT,installed_status TEXT);
            CREATE TABLE invoke_registry(idx INTEGER,invoke_status TEXT,installed_path TEXT,blocker TEXT);
            INSERT INTO records VALUES
             (1,'local','other','percent','fixture','','ready'),
             (2,'remote','literal%','x','fixture','','ready'),
             (3,'local','under_score','x','fixture','','ready'),
             (4,'remote','underXscore','x','fixture','','ready'),
             (5,'local','exact','x','fixture','','ready'),
             (6,'remote','exact','x','fixture','','ready'),
             (7,'local','exact_plus','x','fixture','','ready');""")
            conn.execute("INSERT INTO records VALUES(8,'local',?,'x','fixture','','ready')", (r"path\name",))
            conn.commit()
        finally:
            conn.close()
    def search(self,query,kind=None,limit=20):
        with patch.object(pocket,"DB",self.db):
            return [x["idx"] for x in pocket.registry_search(types.SimpleNamespace(query=query,kind=kind,limit=limit))]
    def test_percent_is_literal(self):
        self.assertEqual(self.search("%"),[2])
    def test_underscore_is_literal(self):
        self.assertEqual(self.search("under_score"),[3])
    def test_backslash_is_literal(self):
        self.assertEqual(self.search("\\"),[8])
    def test_exact_name_before_partial_and_kind_filter(self):
        self.assertEqual(self.search("exact"),[5,6,7])
        self.assertEqual(self.search("exact","remote"),[6])
        self.assertEqual(self.search("exact",limit=1),[5])
    def test_empty_bounded_and_missing(self):
        self.assertEqual(len(self.search("",limit=2)),2)
        self.assertEqual(self.search("not present"),[])

    def test_nul_query_refused_before_registry_read(self):
        with patch.object(pocket,"rows") as rows:
            with self.assertRaises(pocket.Refusal) as err:
                pocket.registry_search(types.SimpleNamespace(query="literal\x00suffix",kind=None,limit=20))
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            rows.assert_not_called()

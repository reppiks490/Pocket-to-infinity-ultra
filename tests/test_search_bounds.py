import importlib.util, pathlib, sqlite3, tempfile, unittest, contextlib, io, json, sys
from unittest.mock import patch
P=pathlib.Path(__file__).resolve().parents[1]/"pocket.py"
spec=importlib.util.spec_from_file_location("pocket_under_test",P)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class SearchBounds(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        m.DB=pathlib.Path(self.tmp.name)/"catalog.sqlite"
        with sqlite3.connect(m.DB) as c:
            c.executescript("CREATE TABLE records(idx INTEGER, kind TEXT,name TEXT,description TEXT,origin TEXT,url TEXT,status TEXT); CREATE TABLE ref_install(idx INTEGER,class TEXT,installed_status TEXT); CREATE TABLE invoke_registry(idx INTEGER,invoke_status TEXT,installed_path TEXT,blocker TEXT);")
            c.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?)",[(i,"local","tool"+str(i),"tool","fixture","","") for i in range(1,5)])
    def run_search(self, limit):
        with patch.object(sys,"argv",["pocket.py","search","tool","--limit",str(limit)]),contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()):
            m.main()
        return json.loads(out.getvalue())
    def test_valid_limit(self):
        self.assertEqual([r["idx"] for r in self.run_search(2)],[1,2])
    def test_negative_rejected(self):
        with self.assertRaises(SystemExit) as e:
            self.run_search(-1)
        self.assertEqual(e.exception.code,2)
    def test_excess_rejected(self):
        with self.assertRaises(SystemExit) as e:
            self.run_search(1001)
        self.assertEqual(e.exception.code,2)
if __name__=="__main__": unittest.main()

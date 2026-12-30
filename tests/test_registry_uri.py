from contextlib import closing
import importlib.util, pathlib, sqlite3, tempfile, unittest
p=pathlib.Path(__file__).resolve().parents[1] / "pocket.py"
spec=importlib.util.spec_from_file_location("pocket_under_test",p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class RegistryURI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
    def seed(self, path, value):
        with closing(sqlite3.connect(path)) as c, c:
            c.execute("CREATE TABLE registry(value TEXT)")
            c.execute("INSERT INTO registry VALUES (?)",(value,))
    def test_normal_read_and_read_only(self):
        m.DB=self.root/"catalog.sqlite"
        self.seed(m.DB,"normal")
        self.assertEqual(m.rows("SELECT * FROM registry"),[{"value":"normal"}])
        with self.assertRaises(sqlite3.OperationalError):
            m.rows("DELETE FROM registry")
        self.assertEqual(m.rows("SELECT * FROM registry"),[{"value":"normal"}])
    def test_uri_reserved_characters(self):
        for name in ("catalog#one.sqlite","catalog?one.sqlite","catalog%20one.sqlite"):
            with self.subTest(name=name):
                m.DB=self.root/name
                self.seed(m.DB,name)
                self.assertEqual(m.rows("SELECT * FROM registry"),[{"value":name}])
    def test_literal_filename_does_not_select_neighbor(self):
        self.seed(self.root/"catalog","neighbor")
        m.DB=self.root/"catalog#one.sqlite"
        self.seed(m.DB,"intended")
        self.assertEqual(m.rows("SELECT * FROM registry"),[{"value":"intended"}])
    def test_missing_does_not_create(self):
        m.DB=self.root/"missing.sqlite"
        with self.assertRaises(sqlite3.OperationalError):
            m.rows("SELECT * FROM registry")
        self.assertFalse(m.DB.exists())
if __name__=="__main__":
    unittest.main()

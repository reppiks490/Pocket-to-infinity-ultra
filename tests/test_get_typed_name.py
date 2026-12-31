"""Named catalog lookup must match stored text, not SQLite conversion."""
import contextlib,io,json,pathlib,sqlite3,sys,tempfile,types,unittest
from unittest.mock import patch
from contextlib import closing
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket
class GetTypedName(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind TEXT,name INTEGER); INSERT INTO records VALUES(1,'local',123),(2,'local','fixture.read');")
    def get(self,name):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="get",name=name)),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
            return json.loads(out.getvalue())
    def test_named_lookup_does_not_coerce_numeric_storage(self):
        for q in ("123.0","1.23e2","+123"):
            with self.subTest(q=q):self.assertEqual(self.get(q),[])
    def test_numeric_id_inspection_and_actual_text_lookup_remain(self):
        self.assertEqual(self.get("1")[0]["name"],123)
        self.assertEqual(self.get("fixture.read")[0]["idx"],2)
if __name__=="__main__":unittest.main()

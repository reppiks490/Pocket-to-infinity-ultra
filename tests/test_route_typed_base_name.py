"""A query must not coerce nontext catalog names into bound route identity."""
from contextlib import closing,redirect_stdout
import io,pathlib,sqlite3,sys,tempfile,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class TypedBaseName(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("""
                CREATE TABLE records(idx INTEGER,kind TEXT,name INTEGER);
                CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT,entrypoint TEXT);
                INSERT INTO records VALUES(1,'remote',123),(2,'remote','fixture.read');
            """)
            self.assertEqual(c.execute("SELECT typeof(name) FROM records ORDER BY idx").fetchall(),[("integer",),("text",)])
    def test_numeric_affinity_cannot_supply_route_identity_in_either_mode(self):
        for route in ("123","123.0","00123"):
            for run in (False,True):
                with self.subTest(route=route,run=run),patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
                    with self.assertRaises(pocket.Refusal) as error:pocket.bound(route,"{}",run)
                    self.assertEqual(error.exception.code,"NOT_FOUND")
                    bridge.assert_not_called()
    def test_text_storage_positive_even_with_integer_affinity(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("fixture.read","{}",False),0)
            bridge.assert_called_once_with("pocket_execute",{"route":"fixture.read","arguments":{},"mode":"plan"})
    def test_numeric_id_fallback_does_not_launder_numeric_name(self):
        a=types.SimpleNamespace(id="1",run=False,extra=[],arguments="{}",timeout=1)
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal):pocket.run_ref(a)
            bridge.assert_not_called()
if __name__=="__main__":unittest.main()

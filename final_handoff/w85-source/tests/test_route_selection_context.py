"""Explicit bound route selection must not lose or coerce catalog context."""
from contextlib import closing,redirect_stdout
import io,pathlib,sqlite3,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class SelectionContext(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name);self.db=self.root/"catalog.sqlite"
        self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT,entrypoint TEXT); INSERT INTO records VALUES(1,'remote','fixture.read');")
    def test_untyped_expected_id_refuses_before_catalog_or_backend(self):
        for idx in (True,1.0,-1,"1"):
            with self.subTest(idx=idx),patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,patch.object(pocket,"route_rows",wraps=pocket.route_rows) as rows,redirect_stdout(io.StringIO()):
                with self.assertRaises(pocket.Refusal) as err:pocket.bound("fixture.read","{}",False,"remote",expected_idx=idx)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                rows.assert_not_called();bridge.assert_not_called()
    def test_explicit_kind_cannot_fall_back_after_catalog_disappears(self):
        with patch.object(pocket,"DB",self.root/"missing.sqlite"),patch.object(pocket,"APP",self.app),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("fixture.read","{}",False,"remote")
            self.assertEqual(err.exception.code,"CATALOG_UNAVAILABLE");bridge.assert_not_called()
            self.assertEqual(pocket.bound("fixture.read","{}",False),0)
            self.assertEqual(bridge.call_count,1)
    def test_invalid_kind_refuses_before_catalog_read(self):
        for kind in (True,"future"):
            with self.subTest(kind=kind),patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge,patch.object(pocket,"route_rows",wraps=pocket.route_rows) as rows:
                with self.assertRaises(pocket.Refusal) as err:pocket.bound("fixture.read","{}",False,kind)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                rows.assert_not_called();bridge.assert_not_called()
    def test_valid_typed_selected_id_plans(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("fixture.read","{}",False,"remote",expected_idx=1),0)
            bridge.assert_called_once()
if __name__=="__main__":unittest.main()

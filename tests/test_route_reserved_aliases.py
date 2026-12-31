"""Synthetic binding aliases cannot be supplied by catalog metadata."""
from contextlib import closing,redirect_stdout
import io,pathlib,sqlite3,tempfile,types,unittest
from unittest.mock import patch
import pocket,activation

class ReservedAliases(unittest.TestCase):
    def fixture(self,columns="",record=True,status="quarantined",extra=()):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        p=pathlib.Path(t.name)/"fixture.sqlite"
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT)")
            db.execute("CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,entrypoint TEXT,blocker TEXT"+columns+")")
            if record:db.execute("INSERT INTO records VALUES(1,'remote','fixture.bound')")
            vals=(1,"remote","fixture.bound",status,"","","")+extra
            db.execute("INSERT INTO invoke_registry VALUES("+",".join("?" for _ in vals)+")",vals)
        return p

    def test_catalog_presence_column_never_suppresses_denial(self):
        for label,value in (("_present",0),("_present",None),("_PrEsEnT",0)):
            with self.subTest(label=label,value=value):
                p=self.fixture(","+label,extra=(value,))
                with patch.object(pocket,"DB",p),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
                    with self.assertRaises(pocket.Refusal) as exc:pocket.bound("fixture.bound",None,False)
                    self.assertEqual(exc.exception.code,"CATALOG_QUERY_FAILED")
                    bridge.assert_not_called()

    def test_catalog_count_aliases_never_certify_missing_base_record(self):
        p=self.fixture(",_record_count,_identity_count,_invoke_count",record=False,status="invocable_now",extra=(1,1,1))
        a=types.SimpleNamespace(id="1",run=True,extra=[],arguments=None,timeout=5)
        with patch.object(pocket,"DB",p),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as exc:pocket.run_ref(a)
            self.assertEqual(exc.exception.code,"CATALOG_QUERY_FAILED")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_unambiguous_ordinary_column_positive_and_denial_preserved(self):
        p=self.fixture(",fixture_note",status="public_api_no_key",extra=("inert",))
        with patch.object(pocket,"DB",p),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("fixture.bound",None,False),0)
            bridge.assert_called_once()
        q=self.fixture(status="quarantined")
        with patch.object(pocket,"DB",q),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as exc:pocket.bound("fixture.bound",None,False)
            self.assertEqual(exc.exception.code,"POLICY_BLOCKED")
            bridge.assert_not_called()

    def test_other_computed_aliases_are_reserved(self):
        for label in ("_base_idx","_base_kind","_name_count"):
            with self.subTest(label=label):
                p=self.fixture(","+label,status="public_api_no_key",extra=(1,))
                with patch.object(pocket,"DB",p),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,redirect_stdout(io.StringIO()):
                    with self.assertRaises(pocket.Refusal) as exc:pocket.bound("fixture.bound",None,False)
                    self.assertEqual(exc.exception.code,"CATALOG_QUERY_FAILED")
                    bridge.assert_not_called()

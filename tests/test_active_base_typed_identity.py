"""Active registry rows cannot borrow text identity via numeric affinity."""
from contextlib import closing,redirect_stdout
import io,pathlib,sqlite3,sys,tempfile,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class ActiveTypedIdentity(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("""
            CREATE TABLE records(idx INTEGER,kind INTEGER,name INTEGER);
            CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT,entrypoint TEXT);
            INSERT INTO records VALUES(1,'remote',123),(2,123,'fixture.kind'),(3,'remote','fixture.read');
            INSERT INTO invoke_registry VALUES
            (1,'remote','123','invocable_now','','',''),
            (2,'123','fixture.kind','invocable_now','','',''),
            (3,'remote','fixture.read','invocable_now','','','');
            """)
    def args(self,label,run):return types.SimpleNamespace(id=label,run=run,extra=[],arguments=None,timeout=1)
    def test_base_name_or_kind_numeric_mismatch_refuses_before_inspection(self):
        for label in ("1","2","fixture.kind"):
            for run in (False,True):
                with self.subTest(label=label,run=run),patch.object(pocket,"DB",self.db),patch.object(pocket.activation,"inspect",return_value={"dir":"synthetic"}) as inspect,patch.object(pocket.activation,"smoke",return_value={"exit_code":0}) as smoke,redirect_stdout(io.StringIO()):
                    with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(self.args(label,run))
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT");inspect.assert_not_called();smoke.assert_not_called()
    def test_actual_text_binding_preserved_in_integer_affinity_table(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket.activation,"inspect",return_value={"dir":"synthetic"}) as inspect,patch.object(pocket.activation,"smoke",return_value={"exit_code":0}) as smoke,redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(self.args("3",False)),0);inspect.assert_called_once();smoke.assert_not_called()
    def test_discovery_does_not_promote_nontext_base(self):
        a=types.SimpleNamespace(cmd="routes-list",kind=None,invocable=True,limit=20)
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
            import json
            self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[3])
if __name__=="__main__":unittest.main()

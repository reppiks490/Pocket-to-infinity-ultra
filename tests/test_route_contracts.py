import contextlib,io,json,pathlib,sqlite3,tempfile,types,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket,activation

class RouteContracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=pathlib.Path(tmp.name)/"catalog.sqlite"
        c=sqlite3.connect(self.db)
        try:
            c.executescript("""CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT);
            CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT,entrypoint TEXT);
            INSERT INTO records VALUES(1,'remote','bound.fixture');
            INSERT INTO invoke_registry VALUES
            (2,'remote','fixture-denied','invocable_now','','',''),
            (3,'remote','fixture-ok','invocable_now','','',''),
            (4,'remote','fixture-host','invocable_now_muse_native_or_connected','','',''),
            (5,'remote','fixture-blocked','quarantined','','',''),
            (6,'remote','fixture-path','invocable_now','deny-marker','',''),
            (7,'remote','fixture-entrypoint','invocable_now','','','deny-marker'),
            (NULL,'remote','fixture-no-id','invocable_now','','','');""")
            c.commit()
        finally:
            c.close()
    def args(self,extra):
        return types.SimpleNamespace(id="1",arguments=None,run=False,extra=extra,timeout=300)
    def test_unsupported_bound_extra_refused_before_dispatch(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as e:
                pocket.run_ref(self.args(["--unknown-flag"]))
            self.assertEqual(e.exception.code,"INPUT_INVALID")
            bound.assert_not_called()
    def test_bound_plan_without_extra_preserved(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound",return_value=0) as bound:
            self.assertEqual(pocket.run_ref(self.args([])),0)
            bound.assert_called_once_with("bound.fixture",None,False,"remote")
    def test_invocable_discovery_matches_policy_and_limit(self):
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=2)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        rows=json.loads(out.getvalue())
        self.assertEqual([r["idx"] for r in rows],[3,4])
    def test_full_invocable_list_excludes_path_and_entrypoint_policy(self):
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=20)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[3,4])

"""A malformed entrypoint JSON tree cannot advertise an active route."""
from contextlib import closing,redirect_stdout
import io,json,pathlib,sqlite3,tempfile,types,unittest
from unittest.mock import patch
import pocket,activation
class EntrypointWire(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker,entrypoint); INSERT INTO records VALUES(1,'remote','fixture.one'); INSERT INTO invoke_registry VALUES(1,'remote','fixture.one','invocable_now','','','{}');")
    def set_entry(self,raw):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("UPDATE invoke_registry SET entrypoint=?",(raw,))
    def assert_denied(self,raw):
        self.set_entry(raw)
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value=None) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,redirect_stdout(io.StringIO()):
            for run in (False,True):
                with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(types.SimpleNamespace(id="1",run=run,extra=[],arguments=None,timeout=1))
                self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            inspect.assert_not_called();smoke.assert_not_called()
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="routes-list",kind=None,invocable=True,limit=10)),redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
            self.assertEqual(json.loads(out.getvalue()),[])
    def test_non_scalar_keys_and_values_refuse(self):
        for raw in ('{"\\ud800":1}','{"nested":["\\udfff"]}','{"nested":{"x":"\\ud800"}}'):
            with self.subTest(raw=raw):self.assert_denied(raw)
    def test_bounded_tree_refuses_before_inspection(self):
        for raw in ('{"x":'+ '['*65+'0'+']'*65+'}',json.dumps({"x":[0]*4097})):
            with self.subTest(length=len(raw)):self.assert_denied(raw)
    def test_scalar_unicode_and_supported_shapes_preserved(self):
        self.assertEqual(activation.strict_entrypoints('[{"x":"\\ud83d\\ude00","é":"ok"}]'),[{"x":"😀","é":"ok"}])
        self.assertEqual(activation.strict_entrypoints('{}'),[{}])

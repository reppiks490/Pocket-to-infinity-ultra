"""A single invocation row cannot disambiguate colliding stored names."""
from contextlib import closing,redirect_stdout
import io,sqlite3,unittest
from unittest.mock import patch
import pocket,activation
import test_route_contracts as fixtures

class CrossSurfaceName(unittest.TestCase):
    setUp=fixtures.RouteContracts.setUp
    args=fixtures.RouteContracts.args
    def call(self,label,run=False):
        a=self.args([]);a.id=label;a.run=run
        return pocket.run_ref(a)
    def test_unbound_base_collision_never_inspects_or_smokes(self):
        for kind in ('remote','local','reference'):
            with self.subTest(kind=kind),closing(sqlite3.connect(self.db)) as c,c:
                c.execute('DELETE FROM records WHERE idx=21');c.execute('INSERT INTO records VALUES(21,?,?)',(kind,'fixture-ok'));c.commit()
                with patch.object(pocket,'DB',self.db),patch.object(activation,'inspect',return_value={'dir':'inert'}) as inspect,patch.object(activation,'smoke',return_value={'exit_code':0}) as smoke,redirect_stdout(io.StringIO()):
                    for run in (False,True):
                        with self.assertRaisesRegex(pocket.Refusal,'name') as e:self.call('fixture-ok',run)
                        self.assertEqual(e.exception.code,'IDENTITY_CONFLICT')
                    inspect.assert_not_called();smoke.assert_not_called()
    def test_explicit_numeric_identity_remains_addressable(self):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("INSERT INTO records VALUES(21,'local','fixture-ok')")
        with patch.object(pocket,'DB',self.db),patch.object(activation,'inspect',return_value={'dir':'inert'}) as inspect,patch.object(activation,'smoke') as smoke,redirect_stdout(io.StringIO()):
            self.assertEqual(self.call('3'),0);inspect.assert_called_once();smoke.assert_not_called()
    def test_case_distinct_base_under_nocase_schema_not_collision(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript('ALTER TABLE records RENAME TO prior; CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT COLLATE NOCASE); INSERT INTO records SELECT * FROM prior; DROP TABLE prior;')
            c.execute("INSERT INTO records VALUES(21,'local','FIXTURE-OK')")
        with patch.object(pocket,'DB',self.db),patch.object(activation,'inspect',return_value={'dir':'inert'}) as inspect,patch.object(activation,'smoke') as smoke,redirect_stdout(io.StringIO()):
            self.assertEqual(self.call('fixture-ok'),0);inspect.assert_called_once();smoke.assert_not_called()

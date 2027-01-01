"""A discovery receipt cannot publish a misleading executable numeric command."""
from contextlib import closing,redirect_stdout
import io,json,sqlite3,unittest
from unittest.mock import patch
import pocket,activation
import test_route_contracts as fixtures
class CommandGuidance(unittest.TestCase):
    setUp=fixtures.RouteContracts.setUp
    args=fixtures.RouteContracts.args
    def plan(self,label,inspection=None):
        a=self.args([]);a.id=label
        with patch.object(pocket,'DB',self.db),patch.object(activation,'inspect',return_value=inspection) as inspect,patch.object(activation,'smoke') as smoke,redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.run_ref(a),0);smoke.assert_not_called()
            return json.loads(out.getvalue()),inspect.call_count
    def test_ambiguous_name_no_first_candidate_command(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(21,'remote','fixture-ok')")
            c.execute("INSERT INTO invoke_registry VALUES(21,'remote','fixture-ok','invocable_now','','','')")
        r,n=self.plan('fixture-ok',{'dir':'fixture'})
        self.assertEqual(n,0);self.assertIsNone(r['invoke_command']);self.assertEqual(r['numeric_command_status'],'AMBIGUOUS')
        self.assertEqual(len(r['name_matches']),2);self.assertFalse(r['exec']['runnable'])
    def test_nonrunnable_or_broken_never_suggests_run(self):
        for label,act in [('fixture-blocked',None),('fixture-host',None),('fixture-ok',{'broken':'fixture'})]:
            r,_=self.plan(label,act)
            self.assertIsNone(r['invoke_command']);self.assertEqual(r['numeric_command_status'],'NOT_RUNNABLE')
            self.assertFalse(r['exec']['runnable'])
    def test_storage_id_above_numeric_cli_ceiling_no_numeric_command(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(1000000000000000000,'remote','fixture-large')")
            c.execute("INSERT INTO invoke_registry VALUES(1000000000000000000,'remote','fixture-large','invocable_now','','','')")
        r,n=self.plan('fixture-large',{'dir':'fixture'})
        self.assertEqual(n,1);self.assertTrue(r['exec']['runnable'])
        self.assertIsNone(r['invoke_command']);self.assertEqual(r['numeric_command_status'],'UNADDRESSABLE_ID')
    def test_unique_reviewed_runnable_addressable_command_remains(self):
        r,n=self.plan('3',{'dir':'fixture'})
        self.assertEqual(n,1);self.assertEqual(r['invoke_command'],'pocket.py invoke 3 --run')
        self.assertEqual(r['numeric_command_status'],'HEALTH_CHECK_ONLY')
